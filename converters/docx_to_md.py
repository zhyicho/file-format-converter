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


def _save_blip(blip, doc, assets_dir: str, doc_name: str, img_state: dict) -> str | None:
    """把一枚 a:blip 图片导出为独立文件，返回 Markdown 引用；失败返回 None。"""
    r_id = blip.get(qn("r:embed"))
    if not r_id:
        return None
    part = doc.part.related_parts.get(r_id)
    if part is None:
        return None
    img_state["count"] += 1
    ext = os.path.splitext(str(part.partname))[1].lstrip(".") or "png"
    fname = f"{doc_name}_img{img_state['count']}.{ext}"
    with open(os.path.join(assets_dir, fname), "wb") as f:
        f.write(part.blob)
    return f"![图片](assets/{fname})"


def _para_to_md(para, doc, assets_dir: str, doc_name: str, img_state: dict) -> str:
    """按 run 在段落中的真实顺序输出文字与图片。

    旧实现把整段文字放在前面、图片一律追加到段尾，段内「文字-图-文字」
    混排时图片必错位。这里按 run 顺序处理，图片前的文字先输出。
    """
    style_name = para.style.name if (para.style and para.style.name) else ""
    heading = HEADING_MAP.get(style_name)
    is_list = "List" in style_name or "列表" in style_name

    out: list[str] = []  # 文字段落与图片引用，按真实顺序
    buf: list[str] = []  # 当前文字缓冲
    styled = False       # 标题/列表样式只作用于首段文字

    def flush_text() -> None:
        nonlocal styled
        text = "".join(buf).strip()
        buf.clear()
        if not text:
            return
        if heading and not styled:
            out.append(f"{heading} {text}")
        elif is_list and not styled:
            out.append(f"- {text}")
        else:
            out.append(text)
        styled = True

    # findall(".//w:r") 覆盖超链接等容器内的 run，且按文档顺序返回
    for run in para._element.findall(".//" + qn("w:r")):
        for child in run.iterchildren():
            if child.tag == qn("w:t"):
                buf.append(child.text or "")
            elif child.tag == qn("w:br"):
                buf.append(" ")
            elif child.tag in (qn("w:drawing"), qn("w:pict")):
                flush_text()  # 图片前的文字先输出，图片紧随其后
                for blip in child.findall(".//" + qn("a:blip")):
                    ref = _save_blip(blip, doc, assets_dir, doc_name, img_state)
                    if ref:
                        out.append(ref)
    flush_text()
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
