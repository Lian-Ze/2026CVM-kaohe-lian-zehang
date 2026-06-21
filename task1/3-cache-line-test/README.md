# 考核题 1.3 —— AI 辅助编写 Cache Line 微基准测试

## 一、环境准备

### 1.1 测试环境

| 项目 | 信息 |
|------|------|
| 操作系统 | Ubuntu 22.04 LTS |
| 内核版本 | 7.0.0-22-generic |
| CPU 型号 | Intel(R) Core(TM) i9-14900HX |
| 虚拟化平台 | VMware Workstation Pro |
| 编译器 | gcc 11.4.0 |
| 性能工具 | `perf` 7.0.0 |

> **说明：** 本测试运行于 VMware 虚拟机环境。由于虚拟化层未透传 PMU 硬件计数器，`perf stat` 无法采集 `L1-dcache-load-misses` 和 `LLC-load-misses` 等硬件事件，输出中显示为 `<not supported>`。因此，本测试主要关注不同步长下的访存耗时变化，通过软件计时方式评估 Cache Line 边界对性能的影响。

---

### 1.2 安装必要工具

```bash
sudo apt update
sudo apt install -y gcc make
```

### 1.3 解决 perf 权限问题（可选）

```bash
sudo sysctl -w kernel.perf_event_paranoid=1
```

---

# 二、运行说明：编译与执行

## 2.1 源代码说明

源代码位于 `src/cache_line_test.c`，主要逻辑如下：

- 分配一个 **32MB** 大数组（`ARRAY_SIZE = 32 * 1024 * 1024`）
- 使用不同步长（1、2、4、8、16、32、64、128、256 Byte）遍历数组
- 每种步长循环 **100 次**（`ITERATIONS = 100`）
- 使用 `clock_gettime(CLOCK_MONOTONIC)` 进行高精度计时
- 每轮测试前使用 `memset()` 清空数组，避免 Cache 预热影响实验结果

---

## 2.2 编译程序

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/3-cache-line-test/src
gcc -O0 cache_line_test.c -o cache_line_test
```

> **说明：** `-O0` 关闭编译优化，防止编译器改变内存访问模式。

---

## 2.3 运行测试

### （1）获取全部步长性能数据

```bash
./cache_line_test > ../results/stride_results.csv
```

输出格式：

```
步长,平均访问耗时(ns)
```

### （2）采集 perf 数据（可选）

```bash
sudo perf stat -e L1-dcache-load-misses,LLC-load-misses -- ./cache_line_test 1 \
2>&1 | tee ../results/stride1_perf.txt

sudo perf stat -e L1-dcache-load-misses,LLC-load-misses -- ./cache_line_test 64 \
2>&1 | tee ../results/stride64_perf.txt
```

---

## 2.4 结果文件

```
results/
├── stride_results.csv
├── stride1_perf.txt
└── stride64_perf.txt
```

---

# 三、实验结果与拐点分析

## 3.1 原始数据

| 步长（Byte） | 平均访问耗时（ns） |
|--------------|------------------:|
| 1 | 1.376800 |
| 2 | 1.405900 |
| 4 | 1.376425 |
| 8 | 1.500386 |
| 16 | 1.972030 |
| 32 | 3.016301 |
| 64 | 5.244975 |
| 128 | 8.215648 |
| 256 | 7.361929 |

---

## 3.2 拐点分析

实验结果表明：

- **Stride = 1~8 Byte**：访问耗时稳定在 **1.4ns** 左右，说明大部分访问命中 Cache。
- **Stride = 16~32 Byte**：耗时开始明显增加，逐渐跨越 Cache Line。
- **Stride = 64 Byte**：耗时跃升至 **5.24ns**，成为整条曲线最明显的拐点。
- **Stride = 128 Byte**：继续上升至 **8.22ns**。
- **Stride = 256 Byte**：略有下降，可能受到硬件预取（Prefetch）机制和测试波动影响。

**结论：**

实验拐点出现在 **64 Byte**，与 x86_64 CPU 的 **Cache Line 大小（64 Byte）** 完全一致，验证了 Cache Line 对程序访存性能的重要影响。

---

## 3.3 曲线图绘制

将 `stride_results.csv` 导入 Excel 或 WPS 表格，绘制：

- 横轴：Stride（Byte）
- 纵轴：平均访问耗时（ns）

并标注 **Stride = 64 Byte** 为性能拐点。

---

# 四、AI 辅助编程记录

## 4.1 使用的 AI 工具

- DeepSeek（对话式 AI 编程助手）

通过自然语言描述需求，由 AI 生成代码并辅助调试。

---

## 4.2 AI 主要贡献

| 环节 | AI 辅助内容 |
|------|------------|
| 需求理解 | 梳理 Cache Line 原理与实验设计 |
| 代码生成 | 生成完整 C 程序框架 |
| 问题排查 | 协助解决编译、数组访问、计时等问题 |
| 结果分析 | 分析实验数据并解释性能拐点 |

> AI 对话记录保存在 `ai-chat-log/` 目录。

---

# 五、如何复现

## 5.1 完整步骤

进入源码目录：

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/3-cache-line-test/src
```

查看 gcc：

```bash
gcc --version
```

编译：

```bash
gcc -O0 cache_line_test.c -o cache_line_test
```

运行：

```bash
./cache_line_test > ../results/stride_results.csv
```

查看结果：

```bash
cat ../results/stride_results.csv
```

（可选）采集 perf：

```bash
sudo perf stat -e L1-dcache-load-misses,LLC-load-misses -- ./cache_line_test 1

sudo perf stat -e L1-dcache-load-misses,LLC-load-misses -- ./cache_line_test 64
```

最后将 `stride_results.csv` 导入 Excel/WPS 绘制折线图。

---

## 5.2 注意事项

- 数组大小建议 ≥16MB，本实验使用 32MB。
- 建议关闭后台程序，避免影响计时。
- 建议多次运行后取平均值。
- 使用 `-O0` 编译，避免编译优化影响测试结果。

---

# 六、文件清单

```
src/
└── cache_line_test.c

results/
├── stride_results.csv
├── stride1_perf.txt
├── stride64_perf.txt
└── cache_line_chart.png

ai-chat-log/
└── AI 对话记录
```