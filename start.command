#!/bin/bash
# 文件格式转换工具 —— macOS 双击启动脚本
# 双击本文件即可启动服务并自动打开浏览器

cd "$(dirname "$0")" || exit 1

# 首次运行若未安装依赖则自动安装
if [ ! -d ".venv" ]; then
  echo "首次运行，正在创建运行环境…"
  python3.12 -m venv .venv || { echo "创建虚拟环境失败，请确认已安装 python3.12"; read -r; exit 1; }
  .venv/bin/pip install -q -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
fi

# 延迟打开浏览器，等服务器起来
( sleep 1.8 && open "http://127.0.0.1:8000" ) &

echo "服务已启动：http://127.0.0.1:8000"
echo "关闭本窗口即可停止服务。"
exec .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
