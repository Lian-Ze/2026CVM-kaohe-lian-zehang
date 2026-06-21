FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# 安装基础工具
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    linux-tools-common \
    git \
    curl \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python Flask
RUN pip3 install flask

# 复制提前下载的 FlameGraph zip 并解压（注意文件名）
COPY FlameGraph-master.zip /tmp/
RUN unzip /tmp/FlameGraph-master.zip -d / && \
    mv /FlameGraph-master /FlameGraph && \
    rm /tmp/FlameGraph-master.zip

# 创建数据目录
RUN mkdir -p /data

# 复制代码文件
COPY collector.py /collector.py
COPY server.py /server.py
COPY start.sh /start.sh
RUN chmod +x /start.sh

WORKDIR /

EXPOSE 8080

CMD ["/start.sh"]
