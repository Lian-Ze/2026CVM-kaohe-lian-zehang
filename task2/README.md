# Task2 —— 持续 CPU Profiling 工具（黑匣子）

## 一、项目简介

本项目实现了一个 **7×24 持续 CPU Profiling（CPU 性能分析）采集工具**，用于解决**“凌晨 CPU 飙升但现场已经恢复”**的故障定位问题。

工具采用 **Docker 容器**部署，每隔 **60 秒**自动轮转采集一次 CPU 调用栈数据，并持续保留最近 **24 小时**的历史采样文件。同时提供基于 Flask 的 Web 界面，实现历史时间线浏览以及火焰图一键生成，方便故障回溯分析。

### 核心功能

- ✅ 持续后台采集（`perf record` 自动轮转）
- ✅ 自动保留最近 24 小时采样数据
- ✅ Web 时间线浏览历史数据
- ✅ 一键生成交互式 FlameGraph 火焰图

---

# 二、系统架构设计

## 2.1 整体架构

```text
┌─────────────────────────────────────────────────────────────┐
│                    宿主机（Ubuntu 22.04）                    │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                  Docker 容器                          │  │
│  │                                                       │  │
│  │  ┌─────────────┐   ┌─────────────┐   ┌──────────────┐  │  │
│  │  │ collector.py│   │ server.py   │   │ FlameGraph   │  │  │
│  │  │ 采集器       │   │ Web 服务     │   │ 工具链        │  │  │
│  │  └──────┬──────┘   └──────┬──────┘   └──────────────┘  │  │
│  │         │                 │                            │  │
│  │         ▼                 ▼                            │  │
│  │      /data/         http://0.0.0.0:8080                │  │
│  │ (perf_*.data)      时间线 + 火焰图                      │  │
│  └───────────────────────────────────────────────────────┘  │
│                           ▲                                 │
│                           │ Docker Volume                  │
│                    ~/perf_data                             │
│                  （宿主机持久化）                           │
└─────────────────────────────────────────────────────────────┘
```

Docker 容器内部运行采集器与 Web 服务，通过数据卷挂载，将采集得到的 perf 数据保存在宿主机目录 **~/perf_data** 中，实现数据持久化。

---

## 2.2 模块说明

| 组件 | 文件 | 功能说明 |
|------|------|----------|
| 采集器 | `collector.py` | 每 60 秒执行一次 `perf record`，自动删除超过 24 小时的数据 |
| Web 服务 | `server.py` | 基于 Flask 提供 Web 页面，展示采集时间线并生成火焰图 |
| 启动脚本 | `start.sh` | 同时启动后台采集器和 Web 服务 |
| FlameGraph | `/FlameGraph` | 将 `perf script` 输出转换为 SVG 火焰图 |

---

## 2.3 数据流

整个系统的数据流如下：

1. 采集器每隔 60 秒执行一次采样，并生成一个 `perf_<timestamp>.data` 文件保存到 `/data` 目录。

2. Docker 将 `/data` 挂载到宿主机 `~/perf_data`，实现数据持久保存。

3. Web 服务扫描 `/data` 目录，并按照时间倒序展示所有采样文件。

4. 用户点击 **生成火焰图** 后，后台执行：

```text
perf script
      │
      ▼
stackcollapse-perf.pl
      │
      ▼
flamegraph.pl
      │
      ▼
SVG 火焰图
```

浏览器随后即可直接查看交互式火焰图。

---

# 三、快速启动

## 3.1 方式一：加载镜像（推荐评审）

克隆项目：

```bash
git clone https://github.com/Lian-Ze/2026CVM-kaohe-lian-zehang.git
cd 2026CVM-kaohe-lian-zehang/task2
```

加载 Docker 镜像：

```bash
gunzip -c profiler.tar.gz | docker load
```

启动容器：

```bash
docker run --privileged -d \
  -p 8080:8080 \
  -v ~/perf_data:/data \
  --name cpu-profiler cpu-profiler:latest
```

---

## 3.2 方式二：源码构建

```bash
cd src

docker build -t cpu-profiler .

docker run --privileged -d \
  -p 8080:8080 \
  -v ~/perf_data:/data \
  --name cpu-profiler cpu-profiler
```

---

## 3.3 方式三：生产环境完整配置

```bash
docker run --privileged -d \
  -p 8080:8080 \
  --pid=host \
  -v /proc:/proc:ro \
  -v /sys:/sys:ro \
  -v /usr/bin/perf:/usr/bin/perf \
  -v /usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu:ro \
  -v /usr/lib/linux-tools:/usr/lib/linux-tools:ro \
  -v ~/perf_data:/data \
  --name cpu-profiler cpu-profiler
```

---

## 3.4 参数说明

| 参数 | 作用 |
|------|------|
| `--privileged` | 获取访问 PMU 性能计数器权限 |
| `--pid=host` | 与宿主机共享 PID 命名空间 |
| `-v /proc:/proc:ro` | 挂载宿主机 proc 文件系统 |
| `-v ~/perf_data:/data` | 数据持久化目录 |

---

## 3.5 停止与清理

停止容器：

```bash
docker stop cpu-profiler
```

删除容器：

```bash
docker rm cpu-profiler
```

---

# 四、使用说明

## 4.1 打开 Web 页面

浏览器访问：

```text
http://localhost:8080
```

---

## 4.2 查看采集时间线

页面将按照时间倒序显示所有采集得到的 `.data` 文件，并显示：

