#!/bin/bash
echo "=== CPU Profiler 测试验证 ==="
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "模拟 CPU 飙升 60 秒..."
stress-ng --cpu 2 --cpu-method matrixprod -t 60s
echo "结束时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "请访问 http://localhost:8080 查看对应时间段的数据文件"
