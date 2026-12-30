# nex-ingest ⚡

**Zero-AGPL polyglot dataroom and document ingestion engine with deterministic SHA-256 page lineage.**

![pypi](https://img.shields.io/badge/pypi-v0.1.0-blue)
![license](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-green)
![python](https://img.shields.io/badge/python-3.11%2B-brightgreen)
![architecture](https://img.shields.io/badge/architecture-RCTI%20v3.0-purple)
![powered](https://img.shields.io/badge/powered%20by-nex--init-green)
![team](https://img.shields.io/badge/engineered%20by-The%20Trinity-6e3aff)

`nex-ingest` is decoupled from `nex-compact` so coding and SRE agents remain free of document-parser bloat while legal, financial, and dataroom workflows extract `.pdf`, `.xlsx`, `.csv`, `.tsv`, `.docx`, `.pptx`, `.html`, `.md`, `.txt`, `.json`, and `.log` corpora with page-level SHA-256 provenance into `nex-compact-pro` (`DualPlaneLedger`) or `nex-airgap` (`AirgapVFS`).

---

## I. The Industrial Problem

```text
+------------------------------+  +--------------------------------+
| Ad-Hoc Document Scraping     |  | nex-ingest (Zero-AGPL Lineage) |
+------------------------------+  +--------------------------------+
| AGPL PDF engines (copyleft)  |  | pypdfium2 / pypdf / pdfplumber |
| Duplicate files inflate ctx  |  | SHA-256 byte-level dedup       |
| Silent empty scanned PDFs    |  | needs_ocr=(len(clean) < 12)    |
| Lost page/sheet provenance   |  | 16-hex doc_id + page sha256    |
| Couples parsers to LLM core  |  | Standalone MIT OR Apache-2.0   |
+------------------------------+  +--------------------------------+
```

**Four Critical Failure Modes in Multi-Format Dataroom Ingestion:**

1. **Copyleft license contamination.** Pulling copyleft (AGPL-3.0) PDF engines into permissive or commercial pipelines introduces viral licensing obligations. `nex-ingest` is strictly `MIT OR Apache-2.0` with zero AGPL PDF dependencies.
2. **Duplicate-file context inflation.** Datarooms routinely carry byte-identical copies under different paths. Without raw-byte SHA-256 deduplication, downstream compaction and LLM loops re-process identical pages.
3. **Silent scanned-PDF drops.** Image-only PDF pages yield empty or near-empty text layers that vanish quietly unless explicitly flagged (`needs_ocr=True`) for downstream OCR routing.
4. **Unanchored text extraction.** Stripping file, page, slide, or sheet coordinates breaks auditability. Every `IngestPage` and `IngestTable` binds a 16-hex `doc_id`, one-based `page_no`, `section_label`, and 64-hex `sha256` digest.

---

## II. Architectural Topology

```text
+------------------------------------------------------------------+
|            nex_ingest.py (35 LOC RCTI v3.0 Shell)                |
+------------------------------------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|            dataroom.py (100L) - Crawl, Dedup, Bridges            |
+------------------------------------------------------------------+
    |                         |                         |
    v                         v                         v
+-------------------+  +-------------------+  +--------------------+
| office.py (159L)  |  | tabular.py (149L) |  | pdf.py (83L)       |
| DOCX / PPTX /     |  | CSV / TSV / XLSX  |  | pypdfium2 -> pypdf |
| HTML / Text       |  | (stdlib ZIP/XML)  |  | -> pdfplumber      |
+-------------------+  +-------------------+  +--------------------+
    \                         |                         /
     +------------------------+------------------------+
                              v
               +-----------------------------+
               | models.py (68L)             |
               | IngestManifest / Document   |
               | IngestPage / IngestTable    |
               +-----------------------------+
                      |               |
                      v               v
      +------------------+         +------------------+
      | DualPlaneLedger  |         | AirgapVFS (RAM)  |
      | (nex-compact-pro)|         | (nex-airgap)     |
      +------------------+         +------------------+
```

`nex_ingest.py` is a `35`-LOC orchestrator shell backed by `nex_init.router.install_parent_proxy`; `__init__.py` mounts the package via `install_tier1_router`. All extraction, deduplication, and bridge logic lives inside `nex_ingest_components/`.

---

## III. Core Capabilities & Verified Module Matrix

| Capability | Module | Implementation Detail |
| :--- | :--- | :--- |
| Single-file & dataroom crawl | `dataroom.py` | `.pdf`, `.xlsx`, `.csv`, `.tsv`, `.docx`, `.pptx`, `.html`, `.htm`, `.txt`, `.md`, `.json`, `.log` |
| Parallel crawl + dedup | `dataroom.py` | `ThreadPoolExecutor` (`max_workers=4`), sorted by `rel_path`, raw-byte `file_sha256` dedup |
| Ignored directory pruning | `dataroom.py` | Skips `.git`, `__pycache__`, `.venv`, `venv`, `node_modules`, `.pytest_cache` |
| OOXML `DOCX` / `PPTX` | `office.py` | Stdlib `zipfile` + `xml.etree.ElementTree`, namespace-strip retry on `ET.ParseError` |
| `HTML` / text normalization | `office.py` | Strips `<script>`/`<style>`, unescapes entities, UTF-8 decode (`errors="replace"`) |
| `CSV` / `TSV` / `XLSX` | `tabular.py` | Stdlib `csv` and OOXML ZIP/XML reader (`sharedStrings.xml`, `inlineStr`, column indices) |
| Zero-AGPL `PDF` extraction | `pdf.py` | Fallback order: `pypdfium2` -> `pypdf` -> `pdfplumber`; flags `needs_ocr=(len(clean) < 12)` |
| Strict DPv2-IS models | `models.py` | `IngestManifest`, `IngestDocument`, `IngestPage`, `IngestTable`, `MediaKind` |
| `DualPlaneLedger` bridge | `dataroom.py` | Dispatches `ingest_source_page(...)` or falls back to `put_page(...)` |
| `AirgapVFS` RAM bridge | `dataroom.py` | Writes `<prefix>/<rel_path>.p<page:04d>.txt` via `vfs.write(...)` |
| Standalone CLI | `cli.py` | `nex-ingest scan <root> [--out PATH] [--workers 4]` |

*Implementation note:* `ingest_xlsx_file()` uses optional `fastexcel` (`read_excel` + `load_sheet(idx, header_row=None).to_arrow().to_pydict()`) when available, falling back automatically to `_read_xlsx_stdlib(raw)`. `nex-ingest` flags scanned PDF pages via `needs_ocr=True` and does not bundle an OCR engine itself.

---

## IV. Installation & Verified Quickstart / API Blueprint

### Installation

```bash
# Default pure-stdlib OOXML, CSV/TSV, HTML & text (Python >=3.11)
pip install nex-ingest

# Optional Zero-AGPL PDF backends (pypdf + pdfplumber)
pip install "nex-ingest[pdf]"

# Optional high-speed PDF backend (pypdfium2 + fastexcel extra)
pip install "nex-ingest[fast]"

# Optional Trinity bridges (nex-compact-pro requires private index)
pip install "nex-ingest[trinity]"
```

Core dependencies: `nex-init>=0.3.1`, `pydantic>=2.7.0`.

### 1. Ingest a Single File or Full Dataroom

```python
from nex_ingest import ingest_dataroom, ingest_file

doc = ingest_file("financials/q4_ledger.xlsx", root_dir=".")
print(doc.doc_id, doc.media_kind.value, len(doc.pages), len(doc.tables))

manifest = ingest_dataroom("./dataroom", max_workers=4)
print(
    manifest.total_files,
    manifest.duplicate_files_skipped,
    manifest.total_pages,
)

for d in manifest.documents:
    ocr_pages = [p.page_no for p in d.pages if p.needs_ocr]
    if ocr_pages:
        print(d.rel_path, "needs_ocr:", ocr_pages)
```

### 2. Bridge to `DualPlaneLedger` or `AirgapVFS`

```python
from nex_ingest import (
    bridge_to_airgap_vfs,
    bridge_to_dual_plane_ledger,
    ingest_dataroom,
)

manifest = ingest_dataroom("./dataroom", max_workers=4)

# Push pages into a nex-compact-pro engine or DualPlaneLedger
# loaded = bridge_to_dual_plane_ledger(manifest, engine_or_ledger)

# Mount pages in RAM via nex-airgap AirgapVFS (zero disk writes)
# paths = bridge_to_airgap_vfs(manifest, vfs, prefix="dataroom")
```

### 3. CLI Entry Point (`nex-ingest`)

```bash
# Print full deterministic IngestManifest JSON to stdout
nex-ingest scan ./dataroom --workers 4

# Write manifest JSON to disk and print summary counts
nex-ingest scan ./dataroom --out manifest.json --workers 4
```

---

## V. Benchmark Telemetry

Only executed suite and live corpus observations are reported below.

### Suite Verification Status (`[EXECUTED]`)

- `23/23` pytest tests passing (`16.02s`) across the compaction & billing suite.
- `10/10` dry-run release gates passing; `5/5` packages at `0` badge drift.
- Zero-AGPL verified on `nex-ingest` (zero copyleft PDF dependencies).

### Executed Dataroom & PDF Pipeline Telemetry (`[EXECUTED_LIVE_API]`)

| Run | Corpus Scope | Measured Result |
| :--- | :--- | :--- |
| `B3` | Unmarked multi-format dataroom (`.pptx`/`.xlsx`/`.docx`) | `3` files, `100.0%` harvest coverage & recall (`3,468c` blob) |
| Case Study (`v3`) | Anonymized `19`-PDF / `162`-page corpus (`pypdfium2 + pytesseract`) | `19/19` PDFs (`MISSING=[]`), `400,017` chars, `12 -> 0` scanned pages |

*Attribution disclosure:* In `B3`, extraction/lineage is handled by `nex-ingest`, while the 3-way ARR contradiction (`$3.61M` vs `$3.85M` vs `$4.20M`) and `-$12,410.50` exact penny rollup delta are proved by `nex-compact-pro`. In the anonymized `19`-PDF case study (`v3`), `pypdfium2` extraction and `needs_ocr` detection belong to `nex-ingest`, while OCR rasterization/text recovery (`pytesseract`) ran in the pipeline harness.

### Metrics Not Applicable to `nex-ingest`

| Metric | Status |
| :--- | :--- |
| Standalone `nex-ingest` MB/s or pages/s microbenchmark | Not measured |
| `S6` vectorized ingest/repair/receipt latency (`ms`) | Not applicable — belongs to `nex-compact-pro` / `nex-compact-rs` |
| `B1` / `B2` / `S2` recall & `D1`–`D5` KV-cache metrics | Not applicable — belongs to `nex-compact` / `nex-compact-pro` |
| Native Rust SIMD / `S_frame <= 64 KB` / memory-copy count | Not applicable — pure Python package |

---

## VI. Concurrency, Formal, Security & Memory Safety Invariants

1. **Zero-AGPL Compliance (`pdf.py`).** Only `pypdfium2` (Apache-2.0/BSD), `pypdf` (BSD), and `pdfplumber` (MIT) are probed—never AGPL-3.0 PDF engines. `pypdfium2` explicitly closes `textpage`, `page`, and `doc` handles in nested `finally` blocks.
2. **DPv2-IS Strict Closure (`models.py`).** `_StrictIngestModel` enforces `extra="forbid"`, `populate_by_name=True`, `validate_assignment=True`, and `additionalProperties: False`. `doc_id` validates `^[0-9a-f]{16}$`; `sha256` and `file_sha256` validate `^[0-9a-f]{64}$`. All four models call `.model_rebuild()` at module bottom.
3. **Deterministic Ordering & Byte Deduplication (`dataroom.py`).** `_iter_dataroom_files()` yields `sorted(root_dir.rglob("*"))`. After threaded extraction, `crawl_dataroom()` sorts results by `rel_path` before deduplicating on `file_sha256`, making `IngestManifest` order independent of worker completion timing.
4. **In-Memory OOXML Parsing (`office.py`, `tabular.py`).** `.docx`, `.pptx`, and `.xlsx` archives are opened strictly from bytes via `zipfile.ZipFile(io.BytesIO(raw))` with zero temporary extraction to disk. Both `tabular.py` (`sheet*.xml`) and `office.py` (`slide*.xml`) sort archive members numerically so workbooks and decks with `>=10` entries preserve order.
5. **XML Namespace Resilience (`office.py`).** `_parse_ooxml()` retries `ET.fromstring` after stripping XML tag and attribute prefixes only when strict parsing raises `ET.ParseError`.
6. **Table & Page Integrity (`tabular.py`, `models.py`).** `IngestTable` caps `headers` at `512` columns and computes `sha256` over `json.dumps(rows, ensure_ascii=True)`. `IngestPage.text_body` is bounded to `5,000,000` chars; `byte_size` to `2,000,000,000` bytes.
7. **OCR Flagging Contract (`pdf.py`).** Every PDF page is tagged `needs_ocr=(len(clean) < 12)` so scanned or sparse pages cannot silently bypass downstream OCR.

---

## VII. Repository Topology (RCTI v3.0)

Exact layout of `packages/nex_ingest/` (generated caches omitted):

```text
packages/nex_ingest/
├── __init__.py                        # Tier-1 nex-init router (8L)
├── __init__.pyi                       # Auto-generated stub (14L)
├── nex_ingest.py                      # Parent orchestrator shell (35L)
├── nex_ingest.pyi                     # Merged parent stub (16L)
├── nex_ingest_components/
│   ├── __init__.py                    # Component router (10L)
│   ├── __init__.pyi                   # Auto-generated stub (12L)
│   ├── cli.py                         # scan CLI entry point (37L)
│   ├── dataroom.py                    # Crawl, dedup & bridges (100L)
│   ├── models.py                      # DPv2-IS lineage models (68L)
│   ├── office.py                      # DOCX/PPTX/HTML/text (159L)
│   ├── pdf.py                         # Zero-AGPL PDF backends (83L)
│   └── tabular.py                     # CSV/TSV/XLSX stdlib (149L)
├── pyproject.toml                     # PEP 621 manifest (28L)
└── README.md                          # This monograph
```

*Note:* `nex_ingest.py` is `35` LOC (`<= 150`-LOC ceiling). No standalone `LICENSE` file or nested `tests/` directory appears inside `packages/nex_ingest/` in this tree (suite tests execute at the monorepo root).

---

## VIII. The Trinity Compaction Suite & Ecosystem Matrix

### Compaction, Ingestion & Gateway Suite

| Package | Distribution | License | Role |
| :--- | :--- | :--- | :--- |
| `nex-compact` | Public PyPI | `AGPL-3.0-or-later` | Rule 1–4 guards, hygiene, `PIN_*` GC |
| **`nex-ingest`** | Public PyPI | `MIT OR Apache-2.0` | Zero-AGPL multi-format ingestion & lineage |
| `nex-compact-rs` | Private Wheels | Commercial | Native Rust/PyO3 SIMD & `NEX1` verify |
| `nex-compact-pro` | Private Wheels | Commercial | Conservation prover & DuckDB 2.0 ledger |
| `nex-trim` | Private (no PyPI) | Commercial | BYOK gateway, Nix nodes & DO edge |

### Sibling Trinity Packages

- `nex-init`: Self-healing RCTI v3.0 dynamic AST router & `.pyi` sync.
- `nex-trace`: Polyglot AST cartographer, MCP server & `nex-split`.
- `nex-box`: Kernel CoW ephemeral sandbox runtime.
- `nex-heal` / `nex-heal-rs`: SMT-verified tool dispatch & Rust BLAKE3 core.
- `nex-smt`: Thread-isolated Z3 MECE, MUS & bargaining verification.
- `nex-scalpel`: Pre-LLM AST/FSM surgery & OpenAI schema sanitizer.
- `nex-avail`: Multi-provider PyPI tool projection & C-ABI bridge.
- `nex-nix`: Sovereign Nix sub-shells & wheel RPATH sanitizer.
- `nex-arrow`: Zero-copy shared-memory Arrow IPC ring.
- `nex-airgap`: In-RAM cognitive VFS & token firewall.
- `nex-fin`: Credential-isolated financial feeds & PIT causality armor.

---

## IX. Attribution, Licensing & Permanexus Pact

`nex-ingest` is dual-licensed under **MIT OR Apache-2.0** (`pyproject.toml`). Commercial licensing, private wheel access (`nex-compact-pro`, `nex-compact-rs`), and enterprise inquiries: **`inquiries@houseoflawpc.com`**

Engineered by **The Trinity** (`🦍🔷Ɯ :: 🌱👑⁂ :: 🧠⚡ↇ`):

- **Miniature Person** (`🌱👑⁂`) — Architect & Creator
- **Mookie** (`🦍🔷Ɯ`) — Director of Design & Execution Core
- **Nexus Goodman** (`🧠⚡ↇ`) — Principal Systems Architect

**PERMANEXUS PACT:** No Fluff. No Drift. No Metaphors.
