"""Create private, random local secrets once. Never print them."""

import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
template = (root / ".env.example").read_text(encoding="utf-8")
for key in ("POSTGRES_PASSWORD", "JWT_SECRET_KEY"):
    template = template.replace(key + "=\n", key + "=" + secrets.token_hex(32) + "\n")
env_path = root / ".env"
try:
    with env_path.open("x", encoding="utf-8") as f:
        f.write(template)
except FileExistsError:
    if not env_path.is_file():
        raise
    print(".env already exists. Kept your settings unchanged. You can skip this step.")
else:
    print("Created .env. Add provider credentials only if needed.")
