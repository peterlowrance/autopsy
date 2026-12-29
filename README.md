# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It models its output after Xberg's clean `ExtractedImage` hand-off contract.

## Features

- **Pure-Blood & Zero-IO Core**: Strict `caps: []` core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects (`test_caps: [.Fs]` is used only by corpus tests).
- **OCR-Free & First-Class Image Hand-off**: Extracts embedded images as `ExtractedImage` records (`index`, `page`, `format`, `width`, `height`, `colorspace`, `bits_per_component`, `is_mask`, `bbox`, and raw `data: Vec<u8>`) alongside per-page `needs_ocr: bool` flags for downstream OCR pipelines.
- **Structured JSON Serialization**: `autopsy.to_json(doc)` emits a `JsonDocument` with base64-encoded image payloads (`data_base64`), metadata (`title`, `author`, `subject`, `creator`, `producer`, `created`, `modified`, `language`, `page_count`, `extra`), pages, and warnings.
- **Legacy Charset Auto-Detection (v0.3)**: Pure-Blood compact O(1) lookup tables detect and decode UTF-16LE/BE (BOM and BOM-less), Shift_JIS / CP932, EUC-JP, GBK / GB2312, Big5, EUC-KR, Windows-1251, KOI8-R, Windows-1252, and ISO-8859-1/2/15, with a zero-allocation fast path for valid UTF-8 and ASCII.
- **CLI & HTTP REST Server (v0.3)**: Workspace binaries [`tools/cli`](tools/cli/main.blood) (`autopsy_cli`: `--detect`, `--format json|markdown|text`, `--images-dir`, `--no-images`, `--readability`, `--password`, `--mime`, `--max-bytes`, stdin `-`) and [`tools/server`](tools/server/main.blood) (`autopsy_server`: `GET /health`, `POST /detect`, `POST /extract`, default `127.0.0.1:9998`).
- **Safety Limits**: Configurable `Limits` and `Options` protect against zip bombs, excessive cell/table repeats, deeply nested Form XObjects, and oversized streams. Generic non-document ZIP archives intentionally return `Error.UnsupportedFormat` (no recursive archive unpacking).

## Supported Formats

| Family | Formats & Depth Features |
|---|---|
| **PDF** | `application/pdf` (reading-order text, ToUnicode/encoding decoding, `Flate`/`LZW`/`ASCII85`/`ASCIIHex`/`BrotliDecode` + predictors/`DCT`/`JPX` filters, **`/ObjStm` unpacking**, **CCITTFax G3/G4 -> PNG**, **AcroForms**, **XFA**, **page annotations & links**, **embedded file attachments**, **Standard Security Handler V=1/2/4/5 (RC4-40/128, AES-128-CBC, AES-256-CBC R5/R6) with empty-password auto-unlock**, `needs_ocr` accounting) |
| **OOXML** | `.docx`, `.xlsx`, `.pptx`, **`.xlsb`** (BIFF12), **`.vsdx`** (Visio), **`.xps`** (OpenXPS) — metadata, Markdown tables, speaker notes, **embedded OLE objects**, **WMF/EMF metafile text & preservation** |
| **Apple iWork** | **`.pages`**, **`.numbers`**, **`.key`** (modern IWA/Snappy + legacy XML) |
| **ODF & EPUB** | `.odt`, `.ods`, `.odp`, `.epub`, flat ODF (**`.fodt`**, **`.fods`**, **`.fodp`**) |
| **Legacy Microsoft / OLE2** | `.doc`, `.xls`, `.ppt`, `.msg` (incl. **RTF `\fromhtml1`**), **`.one`** (OneNote), **`.pub`** (Publisher), **`.vsd`** (Visio), **`.pst`** (Outlook PST), plus `application/x-ole-storage` auto-dispatch |
| **E-books, Archives & Misc** | **`.ipynb`**, **`.mbox`**, **`.tnef`** (`winmail.dat`), **`.ics`**, **`.vcf`**, **`.wpd`**, **`.hwp`**, **`.chm`**, **`.mobi`**, **`.fb2`**, **`.rss`**, **`.atom`**, **`.srt`**, **`.vtt`**, **`.warc`**, **`.wacz`** |
| **Data, Media & Code** | **`.parquet`**, **`.arrow`**, **`.sqlite`**, **`.flac`**, **`.mp3`**, **`.ogg`**, **`.mp4`**, **`.m4a`**, **`.wav`**, **ELF / Mach-O / PE**, **source code** |
| **Web, Email & Text** | `.html` (with optional **`readability: true`** boilerplate stripping), `.xhtml`, `.xml`, `.eml`, `.rtf` (with **embedded `\objdata` image extraction**), `.csv`, `.tsv`, `.yaml`, `.toml`, `.json`, `.txt`, `.md` (with **legacy charset auto-detection**) |
| **Standalone Images** | `.jpg`, `.png`, `.webp`, `.gif`, `.tiff`, `.bmp`, `.svg`, **`.heic`**, **`.heif`**, **`.avif`**, **`.jxl`**, **`.jp2`**, **`.j2k`**, **`.jpx`**, **`.jb2`**, **`.psd`**, **`.ico`** (header/viewport probe + **EXIF / XMP / IPTC** metadata + passthrough) |

