import os
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any


DEFAULT_MODEL_PATH = Path(r"D:\Models\Qwen2.5-1.5B-Instruct")


class GenerationError(RuntimeError):
    pass


class QwenGenerator:
    def __init__(self, model_path: str | Path | None = None, device: str | None = None):
        self.model_path = Path(model_path or os.environ.get(
            "GYMMASTER_CHAT_MODEL_PATH", str(DEFAULT_MODEL_PATH)
        )).expanduser()
        self.device_name = device or os.environ.get("GYMMASTER_CHAT_DEVICE", "auto")
        self._model: Any | None = None
        self._tokenizer: Any | None = None
        self._device: Any | None = None
        self._lock = threading.Lock()

    def _load(self):
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            required = ("config.json", "generation_config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json")
            missing = [name for name in required if not (self.model_path / name).is_file()]
            if missing:
                raise GenerationError(
                    f"Không tìm thấy model Qwen tại {self.model_path}; thiếu: {', '.join(missing)}"
                )
            try:
                import torch
                from transformers import AutoModelForCausalLM, AutoTokenizer
            except ImportError as error:
                raise GenerationError(
                    "Thiếu thư viện PyTorch hoặc Transformers để chạy Qwen."
                ) from error

            if self.device_name == "auto":
                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            else:
                device = torch.device(self.device_name)
                if device.type == "cuda" and not torch.cuda.is_available():
                    raise GenerationError("Đã chọn CUDA nhưng PyTorch không tìm thấy GPU CUDA.")

            # The supplied checkpoint is BF16. Keep that dtype on CPU; on older CUDA
            # cards use FP16 to avoid unsupported BF16 kernels.
            dtype = torch.bfloat16
            if device.type == "cuda" and not torch.cuda.is_bf16_supported():
                dtype = torch.float16
            try:
                tokenizer = AutoTokenizer.from_pretrained(
                    str(self.model_path), local_files_only=True
                )
                model = AutoModelForCausalLM.from_pretrained(
                    str(self.model_path), local_files_only=True, dtype=dtype
                ).to(device)
                model.eval()
            except Exception as error:
                raise GenerationError(f"Không nạp được model Qwen: {error}") from error
            self._tokenizer, self._model, self._device = tokenizer, model, device

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int = 160) -> str:
        self._load()
        try:
            import torch
            prompt = self._tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            inputs = self._tokenizer(prompt, return_tensors="pt").to(self._device)
            with self._lock, torch.inference_mode():
                output = self._model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=False,
                    pad_token_id=self._tokenizer.pad_token_id,
                    eos_token_id=self._tokenizer.eos_token_id,
                )
            new_tokens = output[0, inputs["input_ids"].shape[1]:]
            return self._tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        except Exception as error:
            raise GenerationError(f"Qwen không tạo được câu trả lời: {error}") from error


@lru_cache(maxsize=1)
def get_generator() -> QwenGenerator:
    return QwenGenerator()
