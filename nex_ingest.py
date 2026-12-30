"""nex-ingest: Pure RCTI v3.0 orchestrator shell (<=150 LOC)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

import nex_ingest_components as _comp
from nex_init.router import install_parent_proxy

__version__ = "0.1.0"


def ingest_file(path: Path | str, *, root_dir: Optional[Path | str] = None) -> Any:
    """Ingest a single document (XLSX, CSV, DOCX, PPTX, PDF, HTML, MD, TXT) with SHA-256 page lineage."""
    p = Path(path).resolve()
    root = Path(root_dir).resolve() if root_dir is not None else p.parent
    return _comp.ingest_single_file(p, root_dir=root)


def ingest_dataroom(root_dir: Path | str, *, max_workers: int = 4) -> Any:
    """Crawl, deduplicate, and ingest an entire dataroom directory into a deterministic IngestManifest."""
    return _comp.crawl_dataroom(Path(root_dir).resolve(), max_workers=max_workers)


def bridge_to_dual_plane_ledger(manifest: Any, engine_or_ledger: Any) -> int:
    """Load all extracted pages from an IngestManifest directly into a nex-compact-pro engine or DualPlaneLedger."""
    return _comp.load_manifest_into_ledger(manifest, engine_or_ledger)


def bridge_to_airgap_vfs(manifest: Any, vfs: Any, *, prefix: str = "dataroom") -> List[str]:
    """Mount all extracted pages directly into a nex-airgap AirgapVFS in RAM."""
    return _comp.load_manifest_into_airgap(manifest, vfs, prefix=prefix)


__getattr__, __dir__, __all__ = install_parent_proxy(globals(), __file__, __name__)
