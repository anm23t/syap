"""Экспорт HTTP-контракта для проверки и генерации клиента."""

import json
from pathlib import Path

from src.main import app

CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "openapi" / "openapi.json"


if __name__ == "__main__":
    CONTRACT.parent.mkdir(parents=True, exist_ok=True)
    CONTRACT.write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
