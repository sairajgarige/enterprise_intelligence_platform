"""CLI entry point to idempotently seed Nexora Technologies Pvt. Ltd. demo workspace."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_DIR.parent
for p in (str(_BACKEND_DIR), str(_REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_URL", "sqlite:///./local_dev.db")
os.environ.setdefault("HF_LOCAL_FILES_ONLY", "true")

from app.core.config import get_settings
from app.db.session import get_session_factory, init_db_engine
from app.services.demo_seed import seed_nexora_demo


def main() -> None:
    settings = get_settings()
    init_db_engine(settings)
    result = seed_nexora_demo(get_session_factory(), settings, index_embeddings=True)
    print("Seeded Nexora Demo Company:", result)


if __name__ == "__main__":
    main()
