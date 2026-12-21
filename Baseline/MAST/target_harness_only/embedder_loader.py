"""Embedding loader.

MAST_EMBEDDING_MODE:
  openai  - any OpenAI-compatible embedding endpoint (OpenAI, DashScope, bge-m3, ...)
  hashing - deterministic offline feature hashing (no network)

When unset, pick `openai` if a key/endpoint is configured, else `hashing`.
The interface (a LangChain ``Embeddings`` object with a ``.model`` attribute)
is unchanged, so retriever_builder.py works either way.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
from collections import Counter

from langchain.schema.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings


class GenericOpenAIEmbeddings(Embeddings):
    def __init__(self, model: str = None, api_key: str = None, base_url: str = None):
        self.model = model or os.getenv("EMBEDDING_MODEL", ("text-embedding-v3" if os.getenv("DASHSCOPE_API_KEY") else "text-embedding-3-small"))
        self.api_key = api_key or os.getenv("EMBEDDING_API_KEY", "your-api-key-here")
        self.base_url = base_url or os.getenv("EMBEDDING_BASE_URL")
        # DashScope / non-OpenAI endpoints expect raw strings, not tiktoken
        # token IDs; disable the OpenAI ctx-length check and batch the input.
        batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "10"))
        kwargs = dict(model=self.model, api_key=self.api_key,
                      check_embedding_ctx_length=False, chunk_size=batch_size)
        if self.base_url:
            kwargs["base_url"] = self.base_url
        self.embeddings_client = OpenAIEmbeddings(**kwargs)

    def embed_query(self, text: str):
        return self.embeddings_client.embed_query(text)

    def embed_documents(self, texts: list):
        return self.embeddings_client.embed_documents(texts)


class HashingEmbeddings(Embeddings):
    """Signed feature hashing over words, camelCase parts and char trigrams."""

    def __init__(self, dim: int = 2048, model: str = "hashing-2048"):
        self.dim = dim
        self.model = model

    def _embed(self, text: str) -> list:
        tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", text)
        features = []
        for token in tokens:
            low = token.lower()
            features.append(low)
            parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", token)
            if len(parts) > 1:
                features.extend(p.lower() for p in parts if len(p) >= 2)
            if len(low) >= 3:
                features.extend(low[i:i + 3] for i in range(len(low) - 2))
        vec = [0.0] * self.dim
        for feature, count in Counter(features).items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vec[idx] += sign * (1.0 + math.log(count))
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list) -> list:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list:
        return self._embed(text)


def _has_endpoint() -> bool:
    return bool(
        os.getenv("EMBEDDING_API_KEY")
        or os.getenv("EMBEDDING_BASE_URL")
        or os.getenv("DASHSCOPE_API_KEY")
        or os.getenv("API_KEY")
    )


EMBEDDING_MODE = os.getenv("MAST_EMBEDDING_MODE", "").lower() or (
    "openai" if _has_endpoint() else "hashing"
)

if EMBEDDING_MODE == "openai":
    embedding_model = GenericOpenAIEmbeddings(
        model=os.getenv("EMBEDDING_MODEL", ("text-embedding-v3" if os.getenv("DASHSCOPE_API_KEY") else "text-embedding-3-small")),
        api_key=os.getenv("EMBEDDING_API_KEY") or os.getenv("DASHSCOPE_API_KEY") or os.getenv("API_KEY"),
        base_url=os.getenv("EMBEDDING_BASE_URL") or (
            "https://dashscope.aliyuncs.com/compatible-mode/v1"
            if os.getenv("DASHSCOPE_API_KEY") else None
        ),
    )
else:
    embedding_model = HashingEmbeddings()
