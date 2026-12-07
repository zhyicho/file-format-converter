---
title: 文件格式转换工具
emoji: 📄
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# 文件格式转换工具 · FileFormatConverter

> 一个**本地运行、带图形界面**的文档格式转换工具，支持 **PDF / Word / Excel / PPT / Markdown 任意互转**。上传 → 选目标格式 → 一键转换 → 下载，**全程在本机完成、不上传云端**，隐私安全。

## 📸 界面总览

<p align="center">
  <img src="docs/screenshot-home.png" alt="文件格式转换工具 操作界面" width="720">
</p>

界面十分简洁，操作只需三步：

1. **① 上传文件**（上方虚线拖拽区）：把文件拖进虚线框，或点击选择；支持**一次多选**。上传后会自动识别类型，显示 `PDF / Word / Excel / PPT / MD` 标签。
2. **② 选择转出格式**（「转出为」一排按钮）：选择本次要转成的目标格式 —— Markdown / Word / Excel / PPT / PDF，每次统一一种。
3. **③ 开始转换**（底部紫色按钮）：点击「开始转换」，稍候在下方「转换结果」里逐个下载；多个文件还可**一键打包下载 zip**。

## ✨ 功能说明

- **任意互转**：5 种格式两两转换（见下方矩阵），统一以 Markdown 为中转枢纽，行为一致、可预测。
- **自动识别输入格式**：上传即按扩展名识别并显示类型标签，无需手动指定来源格式。
- **批量 + 统一目标格式**：一次可传多个文件，统一转成同一种目标格式；支持逐个下载，也可整包 zip 下载。
- **内容尽量保留**：图片自动导出并引用、Excel 多工作表分别成表、PPT 多页分节、Word 标题层级与表格、中文 PDF 正常渲染。
- **零配置桌面 App**：macOS / Windows 双击即用，内置运行环境，无需安装 Python。

### 批量转换与下载

一次选多个文件、统一转成同一种目标格式，转换完成后可逐个下载，或整包 zip 下载：

<p align="center">
  <img src="docs/screenshot-result.png" alt="批量转换结果与下载" width="720">
</p>

上图中把 Word / Excel / PPT 三个文件一次性转换为 PDF：结果区逐个显示转换状态（`✓ 已转换为 PDF`），点右侧「下载」单独获取；多个成果可点右上角「**全部下载(zip)**」打包。含图片的文件会自动打包为「文档 + 图片资源」。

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
