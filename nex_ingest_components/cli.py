"""Standalone CLI for nex-ingest dataroom crawling & manifest generation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .dataroom import crawl_dataroom


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="nex-ingest", description="Polyglot dataroom ingestion CLI.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("scan", help="Crawl a directory and emit deterministic SHA-256 manifest JSON.")
    sc.add_argument("root", type=Path)
    sc.add_argument("--out", type=Path, default=None)
    sc.add_argument("--workers", type=int, default=4)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "scan":
        manifest = crawl_dataroom(args.root.resolve(), max_workers=args.workers)
        payload = manifest.model_dump_json(indent=2)
        if args.out is not None:
            args.out.write_text(payload, encoding="utf-8")
            print(json.dumps({"written": str(args.out), "files": manifest.total_files, "pages": manifest.total_pages}))
        else:
            print(payload)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
