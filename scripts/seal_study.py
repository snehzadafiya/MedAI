"""Seal a developer-owned, unbilled project key. Keep both outputs out of Git."""

import sys
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    if sys.argv[1:] != ["--unbilled-project"]:
        sys.exit("First verify a project with no billing, then use --unbilled-project")
    api_key = dotenv_values(ROOT / ".env", interpolate=False).get("GOOGLE_API_KEY", "")
    if not api_key or len(api_key) < 25:
        sys.exit("Set GOOGLE_API_KEY in .env")
    code = Fernet.generate_key()
    sealed = Fernet(code).encrypt(api_key.encode())
    with (ROOT.parent / "MedAI-private.key").open("xb") as f:
        f.write(code)
    with (ROOT.parent / "MedAI-envelope.env").open("xb") as f:
        f.write(b"STUDY_ENVELOPE=" + sealed + b"\n")
    print(
        "Saved the private pass file and a separate encrypted Render variable outside the repository."
    )
