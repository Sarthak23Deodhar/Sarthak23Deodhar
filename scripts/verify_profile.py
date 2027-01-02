"""
CI & local validation gate for Sarthak23Deodhar's profile repository.

Checks:
1. Every SVG referenced via src="..." or srcset="..." in README.md exists on disk.
2. Every SVG in assets/ is valid well-formed XML with <svg> root.
3. No forbidden <script> tags, external @import rules, or external <image> hrefs
   (blocked inside GitHub <img> / Camo proxy).
4. Every SVG stays lean (< 250 KB) and zero orphan SVGs exist in assets/.
"""

import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
ASSETS = os.path.join(ROOT, "assets")
MAX_BYTES = 250_000


def main() -> int:
    errors: list[str] = []

    with open(README, "r", encoding="utf-8") as f:
        readme_text = f.read()

    refs = sorted(set(re.findall(r'(?:src|srcset)="(assets/[^"]+\.svg)"', readme_text)))
    if not refs:
        errors.append("README.md references zero SVG assets.")

    for rel in refs:
        full = os.path.join(ROOT, rel)
        if not os.path.exists(full):
            errors.append(f"Missing SVG referenced by README.md: {rel}")

    svg_files = sorted(f for f in os.listdir(ASSETS) if f.endswith(".svg"))
    for fn in svg_files:
        path = os.path.join(ASSETS, fn)
        sz = os.path.getsize(path)
        if sz > MAX_BYTES:
            errors.append(f"{fn} exceeds {MAX_BYTES} bytes ({sz} bytes)")

        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()

        if "<script" in raw.lower():
            errors.append(f"{fn} contains forbidden <script> tag")
        if "@import" in raw.lower():
            errors.append(f"{fn} contains external @import (blocked inside GitHub <img>)")
        if re.search(r'<image[^>]+href="https?://', raw, flags=re.I):
            errors.append(f"{fn} contains external <image> URL (blocked inside GitHub <img>)")

        try:
            root = ET.fromstring(raw)
            if not root.tag.endswith("svg"):
                errors.append(f"{fn} root tag is not <svg>: {root.tag}")
        except ET.ParseError as exc:
            errors.append(f"{fn} XML parse error: {exc}")

    ref_basenames = {os.path.basename(r) for r in refs}
    orphans = [f for f in svg_files if f not in ref_basenames]
    if orphans:
        errors.append(f"Orphan SVGs in assets/ not referenced by README.md: {orphans}")

    if errors:
        print("PROFILE VALIDATION FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"PROFILE VALIDATION PASSED: {len(svg_files)}/{len(refs)} dual-theme SVGs valid, zero forbidden elements, all under {MAX_BYTES // 1000} KB.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
