"""轻量级 Markdown 解析器。

把 Markdown 文本解析成结构化 block 列表，供 MD -> Word/Excel/PPT/PDF 各转换器复用。
只覆盖常见结构：标题、段落、有序/无序列表、表格、图片、代码块、引用、分隔线。
"""

import re

# 需要从纯文本中去除的强调标记（保留内容）
_EMPHASIS = re.compile(r"\*\*|__|\*|`")


def strip_emphasis(text: str) -> str:
    """去掉加粗/斜体/行内代码的标记符号，保留文字本身。"""
    return _EMPHASIS.sub("", text)


def _is_separator(line: str) -> bool:
    """判断是否为表格分隔行，如 | --- | :--: |。"""
    s = line.strip()
    if "-" not in s:
        return False
    return all(ch in "|:- " for ch in s)


def _split_row(line: str) -> list[str]:
    """拆分一行表格为单元格。"""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.strip().replace("\\|", "|") for c in cells]


def parse_markdown(md: str) -> list[dict]:
    blocks: list[dict] = []
    lines = md.replace("\r\n", "\n").split("\n")
    n = len(lines)
    i = 0

    while i < n:
        line = lines[i]
        s = line.strip()

        if s == "":
            i += 1
            continue

        # 图片（独占一行）
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m:
            blocks.append({"type": "image", "alt": m.group(1), "src": m.group(2)})
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2).strip()})
            i += 1
            continue

        # 分隔线
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            blocks.append({"type": "hr"})
            i += 1
            continue

        # 表格
        if s.startswith("|") and i + 1 < n and _is_separator(lines[i + 1]):
            rows = [_split_row(s)]
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_split_row(lines[i]))
                i += 1
            blocks.append({"type": "table", "rows": rows})
            continue

        # 代码块
        if s.startswith("```"):
            i += 1
            code: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1  # 跳过结束```
            blocks.append({"type": "code", "text": "\n".join(code)})
            continue

        # 引用
        if s.startswith(">"):
            quote: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            blocks.append({"type": "blockquote", "text": " ".join(quote)})
            continue

        # 无序列表
        if re.match(r"^[-*+]\s+", s):
            items: list[str] = []
            while i < n and re.match(r"^[-*+]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*+]\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "bullet", "items": items})
            continue

        # 有序列表
        if re.match(r"^\d+[.)]\s+", s):
            items = []
            while i < n and re.match(r"^\d+[.)]\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+[.)]\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "ordered", "items": items})
            continue

        # 普通段落：合并连续的普通行
        para = [s]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                nxt == ""
                or nxt.startswith("|")
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith(">")
                or nxt.startswith("![")
                or re.match(r"^[-*+]\s+", nxt)
                or re.match(r"^\d+[.)]\s+", nxt)
                or re.match(r"^(-{3,}|\*{3,}|_{3,})$", nxt)
            ):
                break
            para.append(nxt)
            i += 1
        blocks.append({"type": "para", "text": " ".join(para)})

    return blocks
