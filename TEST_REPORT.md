# 文件格式转换工具 —— 整体测试报告

- 测试时间：2026-12-08
- 被测版本：当前工作区源码（`main` 分支，含 Web 部署改造）
- 测试环境：macOS + Python 3.12.12（项目 `.venv`）
- 结论速览：**功能测试 41/41 全部通过 ✅**；发现并修复 1 个真实下载 bug；另列出 2 项依赖卫生问题与若干代码风格项（均不影响功能）。

---

## 1. 测试范围与方法

不是只做"冒烟"，而是用**真实 fixture 文件**跑完整链路，并用对应库**打开每个产物验证内容**（确认文字/结构真的进去了，而不只是"没报错"）。

| 维度 | 覆盖内容 |
| --- | --- |
| 转换矩阵 | 5 种输入 × 5 种输出 = 25 项全组合（含同格式直拷） |
| 内容保真 | 每个产物用 python-docx / openpyxl / python-pptx / PyMuPDF 打开，断言含中文标记文本 |
| 图片保留 | DOCX/PDF → MD 提取图片；MD → DOCX/PPTX/PDF 嵌入图片；端到端 PDF→DOCX 图片保留 |
| 结构保真 | XLSX 多 sheet、PPTX 多页、PDF 多页、MD 多表格 |
| 边界异常 | 不支持扩展名、空文件、损坏文件、超大文件、批量多文件、批量 zip 下载、无效目标格式、同格式直拷 |
| 前端 | `app.js` 语法检查、首页与静态资源加载、API 端点一致性 |
| 代码质量 | ruff 静态检查、依赖完整性（import vs requirements）、打包启动器导入回归 |

> 说明：浏览器端到端（真实点击上传/转换/下载）因本会话浏览器环境未就绪（guest 不可用）未能执行，改用 `node --check` + `curl` 验证首页/静态资源/API 来替代覆盖。

---

## 2. 转换矩阵结果（5 × 5 = 25 项，全部通过）

每行输入 → 每列目标，标记为验证内容是否进入产物。

| 输入＼输出 | MD | DOCX | XLSX | PPTX | PDF |
| --- | :---: | :---: | :---: | :---: | :---: |
| **MD** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **DOCX** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **XLSX** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **PPTX** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **PDF** | ✅ | ✅ | ✅ | ✅ | ✅ |

- 中文内容在所有目标格式中均正确保留（PDF 输出经 PyMuPDF 反向提取文本验证，中文字体渲染正常）。
- 同格式直拷（如 md→md）验证为**字节级一致**（走直接拷贝短路，未经过转换）。

---

## 3. 边界与异常处理（7 项，全部通过）

| 用例 | 结果 | 说明 |
| --- | :---: | --- |
| 不支持扩展名 `.txt` | ✅ | 返回 `ok=false`，错误信息"不支持的文件类型：.txt" |
| 空文件（0 字节 `.md`） | ✅ | 正常处理，不崩溃 |
| 损坏文件（伪 `.pdf`） | ✅ | 异常被捕获，返回"转换失败：…"，不 500 |
| 批量 3 文件 → PDF | ✅ | 3 个结果全部成功，批量 zip 下载含 3 个条目 |
| 同格式 md→md 直拷 | ✅ | 输出与源文件字节完全一致 |
| 无效目标格式 `mp3` | ✅ | 返回 HTTP 400 |
| 超大文件（>上限） | ✅ | 置 `MAX_UPLOAD_MB=1` 时 2MB 文件被拒："文件过大（超过 1MB 上限），已跳过"；小文件正常通过 |

---

## 4. 图片保留（5 项，全部通过）

| 用例 | 结果 | 说明 |
| --- | :---: | --- |
| DOCX 含图 → MD | ✅ | 图片提取到 `assets/`，md 正确引用 `![图片](assets/...)`；含图时单文件下载自动打包为 zip |
| 端到端 PDF 含图 → DOCX | ✅ | 单次转换共享 `assets_dir`，图片经"提取→嵌入"完整保留（docx 含 `word/media/image1.png`） |
| MD 含图 → DOCX（直调） | ✅ | 图片正确嵌入 |
| MD 含图 → PPTX（直调） | ✅ | 幻灯片含图片形状 |
| MD 含图 → PDF（直调） | ✅ | PDF 含图片对象 |

> 设计提示（非 bug）：当前 UI 是**单文件上传**，Markdown 中引用的本地图片无法随上传带入，因此 `md → docx/pptx/pdf` 的图片重嵌入只在图片已位于同一 `assets_dir` 时生效——典型场景是 `pdf/docx → 目标` 这类**单次转换内**的图片往返（已验证通过）。若要支持"上传一个 md + 它的图片文件夹"，需扩展上传接口。

---

## 5. 结构保真（4 项，全部通过）

