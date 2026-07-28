"""知识库管理服务：文档 CRUD + 异步分块/向量化。"""

from __future__ import annotations

import asyncio
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..shared.errors import NotFoundError, ValidationError
from .chunker import split_markdown
from .embedder import embed_texts
from .models import KnowledgeChunk, KnowledgeDoc


async def list_docs(db: AsyncSession) -> list[KnowledgeDoc]:
    result = await db.execute(
        select(KnowledgeDoc).order_by(KnowledgeDoc.uploaded_at.desc())
    )
    return list(result.scalars().all())


async def get_doc(db: AsyncSession, doc_id: UUID) -> KnowledgeDoc:
    result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    doc = result.scalar_one_or_none()
    if doc is None:
        raise NotFoundError("知识文档", doc_id)
    return doc


async def upload_doc(
    db: AsyncSession, filename: str, content: str, file_type: str = "markdown"
) -> KnowledgeDoc:
    title = None
    for line in content.split("\n"):
        if line.startswith("# "):
            title = line.lstrip("# ").strip()
            break

    doc = KnowledgeDoc(
        filename=filename,
        title=title,
        file_type=file_type,
        content=content,
        status="pending",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    asyncio.create_task(_process_doc(doc.id))
    return doc


async def delete_doc(db: AsyncSession, doc_id: UUID) -> None:
    await get_doc(db, doc_id)
    await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.doc_id == doc_id))
    await db.execute(delete(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    await db.commit()


async def _process_doc(doc_id: UUID) -> None:
    from ..database import async_session_factory

    async with async_session_factory() as db:
        doc = await db.get(KnowledgeDoc, doc_id)
        if doc is None:
            return

        try:
            doc.status = "processing"
            await db.commit()

            chunks = split_markdown(doc.content)
            if not chunks:
                raise ValidationError("文档无有效内容")

            contents = [c["content"] for c in chunks]
            embeddings = await embed_texts(contents)

            for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                db.add(
                    KnowledgeChunk(
                        doc_id=doc.id,
                        chunk_index=i,
                        heading=chunk["heading"][:300],
                        content=chunk["content"],
                        embedding=emb,
                    )
                )

            doc.chunk_count = len(chunks)
            doc.status = "ready"
            doc.processed_at = None  # set by db default
            await db.commit()

        except Exception as exc:
            await db.rollback()
            async with async_session_factory() as retry_db:
                retry_doc = await retry_db.get(KnowledgeDoc, doc_id)
                if retry_doc:
                    retry_doc.status = "error"
                    retry_doc.error_msg = str(exc)[:500]
                    await retry_db.commit()
