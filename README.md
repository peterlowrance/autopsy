# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It models its output after Xberg's clean `ExtractedImage` hand-off contract.

## Features

- **Pure-Blood & Zero-IO**: Strict `caps: []` core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects (`test_caps: [.Fs]` is used only by corpus tests).
- **OCR-Free & First-Class Image Hand-off**: Extracts embedded images as `ExtractedImage` records (`index`, `page`, `format`, `width`, `height`, `colorspace`, `bits_per_component`, `is_mask`, `bbox`, and raw `data: Vec<u8>`) alongside per-page `needs_ocr: bool` flags for downstream OCR pipelines.
- **Structured JSON Serialization**: `autopsy.to_json(doc)` emits a `JsonDocument` with base64-encoded image payloads (`data_base64`), metadata (`title`, `author`, `subject`, `creator`, `producer`, `created`, `modified`, `language`, `page_count`, `extra`), pages, and warnings.
- **Safety Limits**: Configurable `Limits` and `Options` protect against zip bombs, excessive cell/table repeats, deeply nested Form XObjects, and oversized streams. Generic non-document ZIP archives intentionally return `Error.UnsupportedFormat` (no recursive archive unpacking).

## Supported Formats

| Family | Formats |
|---|---|
| **PDF** | `application/pdf` (text extraction with reading-order assembly, ToUnicode/encoding decoding, image XObject extraction, `FlateDecode`/`LZW`/`ASCII85`/`ASCIIHex`/`DCT`/`JPX` filters, `needs_ocr` accounting) |
| **OOXML** | `.docx`, `.xlsx`, `.pptx` (plus metadata, Markdown tables, speaker notes, embedded media) |
| **ODF & EPUB** | `.odt`, `.ods`, `.odp`, `.epub` (metadata, styles/lists/tables, safe repeat caps, speaker notes, embedded pictures) |
| **OLE2 / CFB** | `.doc`, `.xls`, `.ppt`, `.msg` (plus `application/x-ole-storage` auto-dispatch) |
| **Web, Email & Text** | `.html`, `.xhtml`, `.xml`, `.eml`, `.rtf`, `.csv`, `.json`, `.txt`, `.md` |
| **Standalone Images** | `.jpg`, `.png`, `.webp`, `.gif`, `.tiff`, `.bmp`, `.svg` (header/viewport probe + passthrough) |

## Usage

```blood
import autopsy

pub fn parse_doc(bytes: [u8]) -> str fails { autopsy.Error } {
    let doc = autopsy.extract(bytes)?
    autopsy.to_json(doc)
}
```

For custom options (for example, disabling image extraction):

```blood
let opts = autopsy.Options {
    extract_images: false,
    mime_hint: .None,
    filename_hint: .None,
    limits: autopsy.Limits.default(),
}
let doc = autopsy.extract_with(bytes, opts)?
```

## License

MIT / Apache-2.0
