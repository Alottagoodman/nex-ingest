"""Zero-bloat stdlib CSV/TSV & OOXML XLSX extractor with optional fastexcel acceleration."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import List, Tuple

from .models import IngestDocument, IngestPage, IngestTable, MediaKind

_CELL_COL_RE = re.compile(r"^([A-Z]+)")


def _sha(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def _col_index(cell_ref: str) -> int:
    m = _CELL_COL_RE.match(cell_ref.upper())
    if not m:
        return 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _rows_to_page_and_table(
    *, doc_id: str, page_no: int, sheet_name: str, rows: List[List[str]]
) -> Tuple[IngestPage, IngestTable]:
    headers = rows[0] if rows else []
    body_lines = [" | ".join(str(c) for c in r) for r in rows]
    text_body = f"### SHEET: {sheet_name}\n" + "\n".join(body_lines)
    page = IngestPage(
        doc_id=doc_id,
        page_no=page_no,
        section_label=sheet_name,
        sha256=_sha(text_body),
        char_count=len(text_body),
        needs_ocr=False,
        text_body=text_body,
    )
    table = IngestTable(
        doc_id=doc_id,
        sheet_name=sheet_name,
        headers=[str(h) for h in headers[:512]],
        row_count=max(0, len(rows) - 1) if headers else 0,
        sha256=_sha(json.dumps(rows, ensure_ascii=True)),
    )
    return page, table


def ingest_csv_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    delim = "\t" if path.suffix.lower() == ".tsv" else ","
    text = raw.decode("utf-8", errors="replace")
    rows = [list(r) for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    page, table = _rows_to_page_and_table(doc_id=doc_id, page_no=1, sheet_name=path.stem, rows=rows)
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.CSV,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=[page],
        tables=[table],
    )


def _read_xlsx_stdlib(raw: bytes) -> List[Tuple[str, List[List[str]]]]:
    sheets: List[Tuple[str, List[List[str]]]] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        shared: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    parts = [el.text or "" for el in si.iter() if el.tag.endswith("}t") or el.tag == "t"]
                    shared.append("".join(parts))

        sheet_names: List[str] = []
        if "xl/workbook.xml" in zf.namelist():
            wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
            for sh in wb_root.iter():
                if sh.tag.endswith("}sheet") or sh.tag == "sheet":
                    sheet_names.append(sh.attrib.get("name", f"Sheet{len(sheet_names) + 1}"))

        sheet_xmls = sorted(
            [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")],
            key=lambda s: int(m.group(1)) if (m := re.search(r"(\d+)\.xml$", s)) else 0,
        )
        for idx, sxml in enumerate(sheet_xmls):
            sname = sheet_names[idx] if idx < len(sheet_names) else f"Sheet{idx + 1}"
            sroot = ET.fromstring(zf.read(sxml))
            rows: List[List[str]] = []
            for row_el in sroot.iter():
                if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                    continue
                vals: dict[int, str] = {}
                for cell in row_el:
                    if not (cell.tag.endswith("}c") or cell.tag == "c"):
                        continue
                    cidx = _col_index(cell.attrib.get("r", "A1"))
                    ctype = cell.attrib.get("t", "")
                    val_str = ""
                    if ctype == "inlineStr":
                        val_str = "".join(el.text or "" for el in cell.iter() if el.tag.endswith("}t") or el.tag == "t")
                    else:
                        v_el = next((el for el in cell if el.tag.endswith("}v") or el.tag == "v"), None)
                        raw_v = (v_el.text or "") if v_el is not None else ""
                        if ctype == "s" and raw_v.isdigit() and int(raw_v) < len(shared):
                            val_str = shared[int(raw_v)]
                        else:
                            val_str = raw_v
                    vals[cidx] = val_str
                if vals:
                    width = max(vals.keys()) + 1
                    rows.append([vals.get(c, "") for c in range(width)])
            sheets.append((sname, rows))
    return sheets


def _read_xlsx_fastexcel(raw: bytes) -> List[Tuple[str, List[List[str]]]] | None:
    try:
        import fastexcel  # type: ignore[import-not-found]
        reader = fastexcel.read_excel(raw)
        out: List[Tuple[str, List[List[str]]]] = []
        for idx, sname in enumerate(reader.sheet_names):
            sheet = reader.load_sheet(idx, header_row=None)
            cols_dict = sheet.to_arrow().to_pydict()
            if not cols_dict:
                out.append((sname, []))
                continue
            col_lists = list(cols_dict.values())
            nrows = len(col_lists[0]) if col_lists else 0
            rows = [
                ["" if col[r] is None else str(col[r]) for col in col_lists]
                for r in range(nrows)
            ]
            out.append((sname, rows))
        return out
    except Exception:
        return None


def ingest_xlsx_file(path: Path, rel_path: str) -> IngestDocument:
    raw = path.read_bytes()
    file_sha = _sha(raw)
    doc_id = file_sha[:16]
    sheets = _read_xlsx_fastexcel(raw)
    if sheets is None:
        sheets = _read_xlsx_stdlib(raw)
    pages: List[IngestPage] = []
    tables: List[IngestTable] = []
    for pno, (sname, rows) in enumerate(sheets, start=1):
        pg, tbl = _rows_to_page_and_table(doc_id=doc_id, page_no=pno, sheet_name=sname, rows=rows)
        pages.append(pg)
        tables.append(tbl)
    return IngestDocument(
        doc_id=doc_id,
        rel_path=rel_path,
        media_kind=MediaKind.XLSX,
        file_sha256=file_sha,
        byte_size=len(raw),
        pages=pages,
        tables=tables,
    )
