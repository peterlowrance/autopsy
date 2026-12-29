#!/usr/bin/env python3
"""Reference remote-GPU OCR hand-off client for Autopsy.

Reads an Autopsy JSON document (from ``autopsy-cli --format json`` or directly
from ``autopsy-server`` ``POST /extract``), locates every page where
``needs_ocr`` is true along with matching ``images[]`` entries, dispatches each
image to a pluggable HTTP OCR endpoint (or mocks responses in ``--dry-run``
mode), and merges the OCR text back into the document as JSON or Markdown.

Uses only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def fetch_from_server(server_url: str, file_path: Path, timeout: float) -> dict[str, Any]:
    """POST raw bytes of *file_path* to an ``autopsy-server`` ``/extract`` endpoint."""
    url = server_url.rstrip("/") + "/extract"
    data = file_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Filename": file_path.name,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_document(args: argparse.Namespace) -> dict[str, Any]:
    """Load an Autopsy document JSON from ``--input`` or ``--server`` + ``--file``."""
    if args.server:
        if not args.file:
            raise SystemExit("error: --file is required when using --server")
        return fetch_from_server(args.server, Path(args.file), args.timeout)

    if args.input == "-":
        return json.load(sys.stdin)
    return json.loads(Path(args.input).read_text(encoding="utf-8"))


def mock_ocr_image(page_num: int, image: dict[str, Any]) -> str:
    """Offline mock OCR response used by ``--dry-run``."""
    fmt = image.get("format", "unknown")
    w = image.get("width", 0)
    h = image.get("height", 0)
    bbox = image.get("bbox")
    b64_len = len(image.get("data_base64") or "")
    idx = image.get("index", 0)
    return (
        f"[DRY-RUN OCR page={page_num} image_index={idx} "
        f"format={fmt} size={w}x{h} bbox={bbox} b64_chars={b64_len}]"
    )


def call_ocr_endpoint(
    ocr_url: str,
    page_num: int,
    image: dict[str, Any],
    timeout: float,
) -> str:
    """POST a single extracted image payload to a remote OCR HTTP endpoint.

    Expected request JSON:
        {
            "page": int,
            "index": int,
            "format": str,
            "width": int,
            "height": int,
            "bbox": dict | list | None,
            "data_base64": str
        }

    Expected response JSON:
        {"text": "..."}
    """
    payload = {
        "page": page_num,
        "index": image.get("index", 0),
        "format": image.get("format"),
        "width": image.get("width"),
        "height": image.get("height"),
        "bbox": image.get("bbox"),
        "data_base64": image.get("data_base64"),
    }
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        ocr_url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    if isinstance(result, dict):
        return str(result.get("text", ""))
    return str(result)


def merge_ocr(
    doc: dict[str, Any],
    ocr_url: str | None,
    dry_run: bool,
    timeout: float,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Run OCR for every page with ``needs_ocr == True`` and merge results."""
    pages = doc.get("pages") or []
    images = doc.get("images") or []

    images_by_page: dict[int, list[dict[str, Any]]] = {}
    for img in images:
        p = img.get("page")
        if p is not None and not img.get("is_mask", False):
            images_by_page.setdefault(int(p), []).append(img)

    stats = {
        "pages_total": len(pages),
        "pages_needing_ocr": 0,
        "images_dispatched": 0,
    }

    merged_pages: list[str] = []
    for page in pages:
        page_num = int(page.get("number", 0))
        existing = (page.get("content") or "").strip()
        if page.get("needs_ocr"):
            stats["pages_needing_ocr"] += 1
            page_imgs = [
                img for img in images_by_page.get(page_num, []) if img.get("data_base64")
            ]
            ocr_chunks: list[str] = []
            for img in page_imgs:
                stats["images_dispatched"] += 1
                if dry_run:
                    ocr_chunks.append(mock_ocr_image(page_num, img))
                else:
                    assert ocr_url is not None
                    ocr_chunks.append(call_ocr_endpoint(ocr_url, page_num, img, timeout))
            combined = "\n".join(c for c in ([existing] + ocr_chunks) if c)
            page["content"] = combined
            if ocr_chunks:
                page["needs_ocr"] = False
            merged_pages.append(combined)
        else:
            merged_pages.append(existing)

    if stats["pages_needing_ocr"] > 0:
        doc["content"] = "\n\n".join(p for p in merged_pages if p)

    return doc, stats


def render_markdown(doc: dict[str, Any]) -> str:
    """Render merged document pages as simple Markdown."""
    lines: list[str] = []
    meta = doc.get("metadata") or {}
    if meta.get("title"):
        lines.append(f"# {meta['title']}")
        lines.append("")
    for page in doc.get("pages") or []:
        num = page.get("number", 0)
        lines.append(f"## Page {num}")
        lines.append("")
        content = (page.get("content") or "").strip()
        lines.append(content if content else "_(empty)_")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Dispatch Autopsy pages with needs_ocr=true and their extracted images "
            "to a remote OCR endpoint (or run offline with --dry-run)."
        )
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument(
        "--input",
        "-i",
        help="Path to Autopsy JSON output, or '-' to read from stdin.",
    )
    src.add_argument(
        "--server",
        help="Base URL of a running autopsy-server (e.g. http://127.0.0.1:9998).",
    )
    parser.add_argument(
        "--file",
        help="Document path to POST to --server /extract (required with --server).",
    )
    parser.add_argument(
        "--ocr-url",
        help="Remote OCR HTTP POST endpoint URL accepting image JSON and returning {'text': ...}.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip HTTP OCR calls and inject deterministic mock OCR text offline.",
    )
    parser.add_argument(
        "--output-format",
        choices=("json", "markdown"),
        default="json",
        help="Output format (default: json).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="HTTP request timeout in seconds (default: 30.0).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.dry_run and not args.ocr_url:
        parser.error("either --ocr-url or --dry-run is required")

    try:
        doc = load_document(args)
        merged, stats = merge_ocr(doc, args.ocr_url, args.dry_run, args.timeout)
    except urllib.error.URLError as exc:
        print(f"error: HTTP request failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"ocr_handoff: pages={stats['pages_total']} "
        f"needs_ocr={stats['pages_needing_ocr']} "
        f"images_dispatched={stats['images_dispatched']} "
        f"dry_run={args.dry_run}",
        file=sys.stderr,
    )

    if args.output_format == "markdown":
        sys.stdout.write(render_markdown(merged))
    else:
        json.dump(merged, sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
