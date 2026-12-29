# Remote-GPU OCR Hand-off Example

`ocr_handoff.py` is a zero-dependency Python 3 (stdlib-only) reference script showing how to pair Autopsy's OCR-free extraction with an external HTTP OCR service (for example, a remote GPU worker running Surya, PaddleOCR, Tesseract, or a VLM).

## How It Works

1. Reads an Autopsy JSON document from either:
   - `autopsy-cli --format json` (via `--input file.json` or `--input -`), or
   - a running `autopsy-server` `POST /extract` endpoint (via `--server http://127.0.0.1:9998 --file doc.pdf`).
2. Finds every page where `needs_ocr` is `true` and collects matching non-mask `images[]` entries (`index`, `format`, `width`, `height`, `bbox`, `data_base64`).
3. Dispatches each image via HTTP `POST` to `--ocr-url` (or generates deterministic mock text with `--dry-run`).
4. Merges the returned text back into `pages[].content` and `content`, clears `needs_ocr` on pages that received OCR text, and prints JSON or Markdown to stdout.

## OCR Endpoint Contract

Request (`POST <ocr-url>`, `Content-Type: application/json`):

```json
{
  "page": 1,
  "index": 0,
  "format": "jpeg",
  "width": 1200,
  "height": 1600,
  "bbox": null,
  "data_base64": "..."
}
```

Response (`200 OK`, `Content-Type: application/json`):

```json
{
  "text": "Recognized text from the image"
}
```

## Usage

```sh
# Show CLI help
python3 examples/ocr_handoff/ocr_handoff.py --help

# Offline dry-run from autopsy-cli JSON output
/tmp/autopsy-cli --format json scan.pdf | \
  python3 examples/ocr_handoff/ocr_handoff.py --input - --dry-run --output-format markdown

# Live hand-off via autopsy-server + remote OCR endpoint
python3 examples/ocr_handoff/ocr_handoff.py \
  --server http://127.0.0.1:9998 \
  --file scan.pdf \
  --ocr-url https://ocr-gpu.internal/v1/ocr \
  --output-format json
```
