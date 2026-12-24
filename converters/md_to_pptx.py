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

        # 流式布局：按 block 真实顺序从上到下排放。
        # 旧实现把整页文字塞进一个文本框、表格/图片却从同一起点叠加定位，
        # 导致图文重叠、图片与说明文字分家。这里文字与图片共用同一个 cy 游标，
        # 遇到表格/图片时关闭当前文本框，后续文字另起新框。
        cy = Inches(1.5)
        state = {"tf": None, "used": False}

        def add_text(text: str) -> None:
            nonlocal cy
            if state["tf"] is None:
                box = slide.shapes.add_textbox(left, cy, width, Inches(0.5))
                state["tf"] = box.text_frame
                state["tf"].word_wrap = True
                state["used"] = False
            tf = state["tf"]
            p = tf.paragraphs[0] if not state["used"] else tf.add_paragraph()
            state["used"] = True
            p.text = text
            p.font.size = Pt(16)
            cy += Inches(0.4)  # 行高估算，保证后续元素顺序往下排

        for b in s["blocks"]:
            t = b["type"]
            if t in ("para", "blockquote", "code"):
                text = strip_emphasis(b.get("text", ""))
                if text:
                    add_text(text)
            elif t in ("bullet", "ordered"):
                for it in b["items"]:
                    add_text("• " + strip_emphasis(it))
            elif t == "table":
                state["tf"] = None  # 后续文字另起文本框，避免与表格重叠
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
                state["tf"] = None
                p = os.path.join(assets_dir, os.path.basename(b["src"]))
                if os.path.exists(p):
                    try:
                        slide.shapes.add_picture(p, left, cy, height=Inches(3))
                        cy += Inches(3.2)
                    except Exception:  # noqa: BLE001
                        pass

    prs.save(out_path)
