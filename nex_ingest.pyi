# AUTO-GENERATED MERGED PARENT ORCHESTRATOR STUB (RCTI v3.0) — DO NOT EDIT
from __future__ import annotations
from pathlib import Path
from typing import Any, List, Optional
from .nex_ingest_components import IngestDocument as IngestDocument, IngestManifest as IngestManifest, IngestPage as IngestPage, IngestTable as IngestTable, MediaKind as MediaKind, crawl_dataroom as crawl_dataroom, ingest_csv_file as ingest_csv_file, ingest_docx_file as ingest_docx_file, ingest_html_file as ingest_html_file, ingest_pdf_file as ingest_pdf_file, ingest_pptx_file as ingest_pptx_file, ingest_single_file as ingest_single_file, ingest_text_file as ingest_text_file, ingest_xlsx_file as ingest_xlsx_file, load_manifest_into_airgap as load_manifest_into_airgap, load_manifest_into_ledger as load_manifest_into_ledger, main as main

def ingest_file(path: Path | str, *, root_dir: Optional[Path | str]=...) -> Any:
    ...
def ingest_dataroom(root_dir: Path | str, *, max_workers: int=...) -> Any:
    ...
def bridge_to_dual_plane_ledger(manifest: Any, engine_or_ledger: Any) -> int:
    ...
def bridge_to_airgap_vfs(manifest: Any, vfs: Any, *, prefix: str=...) -> List[str]:
    ...

__all__ = ['IngestDocument', 'IngestManifest', 'IngestPage', 'IngestTable', 'MediaKind', 'bridge_to_airgap_vfs', 'bridge_to_dual_plane_ledger', 'crawl_dataroom', 'ingest_csv_file', 'ingest_dataroom', 'ingest_docx_file', 'ingest_file', 'ingest_html_file', 'ingest_pdf_file', 'ingest_pptx_file', 'ingest_single_file', 'ingest_text_file', 'ingest_xlsx_file', 'load_manifest_into_airgap', 'load_manifest_into_ledger', 'main']
