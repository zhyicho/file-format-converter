"""文件格式转换工具 —— Web 服务入口（FastAPI）。

支持任意互转：PDF / Word / Excel / PPT / Markdown。
- 自动识别输入格式（按扩展名）
- 用户选择统一的目标格式，可一次上传多个文件批量转换
- 转换完成后逐个下载，或整批打包下载
"""

import os
import re
import uuid
import zipfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from converters.dispatch import INPUT_EXT, OUTPUT_FORMATS, convert

BASE_DIR = Path(__file__).resolve().parent
# 打包运行时由 launcher 通过环境变量指定可写输出目录与静态资源目录
STATIC_DIR = Path(os.environ.get("CONVERTER_STATIC_DIR", str(BASE_DIR / "static")))
OUTPUT_DIR = Path(os.environ.get("CONVERTER_OUTPUT_DIR", str(BASE_DIR / "outputs")))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 公网部署防护：单文件大小上限（可通过环境变量 MAX_UPLOAD_MB 调整），结果保留时长
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "50")) * 1024 * 1024
RESULT_TTL_SECONDS = int(os.environ.get("RESULT_TTL_HOURS", "2")) * 3600


def _cleanup_expired() -> None:
    """删除超过保留时长的历史转换批次，避免磁盘被占满。"""
    import shutil
    import time

    now = time.time()
    if not OUTPUT_DIR.exists():
        return
    for child in OUTPUT_DIR.iterdir():
        try:
            if child.is_dir() and now - child.stat().st_mtime > RESULT_TTL_SECONDS:
                shutil.rmtree(child, ignore_errors=True)
            elif child.is_file() and child.suffix == ".zip" and now - child.stat().st_mtime > RESULT_TTL_SECONDS:
                child.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001
            continue


_cleanup_expired()  # 服务启动时先清一轮旧批次

app = FastAPI(title="文件格式转换工具")
app.mount("/files", StaticFiles(directory=str(OUTPUT_DIR)), name="files")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _safe_stem(name: str) -> str:
    stem = os.path.splitext(os.path.basename(name))[0]
    stem = re.sub(r'[\\/*?:"<>|]+', "_", stem).strip().replace(" ", "_")
    return stem or "document"


def _out_files(item_dir: Path) -> list[Path]:
    """某个文件的输出产物（排除 _input 源文件、assets 目录与 zip 打包）。"""
    outs = []
    for p in item_dir.iterdir():
        if not p.is_file():
            continue
        if p.name.startswith("_input."):
            continue
        if p.suffix == ".zip":
            continue
        outs.append(p)
    return outs


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.post("/api/convert")
async def convert_files(files: list[UploadFile] = File(...), out_format: str = Form(...)):
    if out_format not in OUTPUT_FORMATS:
        raise HTTPException(400, f"不支持的目标格式：{out_format}")
    if not files:
        raise HTTPException(400, "请至少选择一个文件")

    _cleanup_expired()  # 每次请求顺手清理过期批次，防止磁盘占满

    batch_id = uuid.uuid4().hex[:12]
    batch_dir = OUTPUT_DIR / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)

    out_ext = OUTPUT_FORMATS[out_format][0]
    results = []

    for idx, uf in enumerate(files):
        name = uf.filename or f"file{idx}"
        ext = os.path.splitext(name)[1].lower()
        item = {"index": idx, "input_name": name, "input_ext": ext, "ok": False}

        if ext not in INPUT_EXT:
            item["error"] = f"不支持的文件类型：{ext or '未知'}"
            results.append(item)
            continue

        item_dir = batch_dir / str(idx)
        assets_dir = item_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        src_path = item_dir / ("_input" + ext)
        data = await uf.read()
        if len(data) > MAX_UPLOAD_BYTES:
            item["error"] = f"文件过大（超过 {MAX_UPLOAD_BYTES // 1024 // 1024}MB 上限），已跳过"
            results.append(item)
            continue
        src_path.write_bytes(data)

        doc_name = _safe_stem(name)
        out_name = doc_name + out_ext
        out_path = item_dir / out_name

        try:
            convert(str(src_path), ext, out_format, str(out_path), str(assets_dir), doc_name=doc_name)
            has_assets = assets_dir.exists() and any(assets_dir.iterdir())
            item.update(
                ok=True,
                out_name=out_name,
                out_format=out_format,
                has_assets=has_assets,
                download_url=f"/api/item/{batch_id}/{idx}",
            )
        except Exception as e:  # noqa: BLE001
            item["error"] = f"转换失败：{e}"

        results.append(item)

    return JSONResponse(
        {
            "batch_id": batch_id,
            "out_format": out_format,
            "out_label": OUTPUT_FORMATS[out_format][1],
            "results": results,
            "batch_download_url": f"/api/batch/{batch_id}",
        }
    )


@app.get("/api/item/{batch_id}/{idx}")
def download_item(batch_id: str, idx: int):
    item_dir = OUTPUT_DIR / batch_id / str(idx)
    if not item_dir.exists():
        raise HTTPException(404, "结果不存在或已过期")
    outs = _out_files(item_dir)
    if not outs:
        raise HTTPException(404, "结果不存在")
    out = outs[0]

    assets_dir = item_dir / "assets"
    if assets_dir.exists() and any(assets_dir.iterdir()):
        zip_path = item_dir / (out.stem + ".zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(out, out.name)
            for img in sorted(assets_dir.iterdir()):
                if img.is_file():
                    zf.write(img, f"assets/{img.name}")
        return FileResponse(zip_path, filename=out.stem + ".zip", media_type="application/zip")

    return FileResponse(out, filename=out.name)


@app.get("/api/batch/{batch_id}")
def download_batch(batch_id: str):
    batch_dir = OUTPUT_DIR / batch_id
    if not batch_dir.exists():
        raise HTTPException(404, "结果不存在或已过期")

    zip_path = OUTPUT_DIR / f"{batch_id}_all.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for item_dir in sorted(
            (p for p in batch_dir.iterdir() if p.is_dir()),
            key=lambda p: int(p.name) if p.name.isdigit() else 0,
        ):
            outs = _out_files(item_dir)
            if not outs:
                continue
            out = outs[0]
            folder = f"{item_dir.name}_{out.stem}"  # 用序号前缀避免同名冲突
            zf.write(out, f"{folder}/{out.name}")
            assets_dir = item_dir / "assets"
            if assets_dir.exists():
                for img in sorted(assets_dir.iterdir()):
                    if img.is_file():
                        zf.write(img, f"{folder}/assets/{img.name}")

    return FileResponse(zip_path, filename=f"转换结果_{batch_id}.zip", media_type="application/zip")
