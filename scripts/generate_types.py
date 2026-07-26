from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def type_expression(schema: dict[str, Any]) -> str:
    reference = schema.get("$ref")
    if reference:
        name = str(reference).rsplit("/", maxsplit=1)[-1]
        return f'components["schemas"]["{name}"]'
    if variants := schema.get("anyOf"):
        return " | ".join(type_expression(item) for item in variants)
    if variants := schema.get("oneOf"):
        return " | ".join(type_expression(item) for item in variants)
    if enum := schema.get("enum"):
        return " | ".join(json.dumps(item) for item in enum)
    schema_type = schema.get("type")
    if isinstance(schema_type, list):
        return " | ".join(
            "null" if item == "null" else primitive_type(item) for item in schema_type
        )
    if schema_type == "array":
        item_type = type_expression(schema.get("items", {}))
        return f"Array<{item_type}>"
    if schema_type == "object" or "properties" in schema:
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))
        if properties:
            fields = []
            for name, value in properties.items():
                optional = "" if name in required else "?"
                fields.append(f"{json.dumps(name)}{optional}: {type_expression(value)};")
            return "{ " + " ".join(fields) + " }"
        additional = schema.get("additionalProperties")
        if isinstance(additional, dict):
            return f"{{ [key: string]: {type_expression(additional)} }}"
        return "Record<string, unknown>"
    return primitive_type(str(schema_type))


def primitive_type(schema_type: str) -> str:
    if schema_type == "string":
        return "string"
    if schema_type in {"integer", "number"}:
        return "number"
    if schema_type == "boolean":
        return "boolean"
    if schema_type == "null":
        return "null"
    return "unknown"


def generate(source: Path, target: Path) -> None:
    document = json.loads(source.read_text(encoding="utf-8"))
    schemas = document["components"]["schemas"]
    lines = [
        "/**",
        " * Generated from openapi.json by scripts/generate_types.py.",
        " * Do not edit directly.",
        " */",
        "",
        "export interface components {",
        "  schemas: {",
    ]
    for name, schema in schemas.items():
        lines.append(f"    {json.dumps(name)}: {type_expression(schema)}")
    lines.extend(["  }", "}", ""])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {target}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: generate_types.py OPENAPI_JSON TARGET_TS")
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
