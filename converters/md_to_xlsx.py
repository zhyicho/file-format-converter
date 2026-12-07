"""Markdown -> Excel(.xlsx) 转换（基于 openpyxl）。

- 所有正文（标题/段落/列表）写入「正文」工作表；
- 每个 Markdown 表格单独写入一个工作表（表1、表2 ...）。
"""

import openpyxl

from converters.markdown_parser import parse_markdown, strip_emphasis


def md_to_xlsx(md: str, out_path: str) -> None:
    blocks = parse_markdown(md)
    wb = openpyxl.Workbook()

    # 正文表
    ws = wb.active
    ws.title = "正文"
    r = 1
    for b in blocks:
        t = b["type"]
        if t == "heading":
            ws.cell(row=r, column=1, value=strip_emphasis(b["text"])).font = openpyxl.styles.Font(bold=True)
            r += 1
        elif t in ("para", "blockquote", "code"):
            text = strip_emphasis(b.get("text", ""))
            if text:
                ws.cell(row=r, column=1, value=text)
                r += 1
        elif t in ("bullet", "ordered"):
            for it in b["items"]:
                ws.cell(row=r, column=1, value="• " + strip_emphasis(it))
                r += 1

    # 每个表格一个工作表
    tables = [b for b in blocks if b["type"] == "table"]
    for ti, b in enumerate(tables, start=1):
        sheet = wb.create_sheet(title=f"表{ti}")
        for ri, row in enumerate(b["rows"], start=1):
            for ci, val in enumerate(row, start=1):
                sheet.cell(row=ri, column=ci, value=strip_emphasis(val))

    wb.save(out_path)
