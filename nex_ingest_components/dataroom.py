"""Parallel dataroom crawler, SHA-256 deduplicator, and bridges to nex-compact-pro & nex-airgap."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, List, Set

from .models import IngestDocument, IngestManifest
from .office import ingest_docx_file, ingest_html_file, ingest_pptx_file, ingest_text_file
from .pdf import ingest_pdf_file
from .tabular import ingest_csv_file, ingest_xlsx_file

_SUPPORTED_EXTS: Set[str] = {
    ".pdf", ".xlsx", ".csv", ".tsv", ".docx", ".pptx", ".html", ".htm", ".txt", ".md", ".json", ".log",
}
_SKIP_DIRS: Set[str] = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}


def ingest_single_file(path: Path, *, root_dir: Path) -> IngestDocument:
    rel = str(path.resolve().relative_to(root_dir.resolve()))
    ext = path.suffix.lower()
    if ext == ".pdf":
        return ingest_pdf_file(path, rel)
    if ext == ".xlsx":
        return ingest_xlsx_file(path, rel)
    if ext in (".csv", ".tsv"):
        return ingest_csv_file(path, rel)
    if ext == ".docx":
        return ingest_docx_file(path, rel)
    if ext == ".pptx":
        return ingest_pptx_file(path, rel)
    if ext in (".html", ".htm"):
        return ingest_html_file(path, rel)
    return ingest_text_file(path, rel)


def _iter_dataroom_files(root_dir: Path) -> List[Path]:
    found: List[Path] = []
    for p in sorted(root_dir.rglob("*")):
        if any(part in _SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in _SUPPORTED_EXTS:
            found.append(p)
    return found


def crawl_dataroom(root_dir: Path, *, max_workers: int = 4) -> IngestManifest:
    files = _iter_dataroom_files(root_dir)
    if max_workers <= 1 or len(files) <= 2:
        raw_docs = [ingest_single_file(p, root_dir=root_dir) for p in files]
    else:
        with ThreadPoolExecutor(max_workers=min(max_workers, len(files))) as pool:
            raw_docs = list(pool.map(lambda f: ingest_single_file(f, root_dir=root_dir), files))

    seen_hashes: Set[str] = set()
    unique_docs: List[IngestDocument] = []
    dups = 0
    for doc in sorted(raw_docs, key=lambda d: d.rel_path):
        if doc.file_sha256 in seen_hashes:
            dups += 1
            continue
        seen_hashes.add(doc.file_sha256)
        unique_docs.append(doc)

    total_pages = sum(len(d.pages) for d in unique_docs)
    return IngestManifest(
        root_path=str(root_dir),
        total_files=len(unique_docs),
        duplicate_files_skipped=dups,
        total_pages=total_pages,
        documents=unique_docs,
    )


def load_manifest_into_ledger(manifest: IngestManifest, engine_or_ledger: Any) -> int:
    """Push extracted pages with exact SHA-256 lineage into ProCompactionEngine or DualPlaneLedger."""
    count = 0
    for doc in manifest.documents:
        for pg in doc.pages:
            if hasattr(engine_or_ledger, "ingest_source_page"):
                engine_or_ledger.ingest_source_page(
                    doc_id=doc.doc_id, page_no=pg.page_no, rel_path=doc.rel_path, text_body=pg.text_body
                )
            else:
                engine_or_ledger.put_page(
                    doc_id=doc.doc_id, page_no=pg.page_no, rel_path=doc.rel_path, text_body=pg.text_body
                )
            count += 1
    return count


def load_manifest_into_airgap(manifest: IngestManifest, vfs: Any, *, prefix: str = "dataroom") -> List[str]:
    """Mount extracted pages into a nex-airgap AirgapVFS instance in RAM (zero disk pollution)."""
    written: List[str] = []
    for doc in manifest.documents:
        for pg in doc.pages:
            vpath = f"{prefix.strip('/')}/{doc.rel_path}.p{pg.page_no:04d}.txt"
            vfs.write(vpath, pg.text_body)
            written.append(vpath)
    return written
