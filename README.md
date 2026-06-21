# 2026 CVM 竞品微架构性能测评 —— 考核提交

**姓名**：练泽杭  
**GitHub 仓库**：https://github.com/Lian-Ze/2026CVM-kaohe-lian-zehang  
**提交日期**：2026 年 6 月 21 日  
**测试环境**：VMware Workstation Pro 虚拟机 / Ubuntu 22.04 LTS / Intel i9-14900HX

---

# 📋 题目完成情况概览

| 题目 | 完成情况 | 核心内容 |
|------|---------|----------|
| **Task1.1 —— 多场景微架构指标采集** | ✅ 完成 | 五类负载 perf stat 采集 + 五场景对比分析 + tracepoint 补充 |
| **Task1.2 —— 火焰图生成与热点分析** | ✅ 完成 | 矩阵乘法 + 随机访存火焰图生成与对比分析 |
| **Task1.3 —— Cache Line 微基准测试** | ✅ 完成 | AI 辅助 C 程序 + 步长 vs 耗时拐点分析 + stride=1 / 64 火焰图对比 |
| **Task2 —— 持续 CPU Profiling 工具** | ✅ 完成 | Docker 容器化 + Web 时间线 + 一键生成火焰图 + stress-ng 测试验证 |

---

# 环境信息

本考核所有测试均在以下环境完成：

| 项目 | 信息 |
|------|------|
| **操作系统** | Ubuntu 22.04 LTS |
| **内核版本** | 7.0.0-22-generic |
| **CPU 型号** | Intel(R) Core(TM) i9-14900HX |
| **虚拟化平台** | VMware Workstation Pro |
| **性能工具** | `perf` 7.0.0、`stress-ng` 0.15.06、`FlameGraph` |
| **编译器** | gcc 11.4.0 |

> **说明：** 测试运行于 VMware 虚拟机环境，硬件 PMU 未透传，因此部分 `perf` 硬件事件显示为 `<not supported>`，报告中已如实说明。

---

# 📂 仓库目录结构

```text
2026CVM-kaohe-lian-zehang/
│
├── README.md                         # 本文件（仓库总说明）
├── resume/
│   └── resume.pdf                    # 个人简历
│
├── task1/
│   ├── 1-perf-stat/                  # Task1.1 多场景微架构指标采集
│   │   ├── README.md                 # 运行说明
│   │   ├── results/                  # 5 个 perf stat 原始输出 + tracepoint 数据
│   │   └── report.pdf                # 五场景对比分析报告
│   │
│   ├── 2-flamegraph/                 # Task1.2 火焰图生成与热点分析
│   │   ├── README.md
│   │   ├── flamegraphs/
│   │   │   ├── matrixprod_flame.svg
│   │   │   └── rand_mem_flame.svg
│   │   └── report.pdf
│   │
│   └── 3-cache-line-test/            # Task1.3 Cache Line 微基准测试
│       ├── README.md
│       ├── src/
│       │   └── cache_line_test.c
│       ├── results/
│       │   ├── stride_results.csv
│       │   └── cache_line_chart.png
│       ├── flamegraphs/
│       │   ├── stride1_flame.svg
│       │   └── stride64_flame.svg
│       ├── report.pdf
│       └── ai-chat-log/
│           └── dialogue.md
│
└── task2/
    ├── README.md                     # 项目说明 + 快速启动 + 使用示例
    ├── report.pdf                    # 项目设计与实现报告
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

# 🚀 快速导航

## Task1.1 —— 多场景微架构指标采集

进入目录查看说明：

```bash
cd task1/1-perf-stat
cat README.md

# 或直接打开
report.pdf
```

---

## Task1.2 —— 火焰图生成与热点分析

```bash
cd task1/2-flamegraph
cat README.md

# 或直接打开
report.pdf
```

---

## Task1.3 —— Cache Line 微基准测试

```bash
cd task1/3-cache-line-test
cat README.md

# 或直接打开
report.pdf
```

---

## Task2 —— 持续 CPU Profiling 工具（选做）

```bash
cd task2
cat README.md

# 或直接打开
report.pdf
```

---

# 📊 核心结论摘要

## Task1.1 —— 多场景微架构指标采集

- 使用软件事件（`cpu-clock`、`task-clock`、`context-switches`、`page-faults` 等）替代硬件事件分析。
- 五种负载的 IPC、上下文切换、缺页中断等指标差异明显。
- tracepoint 补充分析显示随机访存负载 `kmem:kmalloc` 达 **720 万次**，内核态占比 **46.5%**。

---

## Task1.2 —— 火焰图生成与热点分析

- 矩阵乘法（计算密集型）火焰图呈尖塔状，热点集中在 `stress-ng-cpu`。
- 随机访存（内存密集型）火焰图出现 `x64_sys`、`sync_cancel` 等内核函数，热点更加分散。
- 验证了计算密集型与内存密集型负载具有不同的火焰图特征。

---

## Task1.3 —— Cache Line 微基准测试

- 成功验证 Cache Line（64 Byte）对数组遍历性能的影响。
- 性能拐点出现在 **stride = 64 Byte**。
- 每次访问耗时由 **3.02 ns** 上升至 **5.24 ns**，增幅约 **73%**。
- stride=1 与 stride=64 火焰图对比，缺页中断次数相差约 **7230 倍**。

---

## Task2 —— 持续 CPU Profiling 工具

- 实现 7×24 持续 CPU Profiling 四项核心功能：
  - 持续后台采集
  - 历史数据保留
  - 按时间回查
  - 一键生成火焰图
- Docker 容器化封装，实现一键部署。
- 使用 `stress-ng` 压力测试验证，成功捕获 `stress-ng-cpu` 热点函数。

---

# 📌 提交说明

本仓库包含考核要求的全部源码、实验数据、测试报告、火焰图、AI 辅助编程记录以及 Docker 项目。

所有实验均已按照要求完成，并提供了：

- 完整源码
- 原始测试数据
- 实验分析报告（PDF）
- README 使用说明
- AI 对话记录
- Docker 部署脚本（Task2）

评审老师可根据各 Task 目录中的 `README.md` 和 `report.pdf` 快速查看实验过程与测试结果。