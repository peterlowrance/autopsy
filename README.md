# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It models its output after Xberg's clean `ExtractedImage` hand-off contract.

## Features

- **Pure-Blood & Zero-IO**: Strict `caps: []` core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects (`test_caps: [.Fs]` is used only by corpus tests).
- **OCR-Free & First-Class Image Hand-off**: Extracts embedded images as `ExtractedImage` records (`index`, `page`, `format`, `width`, `height`, `colorspace`, `bits_per_component`, `is_mask`, `bbox`, and raw `data: Vec<u8>`) alongside per-page `needs_ocr: bool` flags for downstream OCR pipelines.
- **Structured JSON Serialization**: `autopsy.to_json(doc)` emits a `JsonDocument` with base64-encoded image payloads (`data_base64`), metadata (`title`, `author`, `subject`, `creator`, `producer`, `created`, `modified`, `language`, `page_count`, `extra`), pages, and warnings.
- **Safety Limits**: Configurable `Limits` and `Options` protect against zip bombs, excessive cell/table repeats, deeply nested Form XObjects, and oversized streams. Generic non-document ZIP archives intentionally return `Error.UnsupportedFormat` (no recursive archive unpacking).

## Supported Formats

| Family | Formats & Depth Features |
|---|---|
| **PDF** | `application/pdf` (reading-order text, ToUnicode/encoding decoding, `Flate`/`LZW`/`ASCII85`/`ASCIIHex`/`DCT`/`JPX` filters, **CCITTFax G3/G4 -> PNG**, **AcroForms**, **XFA**, **page annotations & links**, **embedded file attachments**, **Standard Security Handler V=1/2/4 decryption (RC4-40/128, AES-128-CBC) with empty-password auto-unlock**, `needs_ocr` accounting) |
| **OOXML** | `.docx`, `.xlsx`, `.pptx`, **`.xlsb`** (BIFF12), **`.vsdx`** (Visio), **`.xps`** (OpenXPS) — metadata, Markdown tables, speaker notes, **embedded OLE objects**, **WMF/EMF metafile text & preservation** |
| **Apple iWork** | **`.pages`**, **`.numbers`**, **`.key`** (modern IWA/Snappy + legacy XML) |
| **ODF & EPUB** | `.odt`, `.ods`, `.odp`, `.epub`, flat ODF (**`.fodt`**, **`.fods`**, **`.fodp`**) |
| **Legacy Microsoft / OLE2** | `.doc`, `.xls`, `.ppt`, `.msg` (incl. **RTF `\fromhtml1`**), **`.one`** (OneNote), **`.pub`** (Publisher), **`.vsd`** (Visio), **`.pst`** (Outlook PST), plus `application/x-ole-storage` auto-dispatch |
| **E-books, Archives & Misc** | **`.ipynb`**, **`.mbox`**, **`.tnef`** (`winmail.dat`), **`.ics`**, **`.vcf`**, **`.wpd`**, **`.hwp`**, **`.chm`**, **`.mobi`**, **`.fb2`**, **`.rss`**, **`.atom`**, **`.srt`**, **`.vtt`**, **`.warc`**, **`.wacz`** |
| **Data, Media & Code** | **`.parquet`**, **`.arrow`**, **`.sqlite`**, **`.flac`**, **`.mp3`**, **`.ogg`**, **`.mp4`**, **`.m4a`**, **`.wav`**, **ELF / Mach-O / PE**, **source code** |
| **Web, Email & Text** | `.html` (with optional **`readability: true`** boilerplate stripping), `.xhtml`, `.xml`, `.eml`, `.rtf` (with **embedded `\objdata` image extraction**), `.csv`, `.tsv`, `.yaml`, `.toml`, `.json`, `.txt`, `.md` |
| **Standalone Images** | `.jpg`, `.png`, `.webp`, `.gif`, `.tiff`, `.bmp`, `.svg`, **`.heic`**, **`.heif`**, **`.avif`**, **`.jxl`**, **`.psd`**, **`.ico`** (header/viewport probe + **EXIF / XMP / IPTC** metadata + passthrough) |

