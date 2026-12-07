"""Markdown -> Word(.docx) 转换（基于 python-docx）。"""

import os

from docx import Document
from docx.shared import Inches

from converters.markdown_parser import parse_markdown, strip_emphasis


def _resolve_image(src: str, assets_dir: str) -> str | None:
    p = os.path.join(assets_dir, os.path.basename(src))
    return p if os.path.exists(p) else None


def md_to_docx(md: str, out_path: str, assets_dir: str) -> None:
    blocks = parse_markdown(md)
    doc = Document()

    for b in blocks:
        t = b["type"]
        if t == "heading":
            doc.add_heading(strip_emphasis(b["text"]), level=min(b["level"], 9))
        elif t == "para":
            text = strip_emphasis(b["text"])
            if text:
                doc.add_paragraph(text)
        elif t == "bullet":
            for it in b["items"]:
                doc.add_paragraph(strip_emphasis(it), style="List Bullet")
        elif t == "ordered":
            for it in b["items"]:
                doc.add_paragraph(strip_emphasis(it), style="List Number")
        elif t == "table":
            rows = b["rows"]
            ncol = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncol)
            table.style = "Table Grid"
            for ri, row in enumerate(rows):
                for ci in range(ncol):
                    val = row[ci] if ci < len(row) else ""
                    table.cell(ri, ci).text = strip_emphasis(val)
        elif t == "image":
            p = _resolve_image(b["src"], assets_dir)
            if p:
                try:
                    doc.add_picture(p, width=Inches(4.8))
                except Exception:  # noqa: BLE001
                    doc.add_paragraph(f"[图片: {b['src']}]")
            else:
                doc.add_paragraph(f"[图片缺失: {b['src']}]")
        elif t == "code":
            doc.add_paragraph(b["text"])
        elif t == "blockquote":
            doc.add_paragraph(strip_emphasis(b["text"]))
        elif t == "hr":
            doc.add_paragraph("—" * 12)

    doc.save(out_path)
