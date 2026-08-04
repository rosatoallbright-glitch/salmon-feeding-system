"""企微回调加解密：AES-256-CBC + SHA1 签名校验。

企微文档：https://developer.work.weixin.qq.com/document/path/90968
"""

from __future__ import annotations

import base64
import hashlib
import os
import struct

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()


def verify_signature(
    token: str, timestamp: str, nonce: str, msg_encrypt: str, signature: str
) -> bool:
    """校验 POST 回调签名 (msg_signature)。"""
    params = sorted([token, timestamp, nonce, msg_encrypt])
    return _sha1("".join(params)) == signature


def verify_url_signature(
    token: str, timestamp: str, nonce: str, echostr: str, signature: str
) -> bool:
    """校验 GET URL 验证签名。"""
    params = sorted([token, timestamp, nonce, echostr])
    return _sha1("".join(params)) == signature


def decrypt_message(encrypted: str, encoding_aes_key: str) -> tuple[str, str]:
    """解密企微推送密文，返回 (明文XML, corp_id)。"""
    aes_key = base64.b64decode(encoding_aes_key + "=")
    cipher = AES.new(key=aes_key, mode=AES.MODE_CBC, iv=aes_key[:16])
    raw = cipher.decrypt(base64.b64decode(encrypted))
    try:
        content = unpad(raw, 32)
    except ValueError:
        # 部分库实现不一致，尝试手动去 padding
        content = raw[: -raw[-1]]
        content = unpad(content, 32)

    msg_len = struct.unpack("!I", content[16:20])[0]
    plaintext = content[20 : 20 + msg_len].decode("utf-8")
    corp_id = content[20 + msg_len :].decode("utf-8")
    return plaintext, corp_id


def encrypt_message(plaintext: str, encoding_aes_key: str, corp_id: str) -> str:
    """加密回复消息，返回 base64 密文。"""
    aes_key = base64.b64decode(encoding_aes_key + "=")
    random_bytes = os.urandom(16)
    msg_bytes = plaintext.encode("utf-8")
    corp_bytes = corp_id.encode("utf-8")

    raw = random_bytes + struct.pack("!I", len(msg_bytes)) + msg_bytes + corp_bytes
    padded = pad(raw, 32)
    cipher = AES.new(key=aes_key, mode=AES.MODE_CBC, iv=aes_key[:16])
    encrypted = cipher.encrypt(padded)
    return base64.b64encode(encrypted).decode()
