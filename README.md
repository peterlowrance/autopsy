# Autopsy

**Auto-PSY: Automatic Parse, Structure, Yield**

Autopsy is a pure-Blood, zero-IO, OCR-free document detection and extraction library designed as a modern replacement for Apache Tika. It is modeled after Xberg's clean `ExtractedImage` hand-off contract.

## Features

- **Pure-Blood & Zero-IO**: Strict `caps: []` core core library. Operates entirely in memory on `[u8]` buffers with zero system I/O or side effects.
- **OCR-Free & First-Class Image Hand-off**: Extracts raw embedded images (`ExtractedImage`) with format, dimensions, colorspace, and bounding boxes, ready for external OCR services.
- **Comprehensive Format Support**: Dispatches modular parsers across text formats, Office OpenXML (`docx`, `xlsx`, `pptx`), OpenDocument Format (`odt`, `ods`, `odp`, `epub`), PDF extensions, OLE2/CFB documents (`doc`, `xls`, `ppt`, `msg`), and archives.
- **Robust Limits & Options**: Configurable safety limits (`Limits`) to prevent denial-of-service via zip bombs or oversized files.
- **Clean JSON Serialization**: Emits structured JSON with base64-encoded image payloads (`data_base64`).

## Usage

```blood
import autopsy

let data = [...] // u8 document bytes
let doc = autopsy.extract(data)?
let json_str = autopsy.to_json(doc)
```

## License

MIT / Apache-2.0