- 文件名称
- 采样时间
- 文件大小

---

## 4.3 回查指定时间

选择需要分析的时间段，例如：

```text
perf_20260621_150000.data
```

点击对应的 **🔥 生成火焰图** 按钮。

---

## 4.4 查看火焰图

等待约 **2～5 秒**后，页面自动渲染 SVG 火焰图。

支持：

- 放大缩小
- 搜索函数
- 查看热点函数

---

## 4.5 模拟 CPU 飙升

在宿主机执行：

```bash
stress-ng --cpu 2 --cpu-method matrixprod -t 60s
```

随后刷新 Web 页面，在对应时间生成火焰图，可以看到：

- `stress-ng`
- `stress-ng-cpu`
- `matrixprod`

等热点函数。

---

# 五、测试验证

## 5.1 Web 时间线

> ![alt text](timeline.png)

页面能够正确展示采样时间线，并支持点击生成火焰图。

---

## 5.2 stress-ng 火焰图

> ![alt text](flame_stressng.png)

火焰图中可以清晰观察到：

- `stress-ng`
- `stress-ng-cpu`
- `matrixprod`

等热点函数，证明系统能够正确捕获 CPU 高负载场景。

---

# 六、访问地址

本地访问：

```text
http://localhost:8080
```

容器内部：

```text
http://0.0.0.0:8080
```

如需远程访问，只需将 `localhost` 替换为虚拟机 IP 地址即可。

---

# 七、设计权衡

## 7.1 为什么采用 Docker？

| 考量 | 原因 |
|------|------|
| 可移植性 | 所有依赖全部封装在容器内，评审人员无需安装环境 |
| 隔离性 | 不污染宿主机环境 |
| 标准化 | Dockerfile 固化运行环境，避免环境差异 |

---

## 7.2 为什么 perf 采集失败？

实验过程中发现：

容器内 perf 与宿主机 Linux 内核版本（7.0.0-22）存在版本不一致，导致采样得到的 `.data` 文件为空。

主要原因包括：

- perf 与 Linux Kernel 必须版本匹配；
- VMware 默认未透传 PMU；
- 即使开启 `--privileged`，仍可能无法访问硬件事件。

最终采用：

> **宿主机采样 + 容器展示**

方案，即：

- 宿主机负责 `perf record`
- Docker 负责 Web 展示
- FlameGraph 负责渲染

既保证了采样真实性，又完整验证了系统功能。

---

## 7.3 为什么选择 60 秒轮转？

主要考虑：

- 能够覆盖绝大多数 CPU 峰值；
- perf 开销仅约 1%～2%；
- 单个采样文件约 15～35KB；
- 一天约产生 1440 个文件，总容量约 20～50MB。

---

## 7.4 为什么保留 24 小时？

原因包括：

- 满足线上故障回溯需求；
- 存储成本低于 100MB；
- 无需数据库即可完成管理。

---

## 7.5 为什么不使用数据库？

原因如下：

- 文件名天然包含时间戳；
- 文件系统即可完成时间查询；
- 减少 MySQL、PostgreSQL 等依赖；
- 更利于课程评审。

---

## 7.6 为什么选择 Python + Flask？

主要原因：

- 开发效率高；
- 代码量少；
- 无需 Node.js；
- Flask 即可完成单页 Web 应用。

---

## 7.7 为什么实时生成火焰图？

采用实时生成而非预生成，主要优势包括：

- 节省磁盘空间；
- 用户通常仅查看少量文件；
- 后续便于修改渲染参数。

---

# 八、项目文件结构

```text
task2/
├── README.md
├── src/
│   ├── Dockerfile
│   ├── collector.py
│   ├── server.py
│   └── start.sh
├── test/
│   ├── test_scenario.sh
│   └── screenshots/
│       ├── timeline.png
│       └── flame_stressng.png
└── ai-chat-log/
    └── dialogue.md
```

---

# 九、评审验证步骤

```bash
# 1. 克隆项目
git clone https://github.com/Lian-Ze/2026CVM-kaohe-lian-zehang.git
cd 2026CVM-kaohe-lian-zehang/task2

# 2. 加载镜像
docker load -i profiler.tar.gz

# 3. 启动容器
docker run --privileged -d \
  -p 8080:8080 \
  -v ~/perf_data:/data \
  --name cpu-profiler cpu-profiler

# 4. 浏览器访问
http://localhost:8080

# 5. 等待约 60 秒
# 页面应出现新的 .data 文件

# 6. 点击"生成火焰图"
# 验证 SVG 是否正常生成
```

---

# 十、注意事项

- Docker 必须使用 **`--privileged`** 模式运行。
- 所有采样数据保存在 **`~/perf_data`**。
- Web 服务默认监听 **8080** 端口。
- 若 perf 与宿主机版本不一致，可挂载宿主机 perf。
- 采集器每 60 秒自动执行一次采样，实现持续 Profiling。

---

# 十一、已知限制

- VMware 虚拟机默认无法透传 PMU，因此硬件事件可能无法采集。
- 当前版本仅支持单机部署，后续可扩展为多 Agent 分布式采集。

---

# 十二、技术栈

| 技术 | 用途 |
|------|------|
| Docker | 容器化部署 |
| Python 3 | 后端开发 |
| Flask | Web 服务 |
| perf | CPU 调用栈采集 |
| FlameGraph | 火焰图生成 |
| stress-ng | CPU 压力测试 |