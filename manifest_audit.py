"""Validate the structure and local icon references of a web app manifest."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

DISPLAY_MODES = {"fullscreen", "standalone", "minimal-ui", "browser", "window-controls-overlay"}
PURPOSES = {"any", "maskable", "monochrome"}
SIZE_RE = re.compile(r"^(?:any|[1-9][0-9]*x[1-9][0-9]*)$")


def audit(data: object, root: Path | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    if not any(isinstance(data.get(k), str) and data[k].strip() for k in ("name", "short_name")):
        errors.append("name or short_name must be a non-empty string")
    start = data.get("start_url")
    if start is not None:
        if not isinstance(start, str) or not start.strip():
            errors.append("start_url must be a non-empty string")
        else:
            try:
                start_parts = urlsplit(start)
            except ValueError:
                errors.append("start_url must be a valid URL reference")
            else:
                if start_parts.scheme.lower() not in ("", "http", "https"):
                    errors.append("start_url must not use a dangerous or unsupported scheme")
    display = data.get("display")
    if display is not None and (not isinstance(display, str) or display not in DISPLAY_MODES):
        errors.append("display must be a recognized display mode")
    icons = data.get("icons", [])
    if not isinstance(icons, list):
        errors.append("icons must be an array")
        return errors
    for i, icon in enumerate(icons):
        label = f"icons[{i}]"
        if not isinstance(icon, dict):
            errors.append(f"{label} must be an object")
            continue
        src = icon.get("src")
        if not isinstance(src, str) or not src.strip():
            errors.append(f"{label}.src must be a non-empty string")
        else:
            try:
                parsed = urlsplit(src)
            except ValueError:
                errors.append(f"{label}.src must be a valid URL reference")
            else:
                if parsed.scheme or parsed.netloc:
                    if parsed.scheme and parsed.scheme.lower() not in ("https", "http"):
                        errors.append(f"{label}.src uses an unsupported URL scheme")
                elif root is not None:
                    rel = unquote(parsed.path)
                    # A leading slash is origin-root-relative in a manifest URL,
                    # not an absolute filesystem path. Map it beneath the
                    # selected local root before checking containment.
                    if rel.startswith("/"):
                        rel = rel.lstrip("/")
                    candidate = (root / rel).resolve()
                    base = root.resolve()
                    if candidate != base and base not in candidate.parents:
                        errors.append(f"{label}.src escapes the manifest root")
                    elif not candidate.is_file():
                        errors.append(f"{label}.src local file does not exist: {rel}")
        sizes = icon.get("sizes")
        if sizes is not None:
            if not isinstance(sizes, str) or not sizes.strip() or any(not SIZE_RE.fullmatch(x) for x in sizes.split()):
                errors.append(f"{label}.sizes must contain dimensions like 192x192 or any")
        purpose = icon.get("purpose")
        if purpose is not None:
            if not isinstance(purpose, str) or not purpose.strip() or not set(purpose.split()) <= PURPOSES:
                errors.append(f"{label}.purpose contains an unsupported token")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a web app manifest JSON and local icon references.")
    parser.add_argument("manifest", type=Path, help="manifest JSON file")
    parser.add_argument("--root", type=Path, help="root used to resolve local icon paths (defaults to manifest directory)")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read manifest: {exc}", file=sys.stderr)
        return 2
    errors = audit(data, args.root or args.manifest.resolve().parent)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("OK: manifest structure and local icon references are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
