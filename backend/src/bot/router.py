"""企微智能机器人 API 插件：API key 认证 + RAG 问答 + OpenAPI spec。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..wechat.service import handle_user_message

router = APIRouter(prefix="/api/bot", tags=["企微机器人插件"])


def _verify_api_key(x_api_key: str | None) -> None:
    if not settings.bot_api_key:
        raise HTTPException(status_code=503, detail="BOT_API_KEY 未配置")
    if x_api_key != settings.bot_api_key:
        raise HTTPException(status_code=401, detail="API key 无效")


class BotQuery(BaseModel):
    question: str
    user_id: str | None = None


@router.post("/query")
async def bot_query(
    body: BotQuery,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
):
    """企微机器人问答接口：用固定 API key 认证，走完整 RAG 管线。"""
    _verify_api_key(x_api_key)

    question = body.question.strip()
    if not question:
        return {"answer": "收到空消息。请问有什么可以帮您？"}

    answer = await handle_user_message(db, body.user_id or "bot", question)
    return {"answer": answer}


@router.get("/openapi.json")
async def bot_openapi(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    """返回企微插件所需的 OpenAPI 3.0 spec。"""
    _verify_api_key(x_api_key)

    spec = {
        "openapi": "3.0.0",
        "info": {
            "title": "三文鱼养殖智能助手",
            "version": "1.0.0",
            "description": "三文鱼养殖知识问答 API，基于 RAG 架构。",
        },
        "servers": [{"url": "https://hre.asia"}],
        "paths": {
            "/api/bot/query": {
                "post": {
                    "summary": "养殖知识问答",
                    "description": (
                        "向三文鱼养殖智能助手提问，" "获取基于知识库的专业回答。"
                    ),
                    "operationId": "query",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "question": {
                                            "type": "string",
                                            "description": "用户的提问内容",
                                        },
                                        "user_id": {
                                            "type": "string",
                                            "description": "提问者用户ID（可选）",
                                        },
                                    },
                                    "required": ["question"],
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "成功回答",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "answer": {
                                                "type": "string",
                                                "description": "回答内容",
                                            }
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            }
        },
        "components": {
            "securitySchemes": {
                "ApiKeyAuth": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-API-Key",
                }
            }
        },
        "security": [{"ApiKeyAuth": []}],
    }
    return JSONResponse(spec)
