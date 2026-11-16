from functools import lru_cache

from .base import EmbeddingProviderError
from .embedding_gemma2 import EmbeddingGemma2Provider


@lru_cache(maxsize=1)
def get_embedding_provider() -> EmbeddingGemma2Provider:
    return EmbeddingGemma2Provider()


__all__ = ["EmbeddingGemma2Provider", "EmbeddingProviderError", "get_embedding_provider"]
