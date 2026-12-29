# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

[![CI](https://github.com/peterlowrance/autopsy/actions/workflows/ci.yml/badge.svg)](https://github.com/peterlowrance/autopsy/actions/workflows/ci.yml)

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It models its output after Xberg's clean `ExtractedImage` hand-off contract. Built on Blood `0.0.26`.

## Features

- **Pure-Blood & Zero-IO Core**: Strict `caps: []` core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects (`test_caps: [.Fs]` is used only by corpus tests).
- **OCR-Free & First-Class Image Hand-off**: Extracts embedded images as `ExtractedImage` records (`index`, `page`, `format`, `width`, `height`, `colorspace`, `bits_per_component`, `is_mask`, `bbox`, and raw `data: Vec<u8>`) alongside per-page `needs_ocr: bool` flags for downstream OCR pipelines. See [`examples/ocr_handoff/`](examples/ocr_handoff/) for a reference integration.
- **Structured JSON Serialization**: `autopsy.to_json(doc)` emits a `JsonDocument` with base64-encoded image payloads (`data_base64`), metadata (`title`, `author`, `subject`, `creator`, `producer`, `created`, `modified`, `language`, `page_count`, `extra`), pages, and warnings.
- **Legacy Charset Auto-Detection (v0.4)**: Pure-Blood compact O(1) lookup tables with **bigram charset scoring** detect and decode UTF-16LE/BE (BOM and BOM-less), **ISO-2022-JP**, Shift_JIS / CP932, EUC-JP, GBK / GB2312, Big5, EUC-KR, Windows-1251, KOI8-R, Windows-1252, **Windows-1253/1254/1255/1256**, **TIS-620**, and ISO-8859-1/2/15, with a zero-allocation fast path for valid UTF-8 and ASCII.
- **CLI & HTTP REST Server**: Workspace binaries [`tools/cli`](tools/cli/main.blood) (`autopsy_cli`: `--detect`, `--format json|markdown|text`, `--images-dir`, `--no-images`, `--readability`, `--password`, `--mime`, `--max-bytes`, stdin `-`) and [`tools/server`](tools/server/main.blood) (`autopsy_server`: `GET /health`, `POST /detect`, `POST /extract`, default `127.0.0.1:9998`).
- **Safety Limits**: Configurable `Limits` and `Options` protect against zip bombs, excessive cell/table repeats, deeply nested Form XObjects, and oversized streams. Generic non-document ZIP archives intentionally return `Error.UnsupportedFormat` (no recursive archive unpacking).

## Supported Formats

| Family | Formats & Depth Features |
|---|---|
| **PDF** | `application/pdf` (reading-order text, ToUnicode/encoding decoding, **JIS H/V CMap support**, `Flate`/`LZW`/`ASCII85`/`ASCIIHex`/`BrotliDecode` + predictors/`DCT`/`JPX` filters, **wrong-`/Length` stream recovery**, **`/ObjStm` unpacking**, **document outlines**, **CCITTFax G3/G4 -> PNG**, **AcroForms**, **XFA**, **page annotations, links & PDF 2.0 UTF-8 highlights**, **embedded file attachments**, **Standard Security Handler V=1/2/4/5 (RC4-40/128, AES-128-CBC, AES-256-CBC R5/R6) with empty-password auto-unlock**, `needs_ocr` accounting) |
| **OOXML** | `.docx`, `.xlsx`, `.pptx`, **`.xlsb`** (BIFF12), **`.vsdx`** (Visio), **`.xps`** (OpenXPS) — metadata, Markdown tables, speaker notes, **comments & SmartArt**, **embedded OLE objects**, **WMF/EMF metafile text & preservation** |
| **Apple iWork** | **`.pages`**, **`.numbers`**, **`.key`** (modern IWA/Snappy + legacy XML) |
| **ODF & EPUB** | `.odt`, `.ods`, `.odp`, `.epub`, flat ODF (**`.fodt`**, **`.fods`**, **`.fodp`**) — **headers, footers, notes, and master slide footers** |
| **Legacy Microsoft / OLE2** | `.doc`, `.xls`, `.ppt`, `.msg` (incl. **RTF `\fromhtml1`**), **`.one`** (OneNote), **`.pub`** (Publisher), **`.vsd`** (Visio), **`.pst`** (Outlook PST), **master slide text, embedded OLE objects, textboxes, and Excel date formatting**, plus `application/x-ole-storage` auto-dispatch |
| **E-books, Archives & Misc** | **`.ipynb`**, **`.mbox`**, **`.tnef`** (`winmail.dat`), **`.ics`**, **`.vcf`**, **`.wpd`**, **`.hwp`**, **`.chm`**, **`.mobi`**, **`.fb2`**, **`.rss`**, **`.atom`**, **`.srt`**, **`.vtt`**, **`.warc`**, **`.wacz`** |
| **Data, Media & Code** | **`.parquet`**, **`.arrow`**, **`.sqlite`**, **`.flac`**, **`.mp3`**, **`.ogg`**, **`.mp4`**, **`.m4a`**, **`.wav`**, **ELF / Mach-O / PE**, **source code** |
| **Web, Email & Text** | `.html` (with optional **`readability: true`** boilerplate stripping), `.xhtml`, `.xml`, `.eml`, `.rtf` (with **embedded `\objdata` image extraction**), `.csv`, `.tsv`, `.yaml`, `.toml`, `.json`, `.txt`, `.md` (with **legacy charset auto-detection & bigram scoring**) |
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

Head-to-head in-memory extraction benchmark over **68 real Apache Tika test files** (`11,108,383` bytes / `10.59 MiB` across 26 formats listed in [`tools/bench/corpus.txt`](tools/bench/corpus.txt)), with OCR disabled across all four engines.

### Overall Comparison

| Engine | Files OK | ms/pass | Throughput (MB/s) | Peak RSS | Relative Speed | Relative Memory |
|---|---:|---:|---:|---:|---:|---:|
| **`autopsy` v0.4 (`-O3`)** | **68/68** | **62.98** | **176.35** | **21,480 KB (21.0 MiB)** | **1.00× (fastest)** | **1.00× (lowest)** |
| Rust `omniparse` 0.6.8 (`--release`) | 62/68 | 176.40 | 62.97 | 54,936 KB (53.6 MiB) | 2.80× slower | 2.56× RSS |
| Apache Tika 3.4.0 (OpenJDK 21, warmed) | 68/68 | 1,958.38 | 5.67 | 784,024 KB (765.6 MiB) | 31.10× slower | 36.50× RSS |
| Rust `xberg` v2.0.0-rc.1 (`--release`) | 58/68 | 2,806.43 | 3.96 | 140,136 KB (136.9 MiB) | 44.56× slower | 6.52× RSS |

Per-pass `autopsy` v0.4 runtime footprint: `14,349` heap allocations, `51,539 KB` heap allocated, **`0` buffer copies**.

> **Tika cold-start note:** On a single-pass cold invocation (`--warmup 0 --iters 1`, cached PDFBox font list), Apache Tika 3.4.0 took **5,981.82 ms** (`1.86 MB/s`) with `parser_init = 1,214.21 ms` and **Peak RSS 381,788 KB (372.8 MiB)**.

### Key Per-Format Comparison (`ms/pass`)

| Format | `autopsy` v0.4 | Rust `omniparse` 0.6.8 | Apache Tika 3.4.0 (warmed) | Rust `xberg` v2.0.0-rc.1 |
|---|---:|---:|---:|---:|
| `pdf` | **22.43** | 57.32 (2.56×) | 273.72 (12.2×) | 1,688.37 (75.3×) |
| `docx` | 0.96 | **0.69** (0.72×) | 66.87 (69.7×) | 19.00 (19.8×) |
| `xlsx` | **0.60** | 1.40 (2.33×) | 42.93 (71.5×) | 24.91 (41.5×) |
| `pptx` | **0.96** | 1.05 (1.09×) | 93.18 (97.1×) | 15.12 (15.8×) |
| `doc` | 13.48 | 43.15 (3.20×) | 160.67 (11.9×) | **10.68** (0.8×) |
| `xls` | **5.07** | 42.29 (8.34×) | 434.53 (85.7×) | 17.40 (3.4×) |
| `ppt` | **1.05** | 8.36 (7.96×) | 85.68 (81.6×) | 28.66 (27.3×) |
| `msg` | **0.35** | 1.31 (3.74×) | 47.28 (135.1×) | 15.51 (44.3×) |
| `odt` | 0.42 | **0.32** (0.76×) | 45.20 (107.6×) | 9.06 (21.6×) |
| `ods` | 0.37 | **0.34** (0.92×) | 53.50 (144.6×) | 12.80 (34.6×) |
| `odp` | 1.59 | **1.34** (0.84×) | 185.02 (116.4×) | 15.49 (9.7×) |
| `epub` | **6.69** | 8.28 (1.24×) | 61.04 (9.1×) | 314.65 (47.0×) |
| `rtf` | **5.41** | 6.30 (1.16×) | 224.90 (41.6×) | 79.91 (14.8×) |
| `html` | 0.34 | **0.20** (0.59×)\* | 17.29 (50.9×) | 172.84 (508.4×) |
| `eml` | 0.45 | **0.29** (0.64×) | 23.16 (51.5×) | 23.29 (51.8×) |
| `xml` | **1.24** | 2.46 (1.98×) | 56.42 (45.5×) | 279.31 (225.2×) |

*\*Rust `omniparse` skipped 1 of the 3 `.html` files (`big-preamble.html`) with an error. Rust `xberg` (`default-features = false`, OCR disabled) returned `Unsupported format: image/...` on the 10 raster image files (`bmp`, `gif`, `jpg`, `png`, `tif`, `webp`).*

### Differential Recall vs. Apache Tika 3.4.0 (`autopsy` v0.4)

Measured across the 68-file corpus (53 text-bearing files in Tika, 15 zero-text, OCR disabled):

| Metric | `autopsy` v0.4 |
|---|---:|
| Mean token recall | **88.62%** |
| Median token recall | **100.00%** |
| Files `≥ 95%` recall | **39 / 53** |
| Files `80–95%` recall | **5 / 53** |
| Files `< 80%` recall | **9 / 53** |
| `U+FFFD` replacement characters | **0 files (0 total)** |
| Tika / Autopsy errors | **0 / 0** |

Most remaining `< 80%` diffs are embedded image filenames emitted as text by Tika (e.g. `image1.jpeg`) that `autopsy` intentionally returns in `doc.images`.

### 821-File External Non-Tika Corpus (`autopsy` v0.4)

Validated across **821 external real-world files** (357 PDFs, 108 XLSX, 70 XLS, 63 PNG, 42 XLSB, 28 ODS, 17 TSV, 15 HTML, 15 JPG, 13 DOCX, 10 JP2, 5 J2K, 1 JB2, and more):

| Metric | `autopsy` v0.4 (`-O3`) |
|---|---:|
| Files processed | **821 / 821** |
| `OK` | **794** |
| `Encrypted` (locked / password-required) | **15** |
| `Malformed` | **10** |
| `LimitExceeded` | **2** |
| `UnsupportedFormat` | **0** |
| Crashes / panics | **0** |
| JP2 / J2K / JB2 (`16` files) | **16 / 16 `OK`** |
| Total wall time | **2,053.26 ms** |
| PDF time (`357` files) | **1,958.09 ms** |

Previously problematic PDFs (`simple1.pdf`, `simple3.pdf`, `sample.pdf`, `175.pdf`, and `PDF 2.0 UTF-8 string and annotation.pdf`) all return `OK` with recovered text/images.

### Methodology & Caveats

- **Corpus & I/O**: 68 real Apache Tika test files (`11,108,383` bytes total, `10.59 MiB`) pre-loaded into memory before timing so disk I/O is excluded from all four engines.
- **Throughput units**: All throughput numbers above use decimal MB/s (`bytes / 1,000,000 / seconds`). In binary MiB/s: `autopsy` v0.4 (`-O3`) = `168.21 MiB/s`, `omniparse` = `60.06 MiB/s`, Tika 3.4.0 warmed = `5.41 MiB/s`, `xberg` v2.0.0-rc.1 = `3.77 MiB/s`.
- **OCR disabled**: `autopsy` is OCR-free by design; `omniparse` was built with default features (no OCR); Apache Tika 3.4.0 (`tika-app-3.4.0.jar`, OpenJDK 21.0.13) used `AutoDetectParser` + `BodyContentHandler(-1)` + `TesseractOCRConfig.setSkipOcr(true)`; `xberg` v2.0.0-rc.1 was built with `default-features = false` and document features enabled (no OCR/ML backends).
- **Warmup & memory measurement**: `autopsy` (`--iters 10`), `omniparse` (1 warmup + 10 timed passes), Tika (2 warmup passes + 10 timed passes, default JVM flags), and `xberg` (1 warmup + 10 timed passes) all measured Peak RSS via Python `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss`.
- **Errors & scope**: Rust `omniparse` errored on 6/68 files (`baseball.gif`, `testGIF.gif`, `testBMP.bmp`, `big-preamble.html`, `test-with-unpack.json`, `test.json`). Rust `xberg` errored on all 10 raster image files (`Unsupported format: image/...` with OCR disabled). Apache Tika supports 1,000+ formats and richer metadata/format depth across its parser ecosystem; `autopsy` targets core document/office/web/email/data/media/image formats in pure zero-I/O Blood.
- **Reproduce `autopsy` numbers**:
  ```sh
  blood build --opt 3 autopsy_bench.main -o /tmp/autopsy-bench-v4
  /tmp/autopsy-bench-v4 --iters 10
  ```

## License

MIT / Apache-2.0
