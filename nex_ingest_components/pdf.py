"""Zero-AGPL PDF extractor supporting pypdfium2 (Apache-2.0/BSD), pypdf (BSD), and pdfplumber (MIT)."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import List

from .models import IngestDocument, IngestPage, MediaKind


def _sha(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def _extract_pdf_pages(raw: bytes) -> List[str]:
    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        doc = pdfium.PdfDocument(raw)
        try:
            pages: List[str] = []
            for page in doc:
                tp = page.get_textpage()
                try:
                    pages.append(tp.get_text_bounded() or "")
                finally:
                    tp.close()
                    page.close()
            return pages
        finally:
            doc.close()
    except ImportError:
        pass

    try:
        from pypdf import PdfReader  # type: ignore[import-not-found]

        reader = PdfReader(io.BytesIO(raw))
        return [(p.extract_text() or "") for p in reader.pages]
    except ImportError:
        pass

    try:
        import pdfplumber  # type: ignore[import-not-found]

        with pdfplumber.open(io.BytesIO(raw)) as doc:
            return [(p.extract_text() or "") for p in doc.pages]
    except ImportError as exc:
        raise RuntimeError(
            "PDF extraction requires optional extra: install 'nex-ingest[fast]' (pypdfium2) or 'nex-ingest[pdf]' (pypdf/pdfplumber)."
        ) from exc


def ingest_pdf_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    raw_pages = _extract_pdf_pages(raw)
    pages: List[IngestPage] = []
    for idx, txt in enumerate(raw_pages, start=1):
        clean = txt.strip()
        pages.append(
            IngestPage(
                doc_id=doc_id,
                page_no=idx,
                section_label=f"Page {idx}",
                sha256=_sha(clean),
                char_count=len(clean),
                needs_ocr=(len(clean) < 12),
                text_body=clean,
            )
        )
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.PDF,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=pages,
        tables=[],
    )
