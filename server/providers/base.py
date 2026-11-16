from abc import ABC, abstractmethod
from typing import Any


class EmbeddingProviderError(RuntimeError):
    pass


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError

    @abstractmethod
    def embed_document(self, text: str, title: str | None = None) -> list[float]:
        raise NotImplementedError

    @abstractmethod
    def check(self) -> dict[str, Any]:
        raise NotImplementedError