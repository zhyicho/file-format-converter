# 文件格式转换工具 · FileFormatConverter

![icon](resources/icon_preview.png)

一个**本地运行、带图形界面**的文档格式转换工具。上传文件 → 自动识别格式 → 选择目标格式 → 一键转换 → 下载。所有转换在**本机完成，不上传云端**，隐私安全。

支持 **PDF / Word / Excel / PPT / Markdown** 任意互转，自动保留图片、表格、多 sheet、多页等内容。

---

## ✨ 功能特性

- **任意互转**：5 种格式两两转换，统一以 Markdown 为中转枢纽，行为一致可预测
- **自动识别输入格式**：上传即识别，显示类型标签
- **批量转换**：一次可传多个文件，统一转成同一种目标格式，支持逐个下载 / 整包 zip 下载
- **内容保留**：图片自动导出并引用、Excel 多工作表、PPT 多页、Word 标题层级与表格、中文 PDF 正常渲染
- **零配置**：桌面 App 双击即用，内置运行环境，无需安装 Python

### 转换矩阵

| 输入 \ 输出 | Markdown | Word | Excel | PPT | PDF |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **PDF** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Word** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Excel** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **PPT** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Markdown** | ✅ | ✅ | ✅ | ✅ | ✅ |

> 说明：结构差异大的转换（如 PDF→Excel）为"尽力而为"——表格进不同工作表、按标题切分幻灯片、文本进单元格，无法 100% 还原原始版式。

---

## ⬇️ 下载

| 系统 | 下载 | 说明 |
| :--- | :--- | :--- |
| **macOS**（Apple 芯片 / Intel） | [**FileFormatConverter-macOS.zip**](https://github.com/zhyicho/file-format-converter/releases/latest/download/FileFormatConverter-macOS.zip) | 解压后得到「文件格式转换工具.app」，拖入「应用程序」，双击即用 |
| **Windows** 10/11 | [**FileFormatConverter.exe**](https://github.com/zhyicho/file-format-converter/releases/latest/download/FileFormatConverter.exe) | 双击运行（由 GitHub Actions 在 Windows 机器上自动构建）|
| **鸿蒙 / HarmonyOS PC** | — | 见下方 [鸿蒙端说明](#-鸿蒙-harmonyos-端说明) |

👉 全部版本与历史记录：[**Releases 页面**](https://github.com/zhyicho/file-format-converter/releases)

**Windows 版说明**：exe 由本仓库的 GitHub Actions 在工作流中被标记为 Release 时自动编译（见 [.github/workflows/release.yml](.github/workflows/release.yml)）。首次发布后可能需要几分钟才会出现下载文件。

**macOS 打开提示**：首次打开若提示"无法验证开发者"，右键 App → **打开** 即可（本地应用，安全）。

---

## 🚀 从源码运行（开发者）

```bash
# 1. 获取代码
git clone https://github.com/zhyicho/file-format-converter.git
cd file-format-converter

# 2. 创建虚拟环境并安装依赖（推荐 Python 3.12）
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. 启动
python launcher.py
```

启动后会自动打开浏览器（默认 http://127.0.0.1:8000，端口被占用会自动顺延）。

> 也可用 `uvicorn app:app --port 8000` 直接起服务；macOS 用户还可双击 `start.command`。

## 📦 打包成桌面 App

**macOS**（在 Mac 上执行）：

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --name "文件格式转换工具" \
  --icon "resources/icon.icns" --add-data "static:static" \
  --collect-all pymupdf --collect-all docx --collect-all pptx \
  --collect-all openpyxl --collect-all reportlab --collect-all multipart \
  --hidden-import app --hidden-import converters launcher.py
```

**Windows**（在 Windows 上执行，注意 `--add-data` 用 `;` 分隔）：

```bat
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name FileFormatConverter ^
  --add-data "static;static" ^
  --collect-all pymupdf --collect-all docx --collect-all pptx ^
  --collect-all openpyxl --collect-all reportlab --collect-all multipart ^
  launcher.py
```

> PyInstaller **不支持跨平台编译**：macOS 的 .app 只能在 Mac 上打包，Windows 的 .exe 只能在 Windows 上打包。本仓库通过 GitHub Actions 的 Windows 机器自动产出 exe。

---

## 🧩 项目结构

```
.
├── launcher.py              # 打包入口：起服务 + 自动开浏览器 + 跨平台输出目录
├── app.py                   # FastAPI 后端：批量转换接口、单文件/整包下载
├── converters/              # 转换核心
│   ├── dispatch.py          # 统一调度（任意格式 → Markdown → 任意格式）
│   ├── markdown_parser.py   # 轻量 Markdown 解析
│   ├── pdf_to_md.py         # PDF → MD（PyMuPDF）
│   ├── docx_to_md.py        # Word → MD（python-docx）
│   ├── xlsx_to_md.py        # Excel → MD（openpyxl，多 sheet）
│   ├── pptx_to_md.py        # PPT → MD（python-pptx，多页）
│   ├── md_to_docx.py        # MD → Word
│   ├── md_to_xlsx.py        # MD → Excel
│   ├── md_to_pptx.py        # MD → PPT
│   └── md_to_pdf.py         # MD → PDF（reportlab，跨平台中文）
├── static/                  # 前端界面（HTML/CSS/JS）
├── resources/               # 图标（icon.svg / icon.icns / 预览图）
├── requirements.txt
└── .github/workflows/       # GitHub Actions：自动构建 Windows exe
```

## 🛠 技术栈

- **后端**：FastAPI + Uvicorn
- **转换库**：PyMuPDF、python-docx、openpyxl、python-pptx、reportlab、python-markdown
- **前端**：原生 HTML/CSS/JavaScript（无框架，轻量）
- **打包**：PyInstaller

---

## 📱 鸿蒙 HarmonyOS 端说明

**结论：无法直接从本 Python 项目"打包"出鸿蒙原生 App。**

原因：HarmonyOS NEXT（含 PC 版）的应用必须使用 **ArkTS / ArkUI** 原生开发，打包为 `.hap/.app`，其运行时**不能运行 Python 程序**。要支持鸿蒙，等于用鸿蒙技术栈**重写界面与转换逻辑**，属于独立工程。

可行路线（按成本从低到高）：

1. **浏览器访问（最省事）**：鸿蒙 PC 自带浏览器。在本机或局域网服务器运行本工具的服务后，用鸿蒙 PC 浏览器访问 `http://<主机IP>:8000` 即可使用同一套界面与功能。
2. **Web 壳 App**：用 ArkTS 的 `Web` 组件包一个壳，加载上面的网页服务地址，做成一个可安装的鸿蒙应用（仍需一个可访问的服务端）。
3. **纯原生重写**：用 ArkTS 完全重写界面，并集成鸿蒙生态的文档解析能力（目前 PDF/Office 解析的第三方能力需自行集成），成本最高。

> 如果你需要，我可以进一步帮你搭第 1 种（局域网/浏览器访问）或第 2 种（ArkTS Web 壳）方案。

---

## ❓ 常见问题

- **中文 PDF 出现方块？** 说明源文件本身未内嵌中文字体（如扫描件）。扫描版 PDF 无文字层，需要 OCR，本项目暂未包含。
- **关闭浏览器标签后要退出程序？** macOS：在 Dock 图标右键退出；Windows：关闭弹出的控制台窗口或在任务管理器结束进程。
- **端口被占用？** 程序会自动从 8000 起向后寻找空闲端口。

---

## 📄 License

仅供学习与个人使用。转换效果取决于源文件本身质量。
