"""PDF -> Markdown 转换（基于 PyMuPDF / fitz）。

按页面视觉位置（先上后下、再左后右）逐块输出文字与图片，
并将页面内嵌图片导出为独立文件，用 Markdown 图片语法引用。

注意：get_text("dict") 默认按 PDF 内容流顺序返回 blocks，而图片常在内容流
末尾统一绘制，与视觉位置不一致。必须加 sort=True 按视觉位置排序，
否则图片会错位到页首/页尾。
"""

import os

import pymupdf  # PyMuPDF


def pdf_to_md(pdf_path: str, assets_dir: str, doc_name: str) -> str:
    """把 PDF 转成 Markdown 文本。

    参数:
        pdf_path:   源 PDF 文件路径
        assets_dir: 图片输出目录
        doc_name:   文档名（用于给导出的图片命名）
    返回:
        Markdown 字符串，图片以 `![](assets/xxx.png)` 相对路径引用。
    """
    doc = pymupdf.open(pdf_path)
    parts: list[str] = []
    img_count = 0

    for page_index, page in enumerate(doc):
        # sort=True：按视觉位置（y 再 x）排序 blocks，避免图片块按内容流顺序错位
        page_dict = page.get_text("dict", sort=True)
        for block in page_dict.get("blocks", []):
            btype = block.get("type", 0)

            if btype == 0:  # 文本块
                line_texts = []
                for line in block.get("lines", []):
                    span_text = "".join(span.get("text", "") for span in line.get("spans", []))
                    if span_text.strip():
                        line_texts.append(span_text)
                if line_texts:
                    parts.append("\n".join(line_texts))

            elif btype == 1:  # 图片块
                img_bytes = block.get("image")
                ext = block.get("ext") or "png"
                if img_bytes:
                    img_count += 1
                    fname = f"{doc_name}_img{img_count}.{ext}"
                    with open(os.path.join(assets_dir, fname), "wb") as f:
                        f.write(img_bytes)
                    parts.append(f"![图片](assets/{fname})")

        # 页面之间加分隔线
        if page_index < len(doc) - 1:
            parts.append("\n---\n")

    doc.close()
    return "\n\n".join(parts).strip() + "\n"
