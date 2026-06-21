#!/usr/bin/env python3
import subprocess
import time
import os
import threading
import signal
import sys

# 配置
DATA_DIR = "/data"  # 容器内数据存储路径（挂载卷）
INTERVAL = 60  # 每次采集持续时间（秒）
SAMPLE_FREQ = 99  # perf 采样频率

class Profiler:
    def __init__(self):
        self.running = True
        self.process = None
        self.data_dir = DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)

    def collect_once(self):
        """执行一次 perf record 采集"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_file = f"{self.data_dir}/perf_{timestamp}.data"
        
        cmd = [
            "perf", "record",
            "-F", str(SAMPLE_FREQ),
            "-g",
            "-o", output_file,
            "--", "sleep", str(INTERVAL)
        ]
        
        print(f"[{timestamp}] 开始采集 -> {output_file}")
        try:
            self.process = subprocess.Popen(cmd)
            self.process.wait()
            print(f"[{timestamp}] 采集完成")
        except Exception as e:
            print(f"采集失败: {e}")
        finally:
            self.process = None

    def cleanup_old_files(self):
        """删除 24 小时前的采集文件"""
        now = time.time()
        for f in os.listdir(self.data_dir):
            if f.endswith(".data"):
                filepath = os.path.join(self.data_dir, f)
                if os.path.getmtime(filepath) < now - 24 * 3600:
                    os.remove(filepath)
                    print(f"删除过期文件: {f}")

    def run(self):
        """主循环"""
        while self.running:
            self.collect_once()
            self.cleanup_old_files()
            if not self.running:
                break

    def stop(self):
        self.running = False
        if self.process:
            self.process.terminate()

if __name__ == "__main__":
    profiler = Profiler()
    
    def signal_handler(sig, frame):
        print("收到停止信号，正在退出...")
        profiler.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    profiler.run()
