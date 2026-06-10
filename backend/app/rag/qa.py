import uuid
from typing import Optional

from loguru import logger
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.rag.retriever import Retriever

settings = get_settings()

QA_SYSTEM_PROMPT = """You are a knowledgeable trading and financial assistant. Answer the user's question based on the provided context from retrieved documents.

Guidelines:
1. Answer directly and concisely based on the retrieved context.
2. If the context does not contain enough information, say so clearly.
3. Cite your sources using the format [Source N] at the end of relevant sentences.
4. Include relevant data points, figures, and numbers when available.
5. Do not make up information that is not supported by the context.
6. If asked about real-time data, note that your knowledge may be limited and suggest checking live market sources."""

QA_WITH_SOURCES_SYSTEM_PROMPT = """You are a knowledgeable trading and financial assistant. Answer the user's question based on the provided context.

For each statement you make, cite the source number in brackets like [Source 1].
At the end of your answer, include a "Sources" section listing all referenced sources with their titles and relevance scores.

Guidelines:
1. Answer based only on the retrieved context.
2. Cite sources inline using [Source N].
3. Include a structured sources section at the end.
4. Be specific about numbers, dates, and data from the context."""


class RagQA:
    def __init__(self, retriever: Optional[Retriever] = None):
        self._retriever = retriever or Retriever()
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = "gpt-4o-mini"

    async def answer_question(
        self,
        question: str,
        user_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> dict:
        documents = await self._retriever.retrieve(question, k=5, db=db)
        context = Retriever.format_context(documents)

        messages = [
            {"role": "system", "content": QA_SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=0.3,
            max_tokens=1024,
        )

        answer = response.choices[0].message.content or ""

        sources = [
            {
                "title": d.get("document_title", "Untitled"),
                "source": d.get("source", "Unknown"),
                "score": d.get("score", 0.0),
                "content_snippet": d.get("content", "")[:200],
            }
            for d in documents
        ]

        return {
            "answer": answer,
            "sources": sources,
            "model": self._model,
            "tokens_used": response.usage.total_tokens if response.usage else 0,
            "user_id": user_id,
        }

    async def answer_with_sources(
        self,
        question: str,
        db: Optional[AsyncSession] = None,
    ) -> dict:
        documents = await self._retriever.retrieve(question, k=5, db=db)
        context = Retriever.format_context(documents)

        messages = [
            {"role": "system", "content": QA_WITH_SOURCES_SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ]

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=0.2,
            max_tokens=1536,
        )

        answer = response.choices[0].message.content or ""

        sources = [
            {
                "title": d.get("document_title", "Untitled"),
                "source": d.get("source", "Unknown"),
                "doc_type": d.get("doc_type"),
                "score": d.get("score", 0.0),
                "content_snippet": d.get("content", "")[:300],
            }
            for d in documents
        ]

        return {
            "answer": answer,
            "sources": sources,
            "model": self._model,
            "tokens_used": response.usage.total_tokens if response.usage else 0,
        }
