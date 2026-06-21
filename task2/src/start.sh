#!/bin/bash
echo "🚀 启动 CPU Profiler..."
echo "📂 数据目录: /data"
echo "🔥 火焰图工具: /FlameGraph"

# 后台启动采集器
python3 /collector.py &

# 前台启动 Web 服务器
python3 /server.py
