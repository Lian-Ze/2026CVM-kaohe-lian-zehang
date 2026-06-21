#!/usr/bin/env python3
import os
import time
import subprocess
import glob
from datetime import datetime
from flask import Flask, render_template_string, jsonify, send_file

app = Flask(__name__)
DATA_DIR = "/data"
FLAMEGRAPH_DIR = "/FlameGraph"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>CPU Profiler - 时间线</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f5f5f5; }
        h1 { color: #333; }
        .file-list { list-style: none; padding: 0; }
        .file-item {
            background: white; padding: 15px; margin: 10px 0; 
            border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            display: flex; justify-content: space-between; align-items: center;
        }
        .file-item .time { font-weight: bold; color: #333; }
        .file-item .size { color: #666; margin: 0 20px; }
        .btn {
            background: #007bff; color: white; border: none; padding: 8px 20px;
            border-radius: 4px; cursor: pointer; text-decoration: none;
        }
        .btn:hover { background: #0056b3; }
        .btn-danger { background: #dc3545; }
        .btn-danger:hover { background: #c82333; }
        .status { background: #28a745; color: white; padding: 10px; border-radius: 4px; margin: 20px 0; }
        .flame-img { max-width: 100%; border: 1px solid #ddd; margin-top: 20px; }
        .section { margin-top: 30px; }
    </style>
</head>
<body>
    <h1>🔥 CPU Profiler - 黑匣子数据</h1>
    <div class="status">✅ 采集器运行中 (每60秒轮转) | 数据保留: 24小时</div>
    
    <div class="section">
        <h2>📋 采集时间线</h2>
        <ul class="file-list">
            {% for file in files %}
            <li class="file-item">
                <span class="time">{{ file.time }}</span>
                <span class="size">{{ file.size }} MB</span>
                <div>
                    <a href="/view/{{ file.name }}" class="btn">🔥 生成火焰图</a>
                    <a href="/download/{{ file.name }}" class="btn" style="background:#6c757d;">下载</a>
                </div>
            </li>
            {% else %}
            <li>暂无数据，请等待采集完成...</li>
            {% endfor %}
        </ul>
    </div>

    {% if svg_data %}
    <div class="section">
        <h2>📊 火焰图: {{ current_file }}</h2>
        <div class="flame-img">
            {{ svg_data|safe }}
        </div>
    </div>
    {% endif %}
</body>
</html>
"""

@app.route('/')
def index():
    files = []
    for f in sorted(glob.glob(f"{DATA_DIR}/perf_*.data"), reverse=True):
        basename = os.path.basename(f)
        timestamp = basename.replace("perf_", "").replace(".data", "")
        # 格式化时间
        try:
            dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S")
            time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            time_str = timestamp
        size_mb = os.path.getsize(f) / (1024 * 1024)
        files.append({
            "name": basename,
            "time": time_str,
            "size": f"{size_mb:.2f}"
        })
    
    return render_template_string(HTML_TEMPLATE, files=files, svg_data=None, current_file=None)

@app.route('/view/<filename>')
def view_flamegraph(filename):
    # 查找对应的 .data 文件
    data_path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(data_path):
        return "文件不存在", 404
    
    # 生成火焰图
    svg_filename = filename.replace(".data", ".svg")
    svg_path = os.path.join(DATA_DIR, svg_filename)
    
    # 如果 SVG 已存在且不是太旧，直接复用
    if os.path.exists(svg_path):
        # 检查 SVG 是否比 data 旧
        if os.path.getmtime(svg_path) > os.path.getmtime(data_path):
            with open(svg_path, 'r') as f:
                svg_content = f.read()
            return render_template_string(HTML_TEMPLATE, 
                                         files=[],
                                         svg_data=svg_content,
                                         current_file=filename)
    
    # 重新生成
    try:
        # 1. perf script
        script_data = subprocess.check_output(
            ["perf", "script", "-i", data_path],
            stderr=subprocess.DEVNULL
        ).decode('utf-8')
        
        # 2. 写入临时文件
        temp_script = "/tmp/script.txt"
        with open(temp_script, 'w') as f:
            f.write(script_data)
        
        # 3. 调用 FlameGraph
        collapse = subprocess.Popen(
            [f"{FLAMEGRAPH_DIR}/stackcollapse-perf.pl", temp_script],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL
        )
        flame = subprocess.Popen(
            [f"{FLAMEGRAPH_DIR}/flamegraph.pl"],
            stdin=collapse.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL
        )
        collapse.stdout.close()
        svg_content, _ = flame.communicate()
        svg_content = svg_content.decode('utf-8')
        
        # 保存 SVG 到 data 目录
        with open(svg_path, 'w') as f:
            f.write(svg_content)
        
        # 重新加载首页并展示
        return render_template_string(HTML_TEMPLATE, 
                                     files=[],
                                     svg_data=svg_content,
                                     current_file=filename)
    
    except Exception as e:
        return f"生成火焰图失败: {e}", 500

@app.route('/download/<filename>')
def download_file(filename):
    filepath = os.path.join(DATA_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return "文件不存在", 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=False)
