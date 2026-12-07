# 文件格式转换工具 —— Web 版容器镜像
# 用于 HuggingFace Spaces（Docker SDK）部署，容器需监听 7860 端口
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CONVERTER_OUTPUT_DIR=/data/outputs \
    CONVERTER_STATIC_DIR=/app/static \
    MAX_UPLOAD_MB=50 \
    RESULT_TTL_HOURS=2

# 中文字体（md->pdf 必须，否则中文显示为方块）+ PyMuPDF / Pillow 运行时系统库
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-noto-cjk \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -f

WORKDIR /app

# 先装依赖，利用 Docker 层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /data/outputs

EXPOSE 7860

# 单 worker：转换为 CPU/内存密集型，串行处理避免并发撑爆免费容器内存
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
