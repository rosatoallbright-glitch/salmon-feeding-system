"""RAG 模块 Pydantic 模型。"""

from pydantic import BaseModel, Field


class QaRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)


class QaFeedbackRequest(BaseModel):
    question: str
    rating: str = Field(..., pattern="^(up|down)$")
    comment: str | None = None


class KnowledgeDocResponse(BaseModel):
    id: str
    filename: str
    title: str | None = None
    file_type: str
    chunk_count: int
    status: str
    error_msg: str | None = None
    uploaded_at: str | None = None
    processed_at: str | None = None
