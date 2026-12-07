"""PowerPoint(.pptx) -> Markdown 转换（基于 python-pptx）。

每页幻灯片转为一个 `## 第 N 页` 小节；提取文本框、表格、图片。
"""

import os

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def _iter_shapes(shapes):
    """递归遍历形状（含组合形状内的子形状）。"""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_shapes(shape.shapes)
        else:
            yield shape


def _text_of(shape) -> list[str]:
    lines = []
    for para in shape.text_frame.paragraphs:
        t = "".join(run.text for run in para.runs).strip()
        if t:
            lines.append(t)
    return lines


def _table_md(shape) -> str:
    tbl = shape.table
    rows = []
    for r in tbl.rows:
        rows.append([c.text.replace("\n", " ").replace("|", "\\|").strip() for c in r.cells])
    if not rows:
        return ""
    out = ["| " + " | ".join(rows[0]) + " |", "| " + " | ".join(["---"] * len(rows[0])) + " |"]
    for r in rows[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def pptx_to_md(pptx_path: str, assets_dir: str, doc_name: str) -> str:
    prs = Presentation(pptx_path)
    parts: list[str] = []
    img_count = 0
    slide_no = 0

    for slide in prs.slides:
        slide_no += 1
        parts.append(f"## 第 {slide_no} 页")

        for shape in _iter_shapes(slide.shapes):
            # 表格
            if getattr(shape, "has_table", False) and shape.has_table:
                md_tbl = _table_md(shape)
                if md_tbl:
                    parts.append(md_tbl)
                continue

            # 图片
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    image = shape.image
                except Exception:  # noqa: BLE001
                    continue
                img_count += 1
                ext = image.ext or "png"
                fname = f"{doc_name}_slide{slide_no}_img{img_count}.{ext}"
                with open(os.path.join(assets_dir, fname), "wb") as f:
                    f.write(image.blob)
                parts.append(f"![图片](assets/{fname})")
                continue

            # 文本
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                for line in _text_of(shape):
                    parts.append(line)

        parts.append("")

    return "\n".join(parts).strip() + "\n"
