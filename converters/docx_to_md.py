"""Word(.docx) -> Markdown 转换（基于 python-docx）。

按文档中段落与表格的真实顺序输出：
- 识别标题样式（Heading 1~9 / 标题 1~9）转为 # 级标题
- 普通段落转普通文本，列表段落转无序列表
- 表格转 Markdown 表格
- 段落中内嵌的图片导出为独立文件并用 Markdown 引用
"""

import os

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table


# 标题样式 -> Markdown 井号
HEADING_MAP: dict[str, str] = {}
for _i in range(1, 10):
    _hash = "#" * min(_i, 6)
    HEADING_MAP[f"Heading {_i}"] = _hash
    HEADING_MAP[f"Heading{_i}"] = _hash
    HEADING_MAP[f"标题 {_i}"] = _hash
    HEADING_MAP[f"标题{_i}"] = _hash
HEADING_MAP["Title"] = "#"
HEADING_MAP["标题"] = "#"


def _iter_block_items(parent):
    """按文档真实顺序依次产出 Paragraph 与 Table。"""
    from docx.document import Document as _Document

    if isinstance(parent, _Document):
        parent_elm = parent.element.body
    else:
        parent_elm = parent._tc

    for child in parent_elm.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)


def _save_images_in_para(para, doc, assets_dir: str, doc_name: str, img_state: dict) -> list[str]:
    """导出段落中的内嵌图片，返回 Markdown 图片引用列表。"""
    results = []
    for blip in para._element.findall(".//" + qn("a:blip")):
        r_id = blip.get(qn("r:embed"))
        if not r_id:
            continue
        part = doc.part.related_parts.get(r_id)
        if part is None:
            continue
        img_state["count"] += 1
        ext = os.path.splitext(str(part.partname))[1].lstrip(".") or "png"
        fname = f"{doc_name}_img{img_state['count']}.{ext}"
        with open(os.path.join(assets_dir, fname), "wb") as f:
            f.write(part.blob)
        results.append(f"![图片](assets/{fname})")
    return results


def _para_to_md(para, doc, assets_dir: str, doc_name: str, img_state: dict) -> str:
    text = (para.text or "").strip()
    style_name = para.style.name if (para.style and para.style.name) else ""
    heading = HEADING_MAP.get(style_name)
    imgs = _save_images_in_para(para, doc, assets_dir, doc_name, img_state)

    out = []
    if heading and text:
        out.append(f"{heading} {text}")
    elif ("List" in style_name or "列表" in style_name) and text:
        out.append(f"- {text}")
    elif text:
        out.append(text)

    out.extend(imgs)
    return "\n\n".join(out)


def _table_to_md(table) -> str:
    rows = list(table.rows)
    if not rows:
        return ""
    md_lines = []
    for r_idx, row in enumerate(rows):
        cells = [c.text.replace("\n", " ").replace("|", "\\|").strip() for c in row.cells]
        md_lines.append("| " + " | ".join(cells) + " |")
        if r_idx == 0:
            md_lines.append("| " + " | ".join(["---"] * len(cells)) + " |")
    return "\n".join(md_lines)


def docx_to_md(docx_path: str, assets_dir: str, doc_name: str) -> str:
    doc = Document(docx_path)
    img_state = {"count": 0}
    parts: list[str] = []

    for block in _iter_block_items(doc):
        if isinstance(block, Paragraph):
            md = _para_to_md(block, doc, assets_dir, doc_name, img_state)
            if md:
                parts.append(md)
        elif isinstance(block, Table):
            md = _table_to_md(block)
            if md:
                parts.append(md)

    return "\n\n".join(parts).strip() + "\n"
