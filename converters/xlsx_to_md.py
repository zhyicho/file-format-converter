"""Excel(.xlsx) -> Markdown 转换（基于 openpyxl）。

每个工作表转为一个 `## 表名` 小节 + Markdown 表格；工作表中的图片尽力导出。
"""

import os
import re

import openpyxl


def _safe(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|\s]+', "_", str(name))


def _cell_str(v) -> str:
    if v is None:
        return ""
    return str(v).replace("\n", " ").replace("|", "\\|").strip()


def _sheet_to_table(ws) -> str:
    rows: list[list[str]] = []
    for row in ws.iter_rows():
        vals = [_cell_str(c.value) for c in row]
        if any(v != "" for v in vals):
            rows.append(vals)
    if not rows:
        return ""

    # 去掉全空的尾部列
    maxc = 0
    for r in rows:
        for idx in range(len(r) - 1, -1, -1):
            if r[idx] != "":
                maxc = max(maxc, idx + 1)
                break

    norm = [(r + [""] * maxc)[:maxc] for r in rows]
    header = norm[0]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * maxc) + " |"]
    for r in norm[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def xlsx_to_md(xlsx_path: str, assets_dir: str, doc_name: str) -> str:
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    parts: list[str] = []
    img_count = 0

    for ws in wb.worksheets:
        parts.append(f"## {ws.title}")
        table = _sheet_to_table(ws)
        if table:
            parts.append(table)

        # 图片（尽力导出）
        for img in getattr(ws, "_images", []):
            try:
                data = img._data()
            except Exception:  # noqa: BLE001
                continue
            img_count += 1
            fname = f"{doc_name}_{_safe(ws.title)}_img{img_count}.png"
            with open(os.path.join(assets_dir, fname), "wb") as f:
                f.write(data)
            parts.append(f"![图片](assets/{fname})")

        parts.append("")

    return "\n".join(parts).strip() + "\n"
