from typing import Optional

import numpy as np
from langchain_openai import OpenAIEmbeddings as LangChainEmbeddings
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import get_settings

settings = get_settings()


class EmbeddingService:
    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model
        self._dimension = settings.VECTOR_DIMENSION
        self._embeddings = LangChainEmbeddings(
            model=model,
            openai_api_key=settings.OPENAI_API_KEY,
        )
        self._async_embeddings = LangChainEmbeddings(
            model=model,
            openai_api_key=settings.OPENAI_API_KEY,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
    )
    def embed_text(self, text: str) -> list[float]:
        embedding = self._embeddings.embed_query(text)
        return self._normalize(embedding)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
    )
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._embeddings.embed_documents(texts)
        return [self._normalize(e) for e in embeddings]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
    )
    async def aembed_text(self, text: str) -> list[float]:
        embedding = await self._async_embeddings.aembed_query(text)
        return self._normalize(embedding)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
    )
    async def aembed_batch(self, texts: list[str]) -> list[list[float]]:
        embeddings = await self._async_embeddings.aembed_documents(texts)
        return [self._normalize(e) for e in embeddings]

    @staticmethod
    def _normalize(vector: list[float]) -> list[float]:
        arr = np.array(vector, dtype=np.float64)
        norm = np.linalg.norm(arr)
        if norm == 0:
            return vector
        return (arr / norm).tolist()
