# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

[![CI](https://github.com/peterlowrance/autopsy/actions/workflows/ci.yml/badge.svg)](https://github.com/peterlowrance/autopsy/actions/workflows/ci.yml)

<p align="center">
  <img src="assets/autopsy-promo.webp" alt="Autopsy v0.5.1 demo: PDF to Markdown extraction, OCR-free image hand-off, throughput and peak memory benchmarks" width="900">
</p>

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It models its output after Xberg's clean `ExtractedImage` hand-off contract. Built on Blood `0.0.26`.

## Features

- **Pure-Blood & Zero-IO Core**: Strict `caps: []` core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects (`test_caps: [.Fs]` is used only by corpus tests).
- **OCR-Free & First-Class Image Hand-off**: Extracts embedded images as `ExtractedImage` records (`index`, `page`, `format`, `width`, `height`, `colorspace`, `bits_per_component`, `is_mask`, `bbox`, and raw `data: Vec<u8>`) alongside per-page `needs_ocr: bool` flags for downstream OCR pipelines. See [`examples/ocr_handoff/`](examples/ocr_handoff/) for a reference integration.
- **Structural RAG Chunking**: `autopsy.chunk(doc, opts)` splits extracted documents into structure-aware chunks (`Chunk { index, text, page_start, page_end, heading, char_offset }`) respecting pages, Markdown headings, paragraphs, sentences, UTF-8 word boundaries, and configurable overlap.
- **Structured JSON Serialization**: `autopsy.to_json(doc)` emits a `JsonDocument` with base64-encoded image payloads (`data_base64`), metadata (`title`, `author`, `subject`, `creator`, `producer`, `created`, `modified`, `language`, `page_count`, `extra`), pages, and warnings.
- **Legacy Charset Auto-Detection**: Pure-Blood compact O(1) lookup tables with **bigram charset scoring** detect and decode UTF-16LE/BE (BOM and BOM-less), **ISO-2022-JP**, Shift_JIS / CP932, EUC-JP, GBK / GB2312, Big5, EUC-KR, Windows-1251, KOI8-R, Windows-1252, **Windows-1253/1254/1255/1256**, **TIS-620**, and ISO-8859-1/2/15, with a zero-allocation fast path for valid UTF-8 and ASCII.
- **CLI & HTTP REST Server**: Workspace binaries [`tools/cli`](tools/cli/main.blood) (`autopsy_cli`: `--detect`, `--format json|markdown|text`, `--images-dir`, `--no-images`, `--readability`, `--password`, `--mime`, `--max-bytes`, stdin `-`) and [`tools/server`](tools/server/main.blood) (`autopsy_server`: `GET /health`, `POST /detect`, `POST /extract`, default `127.0.0.1:9998`).
- **Safety Limits**: Configurable `Limits` and `Options` protect against zip bombs, excessive cell/table repeats, deeply nested Form XObjects, and oversized streams. Generic non-document ZIP archives intentionally return `Error.UnsupportedFormat` (no recursive archive unpacking).

## Supported Formats

| Family | Formats & Depth Features |
|---|---|
| **PDF** | `application/pdf` (reading-order text, ToUnicode/encoding decoding, **JIS H/V CMap support**, **ISO 32000-1 `/ActualText` marked content**, `Flate`/`LZW`/`ASCII85`/`ASCIIHex`/`BrotliDecode` + predictors/`DCT`/`JPX` filters, **wrong-`/Length` stream recovery**, **`/ObjStm` unpacking**, **document outlines**, **CCITTFax G3/G4 -> PNG**, **AcroForms**, **XFA**, **page annotations, links & PDF 2.0 UTF-8 highlights**, **embedded file attachments**, **Standard Security Handler V=1/2/4/5 (RC4-40/128, AES-128-CBC, AES-256-CBC R5/R6) with empty-password auto-unlock**, `needs_ocr` accounting) |
| **OOXML** | `.docx`, `.xlsx`, `.pptx`, **`.xlsb`** (BIFF12), **`.vsdx`** (Visio), **`.xps`** (OpenXPS), **Word 2006 Flat OPC XML** (`<pkg:package>`) — metadata, Markdown tables, speaker notes, **slide-master footers**, **comments & SmartArt**, **embedded OLE objects**, **WMF/EMF metafile text & preservation**, lenient Central-Directory ZIP fallback for non-UTF-8 / local-header-mismatch spreadsheets |
| **Apple iWork** | **`.pages`**, **`.numbers`**, **`.key`** (modern IWA/Snappy + legacy XML) |
| **ODF & EPUB** | `.odt`, `.ods`, `.odp`, **`.odg`** (OpenDocument Graphics), `.epub`, flat ODF (**`.fodt`**, **`.fods`**, **`.fodp`**) — **headers, footers, notes, and master slide footers** |
| **Legacy Microsoft / OLE2** | `.doc` (incl. **`ObjectPool` embedded docs**), `.xls`, `.ppt` (incl. **`SlideListWithText` & embedded `Package`/`CONTENTS`/OOXML**), `.msg` (incl. **HTML/RTF body priority, `\fromhtml1`, & recipient extraction**), **`.one`** (OneNote), **`.pub`** (Publisher), **`.vsd`** (Visio), **`.pst`** (Outlook PST), **master slide text, embedded OLE objects, textboxes, and Excel date formatting**, plus `application/x-ole-storage` auto-dispatch |
| **Publishing, Academic & Outlines** | **`.hwpx`** (Korean OWPML), **`.hwp`**, **`.tex`** (LaTeX), **`.bib`** (BibTeX), **`.adoc`** (AsciiDoc), **`.rst`** (reStructuredText), **`.org`** (Org-mode), **JATS XML**, **DocBook XML**, **`.opml`**, **`.wpd`**, **`.chm`**, **`.mobi`**, **`.fb2`** |
| **E-books, Archives & Misc** | **`.ipynb`**, **`.mbox`**, **`.mhtml`/`.mht`** (MIME web archive), **`.tnef`** (`winmail.dat`), **`.ics`**, **`.vcf`**, **`.rss`**, **`.atom`**, **`.srt`**, **`.vtt`**, **`.warc`**, **`.wacz`** |
| **Data, Media & Code** | **`.parquet`**, **`.arrow`**, **`.sqlite`**, **`.flac`**, **`.mp3`**, **`.ogg`**, **`.mp4`**, **`.m4a`**, **`.wav`**, **ELF / Mach-O / PE**, **source code** |
| **Web, Email & Text** | `.html` (with optional **`readability: true`** boilerplate stripping), `.xhtml`, `.xml`, `.eml` (with **recursive document attachment extraction**), `.rtf` (with **embedded `\objdata` image, OLE2, OLE1 Package & PDF extraction**), `.csv`, `.tsv`, `.yaml`, `.toml`, `.json`, `.txt`, `.md` (with **legacy charset auto-detection & bigram scoring**) |
| **Standalone Images** | `.jpg`, `.png`, `.webp`, `.gif`, `.tiff`, `.bmp`, `.svg` (with **`<text>` & `<desc>` extraction**), **`.heic`**, **`.heif`**, **`.avif`**, **`.jxl`**, **`.jp2`**, **`.j2k`**, **`.jpx`**, **`.jb2`**, **`.psd`**, **`.ico`** (header/viewport probe + **EXIF / XMP / IPTC** metadata + passthrough) |

> **Security note on PDF decryption:** PDF Standard Security Handler decryption (`RC4-40/128`, `AES-128-CBC`, `AES-256-CBC` R5/R6) is implemented strictly for **reading** user-provided documents (including empty-password auto-unlock for owner-only permissions restrictions). Blood's cryptography (`std.crypto`) and these pure-Blood decryption helpers are pre-alpha and unaudited — do not rely on them for security-critical encryption.

## Usage

```blood
import autopsy

pub fn parse_doc(bytes: [u8]) -> str fails { autopsy.Error } {
    let doc = autopsy.extract(bytes)?
    autopsy.to_json(doc)
}
```

For custom options (for example, providing a PDF password, enabling HTML readability mode, or chunking for RAG):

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
let chunks = autopsy.chunk(doc, autopsy.ChunkOptions.default())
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

Head-to-head in-memory extraction benchmark over **68 real Apache Tika test files** (`11,108,383` bytes / `10.59 MiB` across 26 formats listed in [`tools/bench/corpus.txt`](tools/bench/corpus.txt)), with OCR disabled across all four engines.

### Overall Comparison

| Engine | Files OK | ms/pass | Throughput (MB/s) | Peak RSS | Relative Speed | Relative Memory |
|---|---:|---:|---:|---:|---:|---:|
| **`autopsy` (`-O3`)** | **68/68** | **52.88** | **210.04** | **20,260 KB (19.8 MiB)** | **1.00× (fastest)** | **1.00× (lowest)** |
| Rust `omniparse` 0.6.8 (`--release`) | 62/68 | 176.40 | 62.97 | 54,936 KB (53.6 MiB) | 3.34× slower | 2.71× RSS |
| Apache Tika 3.4.0 (OpenJDK 21, warmed) | 68/68 | 1,958.38 | 5.67 | 784,024 KB (765.6 MiB) | 37.03× slower | 38.70× RSS |
| Rust `xberg` v2.0.0-rc.1 (`--release`) | 58/68 | 2,806.43 | 3.96 | 140,136 KB (136.9 MiB) | 53.07× slower | 6.92× RSS |

Per-pass `autopsy` runtime footprint: `7,929` heap allocations, `44,852 KB` heap allocated, **`0` buffer copies**.

> **Tika cold-start note:** On a single-pass cold invocation (`--warmup 0 --iters 1`, cached PDFBox font list), Apache Tika 3.4.0 took **5,981.82 ms** (`1.86 MB/s`) with `parser_init = 1,214.21 ms` and **Peak RSS 381,788 KB (372.8 MiB)**.

### Key Per-Format Comparison (`ms/pass`)

| Format | `autopsy` | Rust `omniparse` 0.6.8 | Apache Tika 3.4.0 (warmed) | Rust `xberg` v2.0.0-rc.1 |
|---|---:|---:|---:|---:|
| `pdf` | **16.68** | 57.32 (3.44×) | 273.72 (16.4×) | 1,688.37 (101.2×) |
| `docx` | **0.68** | 0.69 (1.01×) | 66.87 (98.3×) | 19.00 (27.9×) |
| `xlsx` | **0.57** | 1.40 (2.46×) | 42.93 (75.3×) | 24.91 (43.7×) |
| `pptx` | **0.87** | 1.05 (1.21×) | 93.18 (107.1×) | 15.12 (17.4×) |
| `doc` | **6.18** | 43.15 (6.98×) | 160.67 (26.0×) | 10.68 (1.73×) |
| `xls` | **4.56** | 42.29 (9.27×) | 434.53 (95.3×) | 17.40 (3.82×) |
| `ppt` | **1.24** | 8.36 (6.74×) | 85.68 (69.1×) | 28.66 (23.1×) |
| `msg` | **1.06** | 1.31 (1.24×) | 47.28 (44.6×) | 15.51 (14.6×) |
| `odt` | 0.49 | **0.32** (0.65×) | 45.20 (92.2×) | 9.06 (18.5×) |
| `ods` | **0.33** | 0.34 (1.03×) | 53.50 (162.1×) | 12.80 (38.8×) |
| `odp` | 1.52 | **1.34** (0.88×) | 185.02 (121.7×) | 15.49 (10.2×) |
| `epub` | **6.98** | 8.28 (1.19×) | 61.04 (8.7×) | 314.65 (45.1×) |
| `rtf` | **6.18** | 6.30 (1.02×) | 224.90 (36.4×) | 79.91 (12.9×) |
| `html` | 0.30 | **0.20** (0.67×)\* | 17.29 (57.6×) | 172.84 (576.1×) |
| `eml` | 0.49 | **0.29** (0.59×) | 23.16 (47.3×) | 23.29 (47.5×) |
| `xml` | 3.12 | **2.46** (0.79×) | 56.42 (18.1×) | 279.31 (89.5×) |

*\*Rust `omniparse` skipped 1 of the 3 `.html` files (`big-preamble.html`) with an error. Rust `xberg` (`default-features = false`, OCR disabled) returned `Unsupported format: image/...` on the 10 raster image files (`bmp`, `gif`, `jpg`, `png`, `tif`, `webp`).*

### Differential Recall vs. Apache Tika 3.4.0

Measured across the 68-file corpus (53 text-bearing files in Tika, 15 zero-text, OCR disabled):

| Metric | `autopsy` |
|---|---:|
| Mean token recall | **94.30%** |
| Median token recall | **100.00%** |
| Files `≥ 95%` recall | **45 / 53** |
| Files `80–95%` recall | **3 / 53** |
| Files `< 80%` recall | **5 / 53** |
| Metadata diffs (`title` / `author`) | **0** |
| `U+FFFD` replacement characters | **0 files (0 total)** |
| Tika / Autopsy errors | **0 / 0** |

All 8 remaining `< 95%` diffs are synthetic embedded image/attachment filenames emitted as body text by Tika (e.g. `image1.jpeg`, `UNKNOWN-2`, `embed.doc`) that `autopsy` intentionally separates into `doc.images` or extracts inline without filename scaffolding, plus one nested generic ZIP-of-ZIPs inside RTF.

### 821-File External Non-Tika Corpus

Validated across **821 external real-world files** (357 PDFs, 108 XLSX, 70 XLS, 63 PNG, 42 XLSB, 28 ODS, 17 TSV, 15 HTML, 15 JPG, 13 DOCX, 10 JP2, 5 J2K, 1 JB2, and more):

| Metric | `autopsy` (`-O3`) |
|---|---:|
| Files processed | **821 / 821** |
| `OK` | **800** |
| `Encrypted` (locked / password-required) | **15** |
| `Malformed` (genuinely corrupted / evil-xref / OOM fuzz inputs) | **4** |
| `LimitExceeded` (zip bombs) | **2** |
| `UnsupportedFormat` | **0** |
| Crashes / panics | **0** |
| JP2 / J2K / JB2 (`16` files) | **16 / 16 `OK`** |
| Total wall / CPU time | **1,963 ms / 1,899 ms** (`40.29 MB/s`) |
| PDF time (`357` files) | **1,811.6 ms** |

All non-corrupt edge-case spreadsheets (`non_utf8_zip_entry_name.xlsx`, `zip_local_header_mismatch.{ods,xlsx,xlsb}`, `zip_local_header_mismatch_vba.{xlsb,xlsm}`) and tricky PDFs (`simple1.pdf`, `simple3.pdf`, `sample.pdf`, `175.pdf`, `PDF 2.0 UTF-8 string and annotation.pdf`) return `OK` with recovered text/images.

### Methodology & Caveats

- **Corpus & I/O**: 68 real Apache Tika test files (`11,108,383` bytes total, `10.59 MiB`) pre-loaded into memory before timing so disk I/O is excluded from all four engines.
- **Throughput units**: All throughput numbers above use decimal MB/s (`bytes / 1,000,000 / seconds`). In binary MiB/s: `autopsy` (`-O3`) = `200.31 MiB/s`, `omniparse` = `60.06 MiB/s`, Tika 3.4.0 warmed = `5.41 MiB/s`, `xberg` v2.0.0-rc.1 = `3.77 MiB/s`.
- **OCR disabled**: `autopsy` is OCR-free by design; `omniparse` was built with default features (no OCR); Apache Tika 3.4.0 (`tika-app-3.4.0.jar`, OpenJDK 21.0.13) used `AutoDetectParser` + `BodyContentHandler(-1)` + `TesseractOCRConfig.setSkipOcr(true)`; `xberg` v2.0.0-rc.1 was built with `default-features = false` and document features enabled (no OCR/ML backends).
- **Warmup & memory measurement**: `autopsy` (`--iters 10`), `omniparse` (1 warmup + 10 timed passes), Tika (2 warmup passes + 10 timed passes, default JVM flags), and `xberg` (1 warmup + 10 timed passes) all measured Peak RSS via Python `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss`.
- **Errors & scope**: Rust `omniparse` errored on 6/68 files (`baseball.gif`, `testGIF.gif`, `testBMP.bmp`, `big-preamble.html`, `test-with-unpack.json`, `test.json`). Rust `xberg` errored on all 10 raster image files (`Unsupported format: image/...` with OCR disabled). Apache Tika supports 1,000+ formats and richer metadata/format depth across its parser ecosystem; `autopsy` targets core document/office/web/email/data/media/image formats in pure zero-I/O Blood.
- **Reproduce `autopsy` numbers**:
  ```sh
  blood build --opt 3 autopsy_bench.main -o /tmp/autopsy-bench
  /tmp/autopsy-bench --iters 10
  ```

## License

MIT / Apache-2.0
