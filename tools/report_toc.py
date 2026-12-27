"""Extract real page numbers for report headings from the exported PDF."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import report_content as RC  # noqa: E402


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "").replace("\u00ad", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default=str(ROOT / "docs" / "toc_pages.json"))
    args = ap.parse_args()
    reader = PdfReader(args.pdf)
    texts = [norm(page.extract_text() or "") for page in reader.pages]
    anchor = norm("制造业的竞争力既取决于设备能力")
    body_start = next(i for i, t in enumerate(texts) if anchor in t)
    # The cover is unnumbered; Word's section 2 starts at visible page 1, so a
    # physical 0-based page index equals the visible page number for the body.
    headings = [(b["type"], b["text"]) for b in RC.BLOCKS if b["type"] in ("h1", "h2")]
    pages = {}
    cursor = body_start
    missing = []
    for kind, text in headings:
        target = norm(text)
        found = None
        for i in range(cursor, len(texts)):
            if target in texts[i]:
                found = i
                break
        if found is None:
            # Tolerate a PDF text-extraction artifact by matching a distinctive prefix.
            target_prefix = target[:14]
            for i in range(cursor, len(texts)):
                if target_prefix in texts[i]:
                    found = i
                    break
        if found is None:
            missing.append(text)
        else:
            pages[text] = int(found)  # visible page number = physical index
            cursor = found
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8")
    print("pdf_pages", len(texts), "body_start_physical_index", body_start)
    print("headings", len(headings), "mapped", len(pages), "missing", len(missing))
    if missing:
        print("MISSING:", json.dumps(missing, ensure_ascii=False))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
