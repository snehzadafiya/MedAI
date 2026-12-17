import asyncio
import threading

import numpy as np

from app.core.config import settings as cfg

_lock = threading.RLock()
_model = None


def model():
    global _model
    with _lock:
        if _model is None:
            if cfg.onnx_dir:
                from app.rag.compact import MiniLM

                _model = MiniLM(cfg.onnx_dir, cfg.cpu_threads, cfg.embedding_dimension)
                return _model
            import torch
            from sentence_transformers import SentenceTransformer

            torch.set_num_threads(cfg.cpu_threads)
            m = SentenceTransformer(
                cfg.embedding_model, device="cpu", trust_remote_code=False
            )
            if m.get_embedding_dimension() != cfg.embedding_dimension:
                raise ValueError("Incompatible model dimension")
            _model = m
        return _model


def encode(texts):
    """Mean-pool smaller windows so a long parent chunk is never silently truncated."""
    with _lock:
        m = model()
        window = m.max_seq_length - m.tokenizer.num_special_tokens_to_add(pair=False)
        windows = []
        bounds = [0]
        for text in texts:
            tokens = m.tokenizer.encode(
                text, add_special_tokens=False, truncation=False, verbose=False
            )
            for i in range(0, len(tokens), window):
                windows.append(
                    m.tokenizer.decode(tokens[i : i + window], skip_special_tokens=True)
                )
            bounds.append(len(windows))
        matrix = m.encode(
            windows,
            batch_size=cfg.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        result = []
        for i, j in zip(bounds, bounds[1:]):
            v = np.mean(matrix[i:j], axis=0)
            norm = np.linalg.norm(v)
            if (
                v.shape != (cfg.embedding_dimension,)
                or not np.isfinite(norm)
                or norm == 0
            ):
                raise ValueError("Invalid embedding")
            result.append((v / norm).tolist())
        return result


async def embed(texts):
    return await asyncio.to_thread(encode, texts)
