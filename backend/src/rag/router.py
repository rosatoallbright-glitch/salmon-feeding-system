"""RAG API 路由：/api/qa/ask（SSE） + /api/knowledge/*"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..auth.models import User
from ..database import get_db
from .embedder import embed_texts
from .generator import generate_stream
from .retriever import retrieve_top_k
from .schemas import KnowledgeDocResponse, QaFeedbackRequest, QaRequest
from .service import delete_doc, list_docs, upload_doc

qa_router = APIRouter(prefix="/api/qa", tags=["知识问答"])
knowledge_router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


def _doc_to_response(d) -> KnowledgeDocResponse:
    return KnowledgeDocResponse(
        id=str(d.id),
        filename=d.filename,
        title=d.title,
        file_type=d.file_type,
        chunk_count=d.chunk_count,
        status=d.status,
        error_msg=d.error_msg,
        uploaded_at=d.uploaded_at.isoformat() if d.uploaded_at else None,
        processed_at=d.processed_at.isoformat() if d.processed_at else None,
    )


@qa_router.post("/ask")
async def ask(
    body: QaRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    emb = await embed_texts([body.question])
    chunks = await retrieve_top_k(db, emb[0])
    return StreamingResponse(
        generate_stream(body.question, chunks),
        media_type="text/event-stream",
    )


@qa_router.post("/feedback")
async def feedback(
    body: QaFeedbackRequest,
    _user: User = Depends(get_current_user),
):
    from structlog import get_logger

    get_logger().info("qa.feedback", rating=body.rating, comment=body.comment)
    return {"status": "ok"}


@knowledge_router.get("/", response_model=list[KnowledgeDocResponse])
async def list_all(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    docs = await list_docs(db)
    return [_doc_to_response(d) for d in docs]


@knowledge_router.post("/upload", response_model=KnowledgeDocResponse, status_code=201)
async def upload(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.endswith((".md", ".txt")):
        from fastapi import HTTPException

        raise HTTPException(400, "仅支持 .md / .txt 文件")

    content = (await file.read()).decode("utf-8")
    doc = await upload_doc(
        db,
        filename=file.filename,
        content=content,
        file_type="markdown" if file.filename.endswith(".md") else "txt",
    )
    return _doc_to_response(doc)


@knowledge_router.delete("/{doc_id}")
async def remove(
    doc_id: UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    await delete_doc(db, doc_id)
    return {"status": "deleted"}
