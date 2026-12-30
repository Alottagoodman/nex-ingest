"""Zero-bloat stdlib OOXML DOCX/PPTX extractor and HTML/Markdown/Text normalizer."""
from __future__ import annotations

import hashlib
import html
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import List

from .models import IngestDocument, IngestPage, MediaKind

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"(?is)<(script|style).*?>.*?</\1>")
_WS_RE = re.compile(r"[ \t]+")
_XML_TAG_PREFIX_RE = re.compile(rb"(</?)[A-Za-z_][\w.-]*:")
_XML_ATTR_PREFIX_RE = re.compile(rb"(\s)[A-Za-z_][\w.-]*:([A-Za-z_][\w.-]*=)")


def _sha(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def _parse_ooxml(raw_xml: bytes) -> ET.Element:
    try:
        return ET.fromstring(raw_xml)
    except ET.ParseError:
        stripped = _XML_ATTR_PREFIX_RE.sub(rb"\1\2", _XML_TAG_PREFIX_RE.sub(rb"\1", raw_xml))
        return ET.fromstring(stripped)


def ingest_docx_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    paragraphs: List[str] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        if "word/document.xml" in zf.namelist():
            root = _parse_ooxml(zf.read("word/document.xml"))
            for p in root.iter():
                if p.tag.endswith("}p") or p.tag == "p":
                    txt = "".join(el.text or "" for el in p.iter() if el.tag.endswith("}t") or el.tag == "t").strip()
                    if txt:
                        paragraphs.append(txt)
    body = "\n".join(paragraphs)
    page = IngestPage(
        doc_id=doc_id,
        page_no=1,
        section_label="document",
        sha256=_sha(body),
        char_count=len(body),
        needs_ocr=False,
        text_body=body,
    )
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.DOCX,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=[page],
        tables=[],
    )


def ingest_pptx_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    pages: List[IngestPage] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        slides = sorted(
            [n for n in zf.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")],
            key=lambda s: int(re.search(r"(\d+)\.xml$", s).group(1)) if re.search(r"(\d+)\.xml$", s) else 0,
        )
        for idx, sname in enumerate(slides, start=1):
            root = _parse_ooxml(zf.read(sname))
            lines = [
                (el.text or "").strip()
                for el in root.iter()
                if (el.tag.endswith("}t") or el.tag == "t") and (el.text or "").strip()
            ]
            body = "\n".join(lines)
            pages.append(
                IngestPage(
                    doc_id=doc_id,
                    page_no=idx,
                    section_label=f"Slide {idx}",
                    sha256=_sha(body),
                    char_count=len(body),
                    needs_ocr=False,
                    text_body=body,
                )
            )
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.PPTX,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=pages,
        tables=[],
    )


def ingest_html_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    cleaned = _SCRIPT_STYLE_RE.sub(" ", raw.decode("utf-8", errors="replace"))
    cleaned = html.unescape(_TAG_RE.sub("\n", cleaned))
    lines = [_WS_RE.sub(" ", ln).strip() for ln in cleaned.splitlines() if ln.strip()]
    body = "\n".join(lines)
    page = IngestPage(
        doc_id=doc_id,
        page_no=1,
        section_label="html_body",
        sha256=_sha(body),
        char_count=len(body),
        needs_ocr=False,
        text_body=body,
    )
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.HTML,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=[page],
        tables=[],
    )


def ingest_text_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    body = raw.decode("utf-8", errors="replace")
    page = IngestPage(
        doc_id=doc_id,
        page_no=1,
        section_label=path.name,
        sha256=_sha(body),
        char_count=len(body),
        needs_ocr=False,
        text_body=body,
    )
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.TEXT,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=[page],
        tables=[],
    )
