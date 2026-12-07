"""统一转换调度：以 Markdown 为枢纽，实现任意格式互转。

输入（PDF / Word / Excel / PPT / Markdown）-> Markdown -> 目标格式。
"""

import os

from converters.docx_to_md import docx_to_md
from converters.md_to_docx import md_to_docx
from converters.md_to_pdf import md_to_pdf
from converters.md_to_pptx import md_to_pptx
from converters.md_to_xlsx import md_to_xlsx
from converters.pdf_to_md import pdf_to_md
from converters.pptx_to_md import pptx_to_md
from converters.xlsx_to_md import xlsx_to_md

# 支持的输入扩展名
INPUT_EXT = {".pdf", ".docx", ".xlsx", ".pptx", ".md", ".markdown"}

# 目标格式：key -> (扩展名, 中文名)
OUTPUT_FORMATS = {
    "md": (".md", "Markdown"),
    "docx": (".docx", "Word"),
    "xlsx": (".xlsx", "Excel"),
    "pptx": (".pptx", "PPT"),
    "pdf": (".pdf", "PDF"),
}


def to_markdown(src_path: str, ext: str, assets_dir: str, doc_name: str) -> str:
    """任意输入文件 -> Markdown 文本。"""
    if ext == ".pdf":
        return pdf_to_md(src_path, assets_dir, doc_name)
    if ext == ".docx":
        return docx_to_md(src_path, assets_dir, doc_name)
    if ext == ".xlsx":
        return xlsx_to_md(src_path, assets_dir, doc_name)
    if ext == ".pptx":
        return pptx_to_md(src_path, assets_dir, doc_name)
    if ext in (".md", ".markdown"):
        with open(src_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    raise ValueError(f"不支持的输入类型：{ext}")


def from_markdown(md: str, out_ext: str, out_path: str, assets_dir: str) -> None:
    """Markdown 文本 -> 目标格式，写入 out_path。"""
    if out_ext == ".md":
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
    elif out_ext == ".docx":
        md_to_docx(md, out_path, assets_dir)
    elif out_ext == ".xlsx":
        md_to_xlsx(md, out_path)
    elif out_ext == ".pptx":
        md_to_pptx(md, out_path, assets_dir)
    elif out_ext == ".pdf":
        md_to_pdf(md, out_path, assets_dir)
    else:
        raise ValueError(f"不支持的目标类型：{out_ext}")


def convert(
    src_path: str,
    src_ext: str,
    out_format: str,
    out_path: str,
    assets_dir: str,
    doc_name: str | None = None,
) -> None:
    """一步完成：输入文件 -> 目标格式。doc_name 用于给导出的图片命名。"""
    if out_format not in OUTPUT_FORMATS:
        raise ValueError(f"不支持的目标格式：{out_format}")
    out_ext = OUTPUT_FORMATS[out_format][0]
    if not doc_name:
        doc_name = os.path.splitext(os.path.basename(src_path))[0]

    # 同格式直接复制，避免无意义的中转
    if out_ext == src_ext and out_ext == os.path.splitext(out_path)[1]:
        with open(src_path, "rb") as f_in, open(out_path, "wb") as f_out:
            f_out.write(f_in.read())
        return

    md = to_markdown(src_path, src_ext, assets_dir, doc_name)
    from_markdown(md, out_ext, out_path, assets_dir)
