"""离线 BGE 编码适配。首次调用验证两个资源摘要，不在启动时下载模型。"""

import math
from functools import cached_property
from hashlib import file_digest
from pathlib import Path
from typing import Protocol, cast

MODEL = "15b717c382bcb518ba457b93ea6850ede7f4f1cd8937454aa06972366cd19bcc"
TOKENIZER = "48cea5d44424912a6fd1ea647bf4fe50b55ab8b1e5879c3275f80e339e8fae26"


class _Encoded(Protocol):
    ids: list[int]
    type_ids: list[int]
    attention_mask: list[int]


class _Tokenizer(Protocol):
    def enable_truncation(self, *, max_length: int) -> None: ...
    def encode(self, value: str) -> _Encoded: ...


class _TokenizerFactory(Protocol):
    def from_file(self, path: str) -> _Tokenizer: ...


class _Options(Protocol):
    intra_op_num_threads: int
    inter_op_num_threads: int


class _Session(Protocol):
    def run(
        self, outputs: None, inputs: dict[str, list[list[int]]]
    ) -> list[list[list[list[float]]]]: ...


class _Runtime(Protocol):
    def SessionOptions(self) -> _Options: ...
    def InferenceSession(
        self, path: str, options: _Options, *, providers: list[str]
    ) -> _Session: ...


class LocalEncoder:
    model_key = f"bge-zh-small-v1.5:{MODEL}:{TOKENIZER}:cls-l2-q1"

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    @cached_property
    def runtime(self) -> tuple[_Tokenizer, _Session]:
        model = self.directory / "model_quantized.onnx"
        tokens = self.directory / "tokenizer.json"
        for path, expected in ((model, MODEL), (tokens, TOKENIZER)):
            with path.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError("Embedding resource mismatch")
        # 上游量化运行库未附类型声明，接口在本适配器中用 Protocol 限定。
        import onnxruntime  # pyright: ignore[reportMissingTypeStubs]
        from tokenizers import Tokenizer

        ort = cast(_Runtime, onnxruntime)
        tk = cast(_TokenizerFactory, Tokenizer).from_file(str(tokens))
        tk.enable_truncation(max_length=512)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
        return tk, session

    def encode(self, value: str, *, query: bool) -> list[float]:
        tokenizer, session = self.runtime
        x = tokenizer.encode(("为这个句子生成表示以用于检索相关文章：" if query else "") + value)
        out = session.run(
            None,
            {
                "input_ids": [x.ids],
                "token_type_ids": [x.type_ids],
                "attention_mask": [x.attention_mask],
            },
        )[0][0][0]
        norm = math.hypot(*out)
        if not math.isfinite(norm) or norm == 0 or len(out) != 512:
            raise ValueError("Invalid embedding")
        return [float(v) / norm for v in out]