| 用例 | 结果 |
| --- | :---: |
| XLSX 双 sheet → MD 含两个 sheet 标题 | ✅ |
| PPTX 3 页 → MD 含 3 个页码小节 | ✅ |
| MD 双表格 → XLSX 生成 `正文`/`表1`/`表2` 三个 sheet | ✅ |
| 2 页 PDF → MD 含分页分隔线 `---` | ✅ |

---

## 6. 前端测试

| 检查项 | 结果 |
| --- | :---: |
| `app.js` 语法（`node --check`） | ✅ 通过 |
| 首页 `/` 加载 | ✅ HTTP 200 |
| `/static/app.js`、`/static/style.css` 加载 | ✅ 均 HTTP 200 |
| API 端点一致性 | ✅ 前端调用 `/api/convert`，下载链接由后端返回的 `download_url` 拼接，与后端路由一致 |
| 浏览器端到端真实操作 | ⚠️ 未执行（本会话浏览器环境不可用） |

---

## 7. 代码质量检查

### 7.1 ruff 静态检查：15 项，全部为风格类（不影响功能）

| 规则 | 数量 | 性质 |
| --- | --- | --- |
| S110 / S112（try/except pass/continue 未记日志） | 5 | 风格，异常被静默吞掉，建议至少 debug 日志 |
| I001（import 未排序） | 4 | 风格，`ruff check --fix` 可自动修 |
| B008（参数默认值里调用 `File`） | 1 | FastAPI 惯用法，可忽略 |
| FURB188 / PIE810 / PERF402 / SIM115 | 5 | 风格/微优化 |

> 8 个文件 `ruff format` 提示可重排（行长换行），属纯格式。是否执行格式化由你决定（不影响运行）。

### 7.2 依赖完整性核查（import vs requirements.txt）

| 发现 | 严重度 | 说明 |
| --- | :---: | --- |
| **`pillow`（PIL）未在 requirements 声明** | ⚠️ 中 | [md_to_pdf.py](file:///Users/zhangyichao/Desktop/文件格式转换工具/converters/md_to_pdf.py) 第 8 行 `from PIL import Image` 用到它；目前靠 `reportlab`/`python-pptx` 间接安装才正常，属于隐式依赖。在干净环境 `pip install -r requirements.txt` 后**大概率仍能装上**（传递依赖），但不稳定，建议显式声明 `pillow`。 |
| `markdown` 在 requirements 中**疑似未使用** | ℹ️ 低 | 全项目 grep 无任何 `import markdown` / `markdown_it`，Markdown 解析由自研的 [markdown_parser.py](file:///Users/zhangyichao/Desktop/文件格式转换工具/converters/markdown_parser.py) 正则完成。可移除以精简依赖（移除前建议再跑一次全量转换确认无回归）。 |

### 7.3 打包启动器回归

`import launcher` + `import app` 均正常，本次对 `app.py` 的修改未破坏打包入口。

---

## 8. 发现的问题与处理

### ✅ 已修复（1 个真实 bug，**未提交**）

**问题**：当上传文件的文件名（不含扩展名）正好是 `source` 时（如 `source.md`、`source.docx`），转换成功但下载返回 **HTTP 404**。

**根因**：[app.py](file:///Users/zhangyichao/Desktop/文件格式转换工具/app.py) 把上传的源文件保存为 `source.<ext>`，再用 `_out_files()` 以 `p.name.startswith("source.")` 排除源文件。若输出文件名也以 `source.` 开头（输入 stem 为 `source` 时必然如此），合法输出被误排除，导致"结果不存在"。

**修复**：源文件前缀由 `source.` 改为 `_input.`，与用户文件名命名空间隔离（[app.py](file:///Users/zhangyichao/Desktop/文件格式转换工具/app.py) 中 `_out_files` 与保存处同步修改）。修复后全矩阵（含 `source.*` 命名）下载正常。

> 该修复目前在工作区未提交，需要我提交并推到 GitHub 吗？

### ⚠️ 建议改进（未改，等你确认）

1. `requirements.txt` 显式增加 `pillow`（消除隐式依赖）。
2. 评估移除未使用的 `markdown` 依赖。
3. （可选）跑 `ruff check --fix` + `ruff format` 统一代码风格。
4. （可选）若要支持 Markdown 随附图片上传，扩展 `/api/convert` 接收多文件（md + 图片）。

---

## 9. 结论

- **功能完整性**：5×5 转换矩阵、批量、图片、结构、异常处理全部通过，核心能力可靠。
- **健壮性**：异常被捕获不崩溃，上传大小限制生效，中文 PDF 渲染正常。
- **需关注**：已修复 1 个下载 bug（待提交）；2 项依赖卫生问题建议处理；15 项 ruff 风格项可选清理。
- **未覆盖**：浏览器端到端点击操作（环境限制），建议在你本机浏览器手动走一遍"上传→选格式→转换→下载"确认 UI 交互手感。

测试产物（fixture 与各格式输出样本）保存在 `/tmp/conv_test/`，结构化结果见 `/tmp/conv_test/results.json`。
