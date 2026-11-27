import math
import os
import threading
from pathlib import Path
from typing import Any

from .base import EmbeddingProvider, EmbeddingProviderError


DEFAULT_MODEL_PATH = Path(r"D:\Models\embeddinggemma-2")
EXPECTED_DIMENSION = 768


class EmbeddingGemma2Provider(EmbeddingProvider):
    def __init__(self, model_path: str | Path | None = None, device: str | None = None):
        configured_path = model_path or os.environ.get(
            "GYMMASTER_EMBEDDING_MODEL_PATH",
            str(DEFAULT_MODEL_PATH),
        )
        self.model_path = Path(configured_path).expanduser()
        self.device = device or os.environ.get("GYMMASTER_EMBEDDING_DEVICE", "cpu")
        self._model: Any | None = None
        self._load_lock = threading.Lock()
        self._encode_lock = threading.Lock()

    def _load_model(self):
        if self._model is not None:
            return self._model
        with self._load_lock:
            if self._model is not None:
                return self._model
            if not self.model_path.is_dir():
                raise EmbeddingProviderError(
                    f"Không tìm thấy thư mục EmbeddingGemma 2: {self.model_path}"
                )
            required_files = ("config.json", "modules.json", "model.safetensors")
            missing = [
                name for name in required_files
                if not (self.model_path / name).is_file()
            ]
            if missing:
                raise EmbeddingProviderError(
                    "Thư mục mô hình thiếu tệp bắt buộc: " + ", ".join(missing)
                )
            try:
                import torch
                from sentence_transformers import SentenceTransformer
            except ImportError as error:
                raise EmbeddingProviderError(
                    "Thiếu thư viện mô hình. Hãy cài các phụ thuộc trong "
                    "server/requirements.txt."
                ) from error

            if self.device.startswith("cuda") and not torch.cuda.is_available():
                raise EmbeddingProviderError(
                    "Đã chọn thiết bị CUDA nhưng PyTorch không tìm thấy GPU CUDA."
                )

            dtype = torch.float32
            if self.device.startswith("cuda") and torch.cuda.is_bf16_supported():
                dtype = torch.bfloat16

            self._model = SentenceTransformer(
                str(self.model_path),
                device=self.device,
                local_files_only=True,
                config_kwargs={"vision_config": None, "audio_config": None},
                model_kwargs={"torch_dtype": dtype},
            )
            return self._model

    def _encode(self, text: str, prompt_name: str | None = None) -> list[float]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Văn bản cần tạo embedding không được để trống.")
        model = self._load_model()
        options = {
            "convert_to_numpy": True,
            "normalize_embeddings": True,
            "show_progress_bar": False,
        }
        if prompt_name is not None:
            options["prompt_name"] = prompt_name
        with self._encode_lock:
            vector = model.encode(text, **options).tolist()
        result = [float(value) for value in vector]
        if not result or not all(math.isfinite(value) for value in result):
            raise EmbeddingProviderError(
                "Mô hình trả về embedding rỗng hoặc chứa giá trị không hợp lệ."
            )
        return result

    def embed_query(self, text: str) -> list[float]:
        return self._encode(text, prompt_name="SearchQuery")

    def embed_document(self, text: str, title: str | None = None) -> list[float]:
        if title is not None:
            if not title.strip():
                raise ValueError("Tiêu đề tài liệu không được để trống.")
            return self._encode(f"title: {title} | text: {text}")
        return self._encode(text, prompt_name="Document")

    def embed_documents(self, documents: list[tuple[str, str]]) -> list[list[float]]:
        """Batch-encode (title, text) pairs for building the local knowledge index."""
        if not documents:
            return []
        inputs = []
        for title, text in documents:
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Văn bản tài liệu không được để trống.")
            if not isinstance(title, str) or not title.strip():
                raise ValueError("Tiêu đề tài liệu không được để trống.")
            inputs.append(f"title: {title} | text: {text}")
        model = self._load_model()
        with self._encode_lock:
            vectors = model.encode(
                inputs,
                batch_size=8,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            ).tolist()
        result = [[float(value) for value in vector] for vector in vectors]
        if len(result) != len(inputs) or any(
            not vector or not all(math.isfinite(value) for value in vector)
            for vector in result
        ):
            raise EmbeddingProviderError("Mô hình trả về embedding tài liệu không hợp lệ.")
        return result

    def check(self) -> dict[str, Any]:
        query = self.embed_query("Kiểm tra kết nối mô hình GymMaster.")
        document = self.embed_document(
            "Mô hình đang xử lý văn bản tiếng Việt trên máy local.",
            title="Kiểm tra mô hình",
        )
        if len(query) != EXPECTED_DIMENSION or len(document) != EXPECTED_DIMENSION:
            raise EmbeddingProviderError(
                f"EmbeddingGemma 2 cần trả về {EXPECTED_DIMENSION} chiều; "
                f"nhận được {len(query)} và {len(document)}."
            )
        similarity = sum(left * right for left, right in zip(query, document))
        if not math.isfinite(similarity):
            raise EmbeddingProviderError("Phép kiểm tra độ tương đồng trả kết quả không hợp lệ.")
        return {
            "provider": "embeddinggemma2",
            "status": "ready",
            "model": self.model_path.name,
            "device": self.device,
            "dimension": EXPECTED_DIMENSION,
            "query_document_similarity": similarity,
        }
