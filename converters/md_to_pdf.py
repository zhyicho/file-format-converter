"""Markdown -> PDF 转换（基于 reportlab，支持中文）。

使用系统字体 Arial Unicode.ttf 注册中文字体，保证中文正常显示。
"""

import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from converters.markdown_parser import parse_markdown, strip_emphasis

# 跨平台注册中文字体：依次尝试 macOS / Windows / Linux 常见中文字体，保证中文正常显示
_FONT_NAME = "Helvetica"  # 兜底（无中文）
_CJK_CANDIDATES = [
    # macOS
    ("/Library/Fonts/Arial Unicode.ttf", 0),
    ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
    ("/System/Library/Fonts/PingFang.ttc", 0),
    # Windows
    (r"C:\Windows\Fonts\msyh.ttc", 0),
    (r"C:\Windows\Fonts\simsun.ttc", 0),
    (r"C:\Windows\Fonts\Deng.ttf", 0),
    (r"C:\Windows\Fonts\simhei.ttf", 0),
    # Linux
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 0),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
]
for _path, _idx in _CJK_CANDIDATES:
    if os.path.exists(_path):
        try:
            pdfmetrics.registerFont(TTFont("CJK", _path, subfontIndex=_idx))
            _FONT_NAME = "CJK"
            break
        except Exception:  # noqa: BLE001
            continue

_CONTENT_W = 174 * mm  # A4 左右各 18mm 边距后的可用宽度


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _styles():
    return {
        1: ParagraphStyle("h1", fontName=_FONT_NAME, fontSize=20, leading=26,
                          spaceBefore=10, spaceAfter=8),
        2: ParagraphStyle("h2", fontName=_FONT_NAME, fontSize=16, leading=22,
                          spaceBefore=8, spaceAfter=6),
        3: ParagraphStyle("h3", fontName=_FONT_NAME, fontSize=13, leading=18,
                          spaceBefore=6, spaceAfter=4),
    }


def _body_style() -> ParagraphStyle:
    return ParagraphStyle("body", fontName=_FONT_NAME, fontSize=10.5, leading=16,
                          spaceAfter=4)


def _cell_style() -> ParagraphStyle:
    return ParagraphStyle("cell", fontName=_FONT_NAME, fontSize=9, leading=12)


def _image_flowable(path: str):
    try:
        with PILImage.open(path) as im:
            px_w, px_h = im.size
    except Exception:  # noqa: BLE001
        return None
    if not px_w:
        return None
    ratio = px_h / px_w
    width = min(_CONTENT_W, px_w * 0.264583 * mm)  # 96dpi 像素转 mm
    return RLImage(path, width=width, height=width * ratio)


def _table_flowable(rows: list[list[str]]):
    cell = _cell_style()
    ncol = max(len(r) for r in rows)
    data = []
    for row in rows:
        cells = [Paragraph(_esc(strip_emphasis(c)), cell) for c in row]
        while len(cells) < ncol:
            cells.append(Paragraph("", cell))
        data.append(cells)
    t = Table(data, colWidths=[_CONTENT_W / ncol] * ncol, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def md_to_pdf(md: str, out_path: str, assets_dir: str) -> None:
    blocks = parse_markdown(md)
    styles = _styles()
    body = _body_style()

    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
    )
    story = []

    for b in blocks:
        t = b["type"]
        if t == "heading":
            story.append(Paragraph(_esc(strip_emphasis(b["text"])), styles[min(b["level"], 3)]))
        elif t == "para":
            text = strip_emphasis(b["text"])
            if text:
                story.append(Paragraph(_esc(text), body))
        elif t == "bullet":
            for it in b["items"]:
                story.append(Paragraph("• " + _esc(strip_emphasis(it)), body))
        elif t == "ordered":
            for idx, it in enumerate(b["items"], start=1):
                story.append(Paragraph(f"{idx}. " + _esc(strip_emphasis(it)), body))
        elif t == "table":
            story.append(Spacer(1, 4))
            story.append(_table_flowable(b["rows"]))
            story.append(Spacer(1, 6))
        elif t == "image":
            p = os.path.join(assets_dir, os.path.basename(b["src"]))
            flow = _image_flowable(p) if os.path.exists(p) else None
            if flow is not None:
                story.append(Spacer(1, 4))
                story.append(flow)
                story.append(Spacer(1, 6))
        elif t == "code":
            story.append(Paragraph(_esc(b["text"]).replace("\n", "<br/>"), body))
        elif t == "blockquote":
            story.append(Paragraph("▎ " + _esc(strip_emphasis(b["text"])), body))
        elif t == "hr":
            story.append(HRFlowable(width="100%", color=colors.lightgrey, thickness=0.7))
            story.append(Spacer(1, 6))

    if not story:
        story.append(Paragraph("（空文档）", body))

    doc.build(story)