> **Security note on PDF decryption:** PDF Standard Security Handler decryption (`RC4-40/128`, `AES-128-CBC`, `AES-256-CBC` R5/R6) is implemented strictly for **reading** user-provided documents (including empty-password auto-unlock for owner-only permissions restrictions). Blood's cryptography (`std.crypto`) and these pure-Blood decryption helpers are pre-alpha and unaudited — do not rely on them for security-critical encryption.

## Usage

```blood
import autopsy

pub fn parse_doc(bytes: [u8]) -> str fails { autopsy.Error } {
    let doc = autopsy.extract(bytes)?
    autopsy.to_json(doc)
}
```

For custom options (for example, providing a PDF password or enabling HTML readability mode):

```blood
let opts = autopsy.Options {
    extract_images: true,
    mime_hint: .None,
    filename_hint: .None,
    password: .Some("secret"),
    readability: true,
    limits: autopsy.Limits.default(),
}
let doc = autopsy.extract_with(bytes, opts)?
```

### CLI & HTTP Server

```sh
# Build workspace binaries
blood build --opt 3 autopsy_cli.main -o /tmp/autopsy-cli
blood build --opt 3 autopsy_server.main -o /tmp/autopsy-server

# CLI extraction / detection
/tmp/autopsy-cli --detect report.pdf
/tmp/autopsy-cli --format markdown --images-dir ./imgs report.pdf
/tmp/autopsy-cli --format text - < note.txt

# HTTP REST server (default http://127.0.0.1:9998)
/tmp/autopsy-server --host 127.0.0.1 --port 9998
curl -s http://127.0.0.1:9998/health
curl -s --data-binary @report.pdf -H "X-Filename: report.pdf" "http://127.0.0.1:9998/extract?format=markdown"
```

## Benchmarks

Head-to-head in-memory extraction benchmark over **68 real Apache Tika test files** (`11,108,383` bytes / `10.59 MiB` across 26 formats listed in [`tools/bench/corpus.txt`](tools/bench/corpus.txt)), with OCR disabled across all three engines.

### Overall Comparison

| Engine | Files OK | ms/pass | Throughput (MB/s) | Peak RSS | Relative Speed | Relative Memory |
|---|---:|---:|---:|---:|---:|---:|
| **`autopsy` v0.3 (`-O3`)** | **68/68** | **46.38** | **239.49** | **20,464 KB (20.0 MiB)** | **1.00× (fastest)** | **1.00× (lowest)** |
| Rust `omniparse` 0.6.8 (`--release`) | 62/68 | 176.40 | 62.97 | 54,936 KB (53.6 MiB) | 3.80× slower | 2.68× RSS |
| Apache Tika 3.4.0 (OpenJDK 21, warmed) | 68/68 | 1,958.38 | 5.67 | 784,024 KB (765.6 MiB) | 42.22× slower | 38.31× RSS |

Per-pass `autopsy` v0.3 runtime footprint: `13,486` heap allocations, `39,270 KB` heap allocated, **`0` buffer copies**.

> **Tika cold-start note:** On a single-pass cold invocation (`--warmup 0 --iters 1`, cached PDFBox font list), Apache Tika 3.4.0 took **5,981.82 ms** (`1.86 MB/s`) with `parser_init = 1,214.21 ms` and **Peak RSS 381,788 KB (372.8 MiB)**. The very first run before PDFBox built its on-disk font cache took `9,389.67 ms` on pass 0 (`parser_init = 1,353.69 ms`).

### Key Per-Format Comparison (`ms/pass`)

