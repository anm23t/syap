import ast
import json
from pathlib import Path

from src.export_openapi import CONTRACT
from src.main import app


def test_inner_layers_are_independent():
    root = Path(__file__).parents[2] / "src"
    for layer in ("domain", "application"):
        sources = list(root.glob(f"modules/*/{layer}/**/*.py")) + list(
            root.glob(f"shared/{layer}/**/*.py")
        )
        assert sources
        for path in sources:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = [
                n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module
            ]
            imports += [
                a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
            ]
            for module in imports:
                parts = module.split(".")
                assert parts[0] not in {
                    "fastapi",
                    "pydantic",
                    "sqlalchemy",
                    "asyncpg",
                    "aiokafka",
                    "httpx",
                }, path
                assert not {"presentation", "infrastructure", "core"}.intersection(parts), path
                if layer == "domain":
                    assert "application" not in parts, path


def test_exported_openapi_matches_server():
    schema = app.openapi()
    assert schema == json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert "ProblemDetails" in schema["components"]["schemas"]
    for path, methods in schema["paths"].items():
        if path != "/health":
            assert path.startswith("/api/v1/")
            for method in methods.values():
                error = method["responses"]["422"]["content"]["application/problem+json"]
                assert error["schema"]["$ref"] == "#/components/schemas/ProblemDetails"