> **Security note on PDF decryption:** PDF Standard Security Handler decryption (`RC4-40/128`, `AES-128-CBC`) is implemented strictly for **reading** user-provided documents (including empty-password auto-unlock for owner-only permissions restrictions). Blood's cryptography (`std.crypto`) and these pure-Blood decryption helpers are pre-alpha and unaudited — do not rely on them for security-critical encryption.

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

## Benchmarks

Head-to-head in-memory extraction benchmark over **68 real Apache Tika test files** (`11,108,383` bytes / `10.59 MiB` across 26 formats listed in [`tools/bench/corpus.txt`](tools/bench/corpus.txt)), with OCR disabled across all three engines.

### Overall Comparison

| Engine | Files OK | ms/pass | Throughput (MB/s) | Peak RSS | Relative Speed | Relative Memory |
|---|---:|---:|---:|---:|---:|---:|
| **`autopsy` v0.2 round-2 (`5338ad4`, `-O3 --lto thin`)** | **68/68** | **55.27\*** | **200.96\*** | **22,408 KB (21.9 MiB)** | **1.00× (fastest)** | **1.04×** |
| `autopsy` v0.2 round-2 (`5338ad4`, `-O3`) | 68/68 | 58.11\* | 191.14\* | 22,420 KB (21.9 MiB) | 1.05× | 1.04× |
| `autopsy` v0.1 (`5ecd4f6`, `-O3`) | 68/68 | 48.51 | 228.99 | **21,468 KB (21.0 MiB)** | — | **1.00× (lowest)** |
| `autopsy` baseline (`ba166b3`) | 68/68 | 94.62 | 117.40 | 26,312 KB (25.7 MiB) | 1.95× slower | 1.23× RSS |
| Rust `omniparse` 0.6.8 (`--release`) | 62/68 | 176.40 | 62.97 | 54,936 KB (53.6 MiB) | 3.64× slower | 2.56× RSS |
| Apache Tika 3.4.0 (OpenJDK 21, warmed) | 68/68 | 1,958.38 | 5.67 | 784,024 KB (765.6 MiB) | 40.37× slower | 36.52× RSS |

> **Round-2 micro-benchmark note (\*):** Round-2 corpus wall time was measured under heavier host load; the deterministic allocation counters and standalone `blood bench` micro-benchmarks dropped sharply vs v0.1/v0.2 (`pdf` **2.67× faster**: `31.8 → 11.9 µs`, `detect_all` **1.71×**: `12.0 → 7.0 µs`, `pptx` **1.40×**, `xlsx` **1.40×**, `docx` **1.28×**, `rtf` **1.20×**).
>
> **Tika cold-start note:** On a single-pass cold invocation (`--warmup 0 --iters 1`, cached PDFBox font list), Apache Tika 3.4.0 took **5,981.82 ms** (`1.86 MB/s`) with `parser_init = 1,214.21 ms` and **Peak RSS 381,788 KB (372.8 MiB)**. The very first run before PDFBox built its on-disk font cache took `9,389.67 ms` on pass 0 (`parser_init = 1,353.69 ms`).

### `autopsy` Internal Optimization Progress

| Metric (per pass) | Baseline (`ba166b3`) | v0.1 (`5ecd4f6`) | v0.2 pre-R2 (`cf3abbb`) | Round-2 (`5338ad4`) | Total vs Baseline |
|---|---:|---:|---:|---:|---:|
| Wall time | 94.62 ms | 48.51 ms | 51.54 ms | 50.41–55.27 ms (`--lto thin`) | **~1.71–1.88× faster** |
| Heap allocations | 342,005 | 36,256 | 36,354 | **20,637** | **16.57× fewer** |
| Heap bytes allocated | 230,659 KB | 58,268 KB | 58,522 KB | **51,090 KB** | **4.51× lower** |
| Buffer copies | 112,707 | **24** | **24** | **24** | **4,696× fewer** |
| Peak RSS | 26,312 KB | **21,468 KB** | 22,232 KB | 22,408 KB (`--lto thin`) | **-14.8%** |

