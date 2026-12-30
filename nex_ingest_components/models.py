"""Strict DPv2-IS models for polyglot dataroom ingestion and SHA-256 lineage."""
from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class _StrictIngestModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_assignment=True,
        json_schema_extra={"additionalProperties": False},
    )


class MediaKind(str, Enum):
    PDF = "PDF"
    XLSX = "XLSX"
    CSV = "CSV"
    DOCX = "DOCX"
    PPTX = "PPTX"
    HTML = "HTML"
    TEXT = "TEXT"


class IngestPage(_StrictIngestModel):
    doc_id: str = Field(..., pattern=r"^[0-9a-f]{16}$", description="Deterministic 16-hex SHA-256 document identifier.", json_schema_extra={"example": "0123456789abcdef"})
    page_no: int = Field(..., ge=1, le=1000000, description="One-based page, slide, or worksheet index.", json_schema_extra={"example": 1})
    section_label: str = Field(..., min_length=1, max_length=160, description="Human-readable page, sheet, or slide title.", json_schema_extra={"example": "Sheet1"})
    sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$", description="Exact SHA-256 digest of extracted page text.", json_schema_extra={"example": "a" * 64})
    char_count: int = Field(..., ge=0, le=50000000, description="Character length of normalized extracted text.", json_schema_extra={"example": 1024})
    needs_ocr: bool = Field(..., description="True when a PDF page contains no extractable text layer.", json_schema_extra={"example": False})
    text_body: str = Field(..., min_length=0, max_length=5000000, description="Normalized verbatim extracted text content.", json_schema_extra={"example": "Revenue: $1,250,000.00"})


class IngestTable(_StrictIngestModel):
    doc_id: str = Field(..., pattern=r"^[0-9a-f]{16}$", description="Parent document 16-hex identifier.", json_schema_extra={"example": "0123456789abcdef"})
    sheet_name: str = Field(..., min_length=1, max_length=128, description="Worksheet or CSV table label.", json_schema_extra={"example": "Ledger"})
    headers: List[str] = Field(..., min_length=0, max_length=512, description="Ordered column header strings.", json_schema_extra={"example": ["account", "amount_cents"]})
    row_count: int = Field(..., ge=0, le=10000000, description="Total extracted data row count.", json_schema_extra={"example": 42})
    sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$", description="SHA-256 digest of canonical serialized rows.", json_schema_extra={"example": "b" * 64})


class IngestDocument(_StrictIngestModel):
    doc_id: str = Field(..., pattern=r"^[0-9a-f]{16}$", description="Unique 16-hex SHA-256 prefix of raw file bytes.", json_schema_extra={"example": "0123456789abcdef"})
    rel_path: str = Field(..., min_length=1, max_length=512, description="Relative path inside the ingested dataroom.", json_schema_extra={"example": "financials/q4_ledger.xlsx"})
    media_kind: MediaKind = Field(..., description="Detected canonical media format.", json_schema_extra={"example": "XLSX"})
    file_sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$", description="Full SHA-256 hash of raw source file bytes.", json_schema_extra={"example": "c" * 64})
    byte_size: int = Field(..., ge=0, le=2000000000, description="Raw file size in bytes on disk.", json_schema_extra={"example": 18432})
    pages: List[IngestPage] = Field(..., min_length=0, description="Ordered extracted page records with SHA-256 lineage.")
    tables: List[IngestTable] = Field(..., min_length=0, description="Extracted structured tabular metadata records.")


class IngestManifest(_StrictIngestModel):
    root_path: str = Field(..., min_length=1, max_length=1024, description="Canonical root directory scanned for ingestion.", json_schema_extra={"example": "/tmp/dataroom"})
    total_files: int = Field(..., ge=0, le=1000000, description="Count of unique non-duplicate documents ingested.", json_schema_extra={"example": 12})
    duplicate_files_skipped: int = Field(..., ge=0, le=1000000, description="Count of byte-identical duplicate files deduplicated.", json_schema_extra={"example": 2})
    total_pages: int = Field(..., ge=0, le=10000000, description="Cumulative count of extracted pages across all documents.", json_schema_extra={"example": 148})
    documents: List[IngestDocument] = Field(..., min_length=0, description="Deterministically sorted ingested document records.")


IngestPage.model_rebuild()
IngestTable.model_rebuild()
IngestDocument.model_rebuild()
IngestManifest.model_rebuild()
