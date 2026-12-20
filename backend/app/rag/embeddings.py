"""Configurable embedding providers for AGNI-OPERATOR RAG."""

from __future__ import annotations

import logging
import pickle
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Sequence

import httpx
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer

from app.core.config import Settings

logger = logging.getLogger("agni_operator.rag.embeddings")


class BaseEmbedder(ABC):
    dim: int
    model_name: str

    @abstractmethod
    def fit(self, corpus: Sequence[str]) -> None:
        """Fit local embedding projection if needed."""

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> List[List[float]]:
        """Embed a batch of document texts."""

    @abstractmethod
    def embed_query(self, text: str) -> List[float]:
        """Embed a single query string."""


class LocalTfidfSvdEmbedder(BaseEmbedder):
    """Fast, reproducible offline semantic embedder (TF-IDF + LSA + L2 norm)."""

    def __init__(self, model_path: Path, dim: int = 384, model_name: str = "local-lsa-384") -> None:
        self.model_path = model_path
        self.dim = dim
        self.model_name = model_name
        self._pipeline = None

    def _load_if_exists(self) -> bool:
        if self._pipeline is not None:
            return True
        if self.model_path.exists():
            with self.model_path.open("rb") as f:
                self._pipeline = pickle.load(f)
            return True
        return False

    def fit(self, corpus: Sequence[str]) -> None:
        if not corpus:
            raise ValueError("Cannot fit LocalTfidfSvdEmbedder on an empty corpus.")
        n_components = min(self.dim, max(2, len(corpus) - 1))
        vectorizer = TfidfVectorizer(
            max_features=25000,
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
        )
        svd = TruncatedSVD(n_components=n_components, random_state=42)
        norm = Normalizer(copy=False)
        pipe = make_pipeline(vectorizer, svd, norm)
        pipe.fit(list(corpus))
        self._pipeline = pipe
        self.dim = n_components
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        with self.model_path.open("wb") as f:
            pickle.dump(pipe, f)
        logger.info("Fitted and saved LocalTfidfSvdEmbedder (%d dims) -> %s", self.dim, self.model_path)

    def _pad_or_trim(self, vec: np.ndarray) -> List[float]:
        arr = vec.astype(np.float32)
        if arr.shape[0] < self.dim:
            arr = np.pad(arr, (0, self.dim - arr.shape[0]))
        elif arr.shape[0] > self.dim:
            arr = arr[: self.dim]
        norm = float(np.linalg.norm(arr))
        if norm > 0:
            arr = arr / norm
        return arr.tolist()

    def embed_documents(self, texts: Sequence[str]) -> List[List[float]]:
        if not self._load_if_exists():
            self.fit(texts)
        mat = self._pipeline.transform(list(texts))
        return [self._pad_or_trim(row) for row in mat]

    def embed_query(self, text: str) -> List[float]:
        if not self._load_if_exists():
            raise RuntimeError("LocalTfidfSvdEmbedder model has not been fitted yet.")
        mat = self._pipeline.transform([text])
        return self._pad_or_trim(mat[0])


class OpenAICompatibleEmbedder(BaseEmbedder):
    """Calls an external OpenAI-compatible `/embeddings` endpoint."""

    def __init__(self, settings: Settings) -> None:
        self.base_url = (settings.embedding_base_url or settings.llm_base_url).rstrip("/")
        self._api_key = (settings.embedding_api_key or settings.llm_api_key).strip()
        self.model_name = settings.embedding_model_name
        self.dim = settings.embedding_dim
        self.timeout = settings.llm_timeout_seconds

    def fit(self, corpus: Sequence[str]) -> None:
        return None

    def embed_documents(self, texts: Sequence[str]) -> List[List[float]]:
        if not self._api_key:
            raise RuntimeError("EMBEDDING_API_KEY / LLM_API_KEY is required for openai_compatible embedder.")
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        vectors: List[List[float]] = []
        batch_size = 64
        with httpx.Client(timeout=self.timeout) as client:
            for i in range(0, len(texts), batch_size):
                batch = list(texts[i : i + batch_size])
                resp = client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json={"model": self.model_name, "input": batch},
                )
                resp.raise_for_status()
                items = sorted(resp.json()["data"], key=lambda x: x["index"])
                vectors.extend(item["embedding"] for item in items)
        return vectors

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


def get_embedder(settings: Settings) -> BaseEmbedder:
    provider = settings.embedding_provider.lower().strip()
    if provider == "openai_compatible":
        return OpenAICompatibleEmbedder(settings)
    model_path = settings.storage_dir / "embedder_lsa.pkl"
    return LocalTfidfSvdEmbedder(
        model_path=model_path,
        dim=settings.embedding_dim,
        model_name=settings.embedding_model_name,
    )
