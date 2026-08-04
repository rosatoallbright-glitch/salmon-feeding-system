"""企微回调路由：URL 验证 + 消息接收 / RAG 回复。

GET  /api/wechat/callback — URL 验证（企微后台保存配置时触发）
POST /api/wechat/callback — 接收用户消息 → RAG 查询 → 加密回复
"""

from __future__ import annotations

import hashlib
import time
from xml.etree import ElementTree as ET

from fastapi import APIRouter, Query, Request
from fastapi.responses import PlainTextResponse, Response

from ..config import settings
from ..database import async_session_factory
from ..shared.logging import logger
from .crypto import (
    decrypt_message,
    encrypt_message,
    verify_signature,
    verify_url_signature,
)
from .service import handle_user_message

router = APIRouter(prefix="/api/wechat", tags=["企微回调"])


def _get_config():
    return (
        settings.wechat_token,
        settings.wechat_encoding_aes_key,
        settings.wechat_corp_id,
    )


@router.get("/callback")
async def verify_url(
    msg_signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
    echostr: str = Query(...),
):
    token, aes_key, _ = _get_config()
    if not token or not aes_key:
        return PlainTextResponse("未配置企微回调", status_code=500)

    if not verify_url_signature(token, timestamp, nonce, echostr, msg_signature):
        return PlainTextResponse("签名校验失败", status_code=403)

    plaintext, _ = decrypt_message(echostr, aes_key)
    return PlainTextResponse(plaintext)


@router.post("/callback")
async def handle_message(
    request: Request,
    msg_signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
):
    token, aes_key, corp_id = _get_config()
    if not token or not aes_key:
        return PlainTextResponse("未配置企微回调", status_code=500)

    body_text = (await request.body()).decode("utf-8")

    # 解析 <Encrypt> 字段
    try:
        xml_root = ET.fromstring(body_text)
        enc_elem = xml_root.find("Encrypt")
        encrypted = enc_elem.text if enc_elem is not None else ""
    except Exception:
        return PlainTextResponse("XML 解析失败", status_code=400)

    if not encrypted:
        return PlainTextResponse("缺少 Encrypt 字段", status_code=400)

    if not verify_signature(token, timestamp, nonce, encrypted, msg_signature):
        return PlainTextResponse("签名校验失败", status_code=403)

    plaintext, _ = decrypt_message(encrypted, aes_key)
    logger.info("wechat.callback.received", body_len=len(plaintext))

    # 解析明文 XML
    try:
        msg_root = ET.fromstring(plaintext)
        msg_type = _xml_text(msg_root, "MsgType")
        from_user = _xml_text(msg_root, "FromUserName")
        to_user = _xml_text(msg_root, "ToUserName")
        content = _xml_text(msg_root, "Content")
    except Exception:
        return _reply(
            "格式不支持，请发送文字消息。",
            from_user,
            to_user,
            aes_key,
            corp_id,
            token,
            timestamp,
            nonce,
        )

    if msg_type != "text":
        return _reply(
            "当前仅支持文字问答，请直接输入您的问题。",
            from_user,
            to_user,
            aes_key,
            corp_id,
            token,
            timestamp,
            nonce,
        )

    # 调用 RAG
    answer: str
    async with async_session_factory() as db:
        answer = await handle_user_message(db, from_user, content)

    return _reply(answer, from_user, to_user, aes_key, corp_id, token, timestamp, nonce)


def _xml_text(root, tag: str) -> str:
    el = root.find(tag)
    return el.text.strip() if el is not None and el.text else ""


def _reply(
    reply_text: str,
    to_user: str,
    from_agent: str,
    aes_key: str,
    corp_id: str,
    token: str,
    timestamp: str,
    nonce: str,
) -> Response:
    ts = str(int(time.time()))
    reply_xml = (
        f"<xml>"
        f"<ToUserName><![CDATA[{to_user}]]></ToUserName>"
        f"<FromUserName><![CDATA[{from_agent}]]></FromUserName>"
        f"<CreateTime>{ts}</CreateTime>"
        f"<MsgType><![CDATA[text]]></MsgType>"
        f"<Content><![CDATA[{reply_text}]]></Content>"
        f"</xml>"
    )
    encrypted = encrypt_message(reply_xml, aes_key, corp_id)
    sig = hashlib.sha1(
        "".join(sorted([token, timestamp, nonce, encrypted])).encode()
    ).hexdigest()
    resp_xml = (
        f"<xml>"
        f"<Encrypt><![CDATA[{encrypted}]]></Encrypt>"
        f"<MsgSignature><![CDATA[{sig}]]></MsgSignature>"
        f"<TimeStamp>{timestamp}</TimeStamp>"
        f"<Nonce><![CDATA[{nonce}]]></Nonce>"
        f"</xml>"
    )
    return Response(content=resp_xml, media_type="application/xml")
