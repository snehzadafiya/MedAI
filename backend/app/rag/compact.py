"""CPU-only MiniLM for small web instances. Load only the pinned ONNX graph."""

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


class WordPiece:
    def __init__(self, path):
        self.inner = Tokenizer.from_file(str(path))
        self.inner.no_padding()
        self.inner.no_truncation()

    def encode(
        self, text, *, add_special_tokens=False, verbose=False, truncation=False
    ):
        return self.inner.encode(text, add_special_tokens=add_special_tokens).ids

    def decode(self, tokens, skip_special_tokens=True):
        return self.inner.decode(tokens, skip_special_tokens=skip_special_tokens)

    def num_special_tokens_to_add(self, pair):
        return self.inner.num_special_tokens_to_add(pair)


class MiniLM:
    max_seq_length = 256

    def __init__(self, directory, threads, dimension):
        self.tokenizer = WordPiece(directory / "tokenizer.json")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        if self.session.get_outputs()[0].shape[-1] != dimension:
            raise ValueError("Incompatible model dimension")

    def encode(self, windows, **kwargs):
        vectors = []
        # One window at a time bounds attention buffer memory and needs no padding.
        for window in windows:
            ids = self.tokenizer.encode(window, add_special_tokens=True)
            if len(ids) > self.max_seq_length:
                ids = ids[: self.max_seq_length - 1] + ids[-1:]
            values = np.asarray([ids], dtype=np.int64)
            result = self.session.run(
                None,
                {
                    "input_ids": values,
                    "attention_mask": np.ones_like(values),
                    "token_type_ids": np.zeros_like(values),
                },
            )
            vector = result[0][0].mean(axis=0)
            vectors.append(vector / max(np.linalg.norm(vector), 1e-12))
        return np.stack(vectors)