| Format | `autopsy` v0.3 | Rust `omniparse` 0.6.8 | Apache Tika 3.4.0 (warmed) |
|---|---:|---:|---:|
| `pdf` | **22.25** | 57.32 (2.58× slower) | 273.72 (12.3× slower) |
| `docx` | 0.70 | **0.69** (0.99×) | 66.87 (95.5× slower) |
| `xlsx` | **0.53** | 1.40 (2.64× slower) | 42.93 (81.0× slower) |
| `pptx` | **0.83** | 1.05 (1.27× slower) | 93.18 (112.3× slower) |
| `doc` | **0.53** | 43.15 (81.42× slower) | 160.67 (303.2× slower) |
| `xls` | **5.42** | 42.29 (7.80× slower) | 434.53 (80.2× slower) |
| `ppt` | **0.20** | 8.36 (41.80× slower) | 85.68 (428.4× slower) |
| `msg` | **0.38** | 1.31 (3.45× slower) | 47.28 (124.4× slower) |
| `odt` | **0.26** | 0.32 (1.23× slower) | 45.20 (173.8× slower) |
| `ods` | **0.20** | 0.34 (1.70× slower) | 53.50 (267.5× slower) |
| `odp` | **0.88** | 1.34 (1.52× slower) | 185.02 (210.3× slower) |
| `epub` | **6.03** | 8.28 (1.37× slower) | 61.04 (10.1× slower) |
| `rtf` | **4.68** | 6.30 (1.35× slower) | 224.90 (48.1× slower) |
| `html` | 0.45 | **0.20** (0.44×)\* | 17.29 (38.4× slower) |
| `eml` | 0.62 | **0.29** (0.47×) | 23.16 (37.4× slower) |
| `xml` | **1.10** | 2.46 (2.24× slower) | 56.42 (51.3× slower) |

*\*Rust `omniparse` skipped 1 of the 3 `.html` files (`big-preamble.html`) with an error.*

### 821-File External Non-Tika Corpus (`autopsy` v0.3)

Validated across **821 external real-world files** (357 PDFs, 108 XLSX, 70 XLS, 63 PNG, 42 XLSB, 28 ODS, 17 TSV, 15 HTML, 15 JPG, 13 DOCX, 10 JP2, 5 J2K, 1 JB2, and more):

| Metric | `autopsy` v0.3 (`-O3`) |
|---|---:|
| Files processed | **821 / 821** |
| `OK` | **793** |
| `Encrypted` (locked / password-required) | **15** |
| `Malformed` | **11** |
| `LimitExceeded` | **2** |
| `UnsupportedFormat` | **0** |
| Crashes / panics | **0** |
| JP2 / J2K / JB2 (`16` files) | **16 / 16 `OK`** |
| Total wall time | **1,965.43 ms** |
| PDF time (`357` files) | **1,875.85 ms** |

Legacy Shift-JIS / CP932 auto-detection was verified end-to-end on `test_mskanji.csv` (`70 B` -> `142 B` clean UTF-8 Markdown table with `名前`, `年齢`, `住所`).

### Methodology & Caveats

- **Corpus & I/O**: 68 real Apache Tika test files (`11,108,383` bytes total, `10.59 MiB`) pre-loaded into memory before timing so disk I/O is excluded from all three engines.
- **Throughput units**: All throughput numbers above use decimal MB/s (`bytes / 1,000,000 / seconds`). In binary MiB/s: `autopsy` v0.3 (`cae7955`, `-O3`) = `228.40 MiB/s`, `omniparse` = `60.06 MiB/s`, Tika 3.4.0 warmed = `5.41 MiB/s`.
- **OCR disabled**: `autopsy` is OCR-free by design; `omniparse` was built with default features (no OCR); Apache Tika 3.4.0 (`tika-app-3.4.0.jar`, OpenJDK 21.0.13) used `AutoDetectParser` + `BodyContentHandler(-1)` + `TesseractOCRConfig.setSkipOcr(true)` (and `tesseract` is not installed in the benchmark environment).
- **Warmup & memory measurement**: `autopsy` (`--iters 10`), `omniparse` (1 warmup + 10 timed passes), and Tika (2 warmup passes + 10 timed passes, default JVM flags) all measured Peak RSS via Python `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss`.
- **Errors & scope**: Rust `omniparse` errored on 6/68 files (`baseball.gif`, `testGIF.gif`, `testBMP.bmp`, `big-preamble.html`, `test-with-unpack.json`, `test.json`). On the 62-file matched subset, `omniparse` averaged `179.66 ms/pass` (`57.90 MB/s`, Peak RSS `55,160 KB`). Apache Tika supports 1,000+ formats and richer metadata/format depth across its parser ecosystem; `autopsy` targets core document/office/web/email/data/media/image formats in pure zero-I/O Blood.
- **Reproduce `autopsy` numbers**:
  ```bash
  blood build --opt 3 autopsy_bench.main -o /tmp/autopsy-bench-v3
  /tmp/autopsy-bench-v3 --iters 10
  ```

## License

MIT / Apache-2.0
