"""Fetch the two immutable MiniLM artifacts during the image build."""

import hashlib
import os
from pathlib import Path
from urllib.request import urlopen

root = Path(os.environ["ONNX_DIR"])
root.mkdir(parents=True, exist_ok=True)
url = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
files = [
    (
        "tokenizer.json",
        "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
    (
        "onnx/model_quint8_avx2.onnx",
        "model.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    ),
]
for remote, local, digest in files:
    with urlopen(url + remote, timeout=120) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != digest:
        raise RuntimeError("MiniLM checksum mismatch")
    (root / local).write_bytes(content)
