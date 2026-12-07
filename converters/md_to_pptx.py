"""Markdown -> PowerPoint(.pptx) 转换（基于 python-pptx）。

以 Markdown 的一级/二级标题切分幻灯片：第一个标题前的内容归入首页。
每页内正文转文本框要点，表格转表格，图片插入。
"""

import os

from pptx import Presentation
from pptx.util import Inches, Pt

from converters.markdown_parser import parse_markdown, strip_emphasis


def _split_slides(blocks: list[dict]) -> list[dict]:
    slides: list[dict] = []
    current = None
    for b in blocks:
        if b["type"] == "heading" and b["level"] <= 2:
            if current:
                slides.append(current)
            current = {"title": b["text"], "blocks": []}
        else:
            if current is None:
                current = {"title": "", "blocks": []}
            current["blocks"].append(b)
    if current:
        slides.append(current)
    return slides or [{"title": "", "blocks": blocks}]


def md_to_pptx(md: str, out_path: str, assets_dir: str) -> None:
    blocks = parse_markdown(md)
    slides = _split_slides(blocks)

    prs = Presentation()
    blank = prs.slide_layouts[6]
    left = Inches(0.6)
    width = prs.slide_width - Inches(1.2)

    for s in slides:
        slide = prs.slides.add_slide(blank)

        if s["title"]:
            tb = slide.shapes.add_textbox(left, Inches(0.4), width, Inches(1.0))
            tf = tb.text_frame
            tf.word_wrap = True
            run = tf.paragraphs[0].add_run()
            run.text = strip_emphasis(s["title"])
            run.font.size = Pt(28)
            run.font.bold = True

        cy = Inches(1.5)
        cbox = slide.shapes.add_textbox(left, cy, width, prs.slide_height - cy - Inches(0.5))
        ctf = cbox.text_frame
        ctf.word_wrap = True
        used = False

        for b in s["blocks"]:
            t = b["type"]
            if t in ("para", "blockquote", "code"):
                text = strip_emphasis(b.get("text", ""))
                if not text:
                    continue
                p = ctf.paragraphs[0] if not used else ctf.add_paragraph()
                used = True
                p.text = text
                p.font.size = Pt(16)
            elif t in ("bullet", "ordered"):
                for it in b["items"]:
                    p = ctf.paragraphs[0] if not used else ctf.add_paragraph()
                    used = True
                    p.text = "• " + strip_emphasis(it)
                    p.font.size = Pt(16)
            elif t == "table":
                rows = b["rows"]
                ncol = max(len(r) for r in rows)
                nrow = len(rows)
                tbl = slide.shapes.add_table(
                    nrow, ncol, left, cy, width, Inches(0.4) * nrow
                ).table
                for ri, row in enumerate(rows):
                    for ci in range(ncol):
                        tbl.cell(ri, ci).text = strip_emphasis(row[ci] if ci < len(row) else "")
                cy += Inches(0.4) * nrow + Inches(0.2)
            elif t == "image":
                p = os.path.join(assets_dir, os.path.basename(b["src"]))
                if os.path.exists(p):
                    try:
                        slide.shapes.add_picture(p, left, cy, height=Inches(3))
                        cy += Inches(3.2)
                    except Exception:  # noqa: BLE001
                        pass

    prs.save(out_path)