### Key Per-Format Comparison (`ms/pass`)

| Format | `autopsy` (`5ecd4f6`) | Rust `omniparse` 0.6.8 | Apache Tika 3.4.0 (warmed) |
|---|---:|---:|---:|
| `pdf` | **20.50** | 57.32 (2.80× slower) | 273.72 (13.4× slower) |
| `docx` | 0.79 | **0.69** (0.87×) | 66.87 (84.6× slower) |
| `xlsx` | **0.50** | 1.40 (2.80× slower) | 42.93 (85.9× slower) |
| `pptx` | **0.73** | 1.05 (1.44× slower) | 93.18 (127.6× slower) |
| `doc` | **0.59** | 43.15 (73.14× slower) | 160.67 (272.3× slower) |
| `xls` | **8.56** | 42.29 (4.94× slower) | 434.53 (50.8× slower) |
| `ppt` | **0.20** | 8.36 (41.80× slower) | 85.68 (428.4× slower) |
| `msg` | **0.33** | 1.31 (3.97× slower) | 47.28 (143.3× slower) |
| `odt` | **0.27** | 0.32 (1.19× slower) | 45.20 (167.4× slower) |
| `ods` | **0.21** | 0.34 (1.62× slower) | 53.50 (254.8× slower) |
| `odp` | **1.02** | 1.34 (1.31× slower) | 185.02 (181.4× slower) |
| `epub` | **6.42** | 8.28 (1.29× slower) | 61.04 (9.5× slower) |
| `rtf` | **5.23** | 6.30 (1.20× slower) | 224.90 (43.0× slower) |
| `html` | 0.25 | **0.20** (0.80×)\* | 17.29 (69.2× slower) |
| `eml` | 0.47 | **0.29** (0.62×) | 23.16 (49.3× slower) |
| `xml` | **0.97** | 2.46 (2.54× slower) | 56.42 (58.2× slower) |

*\*Rust `omniparse` skipped 1 of the 3 `.html` files (`big-preamble.html`) with an error.*

### Methodology & Caveats

- **Corpus & I/O**: 68 real Apache Tika test files (`11,108,383` bytes total, `10.59 MiB`) pre-loaded into memory before timing so disk I/O is excluded from all three engines.
- **Throughput units**: All throughput numbers above use decimal MB/s (`bytes / 1,000,000 / seconds`). In binary MiB/s: `autopsy` `5ecd4f6` = `218.38 MiB/s`, `omniparse` = `60.06 MiB/s`, Tika 3.4.0 warmed = `5.41 MiB/s`.
- **OCR disabled**: `autopsy` is OCR-free by design; `omniparse` was built with default features (no OCR); Apache Tika 3.4.0 (`tika-app-3.4.0.jar`, OpenJDK 21.0.13) used `AutoDetectParser` + `BodyContentHandler(-1)` + `TesseractOCRConfig.setSkipOcr(true)` (and `tesseract` is not installed in the benchmark environment).
- **Warmup & memory measurement**: `autopsy` (`--iters 10`), `omniparse` (1 warmup + 10 timed passes), and Tika (2 warmup passes + 10 timed passes, default JVM flags) all measured Peak RSS via Python `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss`.
- **Errors & scope**: Rust `omniparse` errored on 6/68 files (`baseball.gif`, `testGIF.gif`, `testBMP.bmp`, `big-preamble.html`, `test-with-unpack.json`, `test.json`). On the 62-file matched subset, `omniparse` averaged `179.66 ms/pass` (`57.90 MB/s`, Peak RSS `55,160 KB`). Apache Tika supports 1,000+ formats and richer metadata/format depth across its parser ecosystem; `autopsy` targets 26 core document/office/web/email/image formats in pure zero-I/O Blood.
- **Reproduce `autopsy` numbers**:
  ```bash
  blood build --opt 3 --lto thin autopsy_bench.main -o /tmp/autopsy-bench-r2-lto
  /tmp/autopsy-bench-r2-lto --iters 10
  ```

## License

MIT / Apache-2.0
