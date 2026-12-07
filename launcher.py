"""macOS 独立 App 打包入口。

职责：
- 解析静态资源目录（PyInstaller 打包后在 _MEIPASS）
- 选择可写的输出/日志目录（~/Library/Application Support/文件格式转换工具）
- 挑选可用端口，启动内嵌 Web 服务
- 启动后自动在默认浏览器打开操作界面
关闭方式：在 Dock 图标右键退出（或 Cmd+Q）。
"""

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def app_support_dir() -> Path:
    if os.name == "nt":  # Windows
        base = Path(os.environ.get("APPDATA", str(Path.home()))) / "文件格式转换工具"
    elif sys.platform == "darwin":  # macOS
        base = Path.home() / "Library" / "Application Support" / "文件格式转换工具"
    else:  # Linux
        base = Path.home() / ".local" / "share" / "文件格式转换工具"
    base.mkdir(parents=True, exist_ok=True)
    return base


def find_free_port(start: int = 8000, tries: int = 30) -> int:
    for p in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return start


def main() -> None:
    support = app_support_dir()

    # windowed 应用无控制台，重定向输出到日志文件，便于排查
    log_path = support / "app.log"
    try:
        logf = open(log_path, "a", buffering=1, encoding="utf-8")
        sys.stdout = logf
        sys.stderr = logf
    except Exception:  # noqa: BLE001
        pass

    res = resource_dir()
    os.environ["CONVERTER_STATIC_DIR"] = str(res / "static")
    out_dir = support / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    os.environ["CONVERTER_OUTPUT_DIR"] = str(out_dir)

    sys.path.insert(0, str(res))

    import uvicorn
    from app import app

    port = find_free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"[launcher] 启动服务于 {url}", flush=True)

    def open_browser() -> None:
        if os.environ.get("CONVERTER_NO_OPEN"):
            return
        time.sleep(1.6)
        webbrowser.open(url)

    threading.Thread(target=open_browser, daemon=True).start()

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)


if __name__ == "__main__":
    main()
