#!/usr/bin/env python3
"""Builds the mcp1c settings packs (deploy/packs/*.json) from the descriptions in tools/packs.

A pack is an mcp1c.settings document: profiles, custom tools and prompts that an administrator loads with
the command "Завантажити налаштування MCP". Each pack is a folder with pack.py (PACK, see packlib.Pack) and
the query texts next to it (*.sdbl), so that queries are edited as queries and not as JSON strings.

Usage:
  python tools/packs/build.py           regenerate deploy/packs/*.json
  python tools/packs/build.py --check   fail if a JSON file differs from its description (CI)
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PACKS = ["erp_accounting"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare instead of writing")
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))

    errors = 0
    for name in PACKS:
        pack = importlib.import_module(f"{name}.pack").PACK
        problems = pack.problems()
        for problem in problems:
            print(f"ERROR {name}: {problem}")
        errors += len(problems)
        text = json.dumps(pack.document(), ensure_ascii=False, indent=2) + "\n"
        path = ROOT / "deploy" / "packs" / pack.file
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current == text or problems:
            continue
        if args.check:
            print(f"ERROR {path.relative_to(ROOT)}: differs from tools/packs/{name} (run python tools/packs/build.py)")
            errors += 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"written {path.relative_to(ROOT)}")
    print(f"{len(PACKS)} pack(s), {errors} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
