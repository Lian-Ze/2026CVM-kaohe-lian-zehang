# 考核题 1.2 — 火焰图生成与热点分析

## 一、环境准备

### 1.1 测试环境

| 项目     | 信息                                            |
| ------ | --------------------------------------------- |
| 操作系统   | Ubuntu 22.04 LTS                              |
| 内核版本   | 7.0.0-22-generic                              |
| CPU 型号 | Intel(R) Core(TM) i9-14900HX                  |
| 虚拟化平台  | VMware Workstation Pro                        |
| 性能工具   | `perf` 7.0.0、`stress-ng` 0.15.06、`FlameGraph` |

> **说明：** 本测试运行于 VMware 虚拟机环境。`perf record` 可正常采集 CPU 调用栈样本，用于生成火焰图。火焰图的生成依赖于 `FlameGraph` 工具链。

---

### 1.2 安装必要工具

```bash
sudo apt update
sudo apt install -y stress-ng linux-tools-common linux-tools-$(uname -r) git make
```

### 1.3 解决 perf 权限问题

```bash
sudo sysctl -w kernel.perf_event_paranoid=1
```

### 1.4 安装 FlameGraph 工具

```bash
cd ~
git clone https://github.com/brendangregg/FlameGraph.git
```

#### 备选方案

如果 `git clone` 因网络问题失败，可手动下载 ZIP 包并解压。

浏览器打开：

```text
https://github.com/brendangregg/FlameGraph/archive/refs/heads/master.zip
```

下载完成后执行：

```bash
cd ~/下载
unzip master.zip
mv FlameGraph-master ~/FlameGraph
```

验证安装是否成功：

```bash
ls ~/FlameGraph
```

应能看到：

* `flamegraph.pl`
* `stackcollapse-perf.pl`

等脚本文件。

---

# 二、运行说明：perf record + FlameGraph 生成步骤

火焰图生成共分三步：

1. **perf record**：采集 CPU 调用栈样本（运行 30 秒）
2. **perf script**：将二进制 `perf.data` 导出为文本格式
3. **FlameGraph**：折叠调用栈并生成 SVG 火焰图

---

## 2.1 生成矩阵乘法火焰图（计算密集型）

进入工作目录：

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/2-flamegraph
```

### 步骤1：采集性能数据

```bash
sudo perf record -F 99 -g -- stress-ng --cpu 1 --cpu-method matrixprod -t 30s
```

> `-F 99` 表示采样频率为 99Hz，`-g` 表示记录调用栈。

### 步骤2：导出采样数据

```bash
sudo perf script > matrixprod.data
```

### 步骤3：生成 SVG 火焰图

```bash
~/FlameGraph/stackcollapse-perf.pl matrixprod.data | \
~/FlameGraph/flamegraph.pl > flamegraphs/matrixprod_flame.svg
```

---

## 2.2 生成随机访存火焰图（内存密集型）

### 步骤1：采集性能数据

```bash
sudo perf record -F 99 -g -- stress-ng --vm 1 --vm-bytes 512M --vm-method rand-set -t 30s
```

如果 `rand-set` 不支持，可替换为：

* `randread`
* `readword`

### 步骤2：导出采样数据

```bash
sudo perf script > rand_set.data
```

### 步骤3：生成 SVG 火焰图

```bash
~/FlameGraph/stackcollapse-perf.pl rand_set.data | \
~/FlameGraph/flamegraph.pl > flamegraphs/rand_mem_flame.svg
```

---

## 2.3 采集结果文件

```text
flamegraphs/
├── matrixprod_flame.svg    # 矩阵乘法火焰图（计算密集型）
└── rand_mem_flame.svg      # 随机访存火焰图（内存密集型）
```

---

# 三、火焰图分析

## 3.1 矩阵乘法火焰图（计算密集型）

| 特征    | 观察结果                          |
| ----- | ----------------------------- |
| 形态    | 呈尖塔状，宽度集中在少数函数栈上              |
| 热点函数  | 主要集中在 `stress-ng-cpu` 及相关计算函数 |
| 内核态占比 | 较低，CPU 大部分时间运行在用户态执行计算        |

**分析：**

计算密集型负载的热点集中在用户态计算函数上，调用栈深度较浅，火焰图呈"尖塔"形态，说明 CPU 时间主要消耗在少数热点函数中。

---

## 3.2 随机访存火焰图（内存密集型）

| 特征    | 观察结果                             |
| ----- | -------------------------------- |
| 形态    | 分布较宽，出现多个分支                      |
| 系统调用  | 出现 `x64_sys`、`sync_cancel` 等内核函数 |
| 内核态占比 | 较高，频繁陷入内核处理缺页中断                  |

**分析：**

随机访存负载频繁触发缺页中断和内存分配，导致 CPU 频繁陷入内核态，火焰图中出现较多系统调用函数栈，热点较为分散，符合内存密集型负载特征。

---

## 3.3 两种负载对比

| 对比维度   | 矩阵乘法（计算密集型）           | 随机访存（内存密集型） |
| ------ | --------------------- | ----------- |
| 火焰图形态  | 尖塔状，热点集中              | 扁平分散，热点不集中  |
| 主要耗时函数 | `stress-ng-cpu` 等计算函数 | 系统调用、内核函数   |
| 内核态占比  | 低                     | 高           |
| CPU 瓶颈 | 计算单元                  | 内存访问延迟      |

---

# 四、如何复现

## 4.1 完整复现步骤

进入目录：

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/2-flamegraph
```

确认工具已安装：

* `perf`
* `stress-ng`
* `FlameGraph`（安装于 `~/FlameGraph`）

分别执行：

* 矩阵乘法火焰图生成（三条命令）
* 随机访存火焰图生成（三条命令）

查看生成结果：

```bash
ls -l flamegraphs/
```

浏览器双击 `.svg` 文件即可查看交互式火焰图。

---

## 4.2 替代方法说明

如果 `rand-set` 不被支持：

```bash
stress-ng --vm-method list
```

可选择：

* `randread`
* `readword`

作为替代。

如果 `git clone` 无法下载 FlameGraph，可使用 ZIP 包方式安装（见 1.4）。

---

# 五、注意事项

* `perf record` 需要使用 `sudo` 执行。
* 采集前执行：

```bash
sudo sysctl -w kernel.perf_event_paranoid=1
```

* 生成的 `.svg` 文件可使用 Firefox、Chrome 等浏览器打开，支持缩放和搜索。
* 本实验运行于 VMware 虚拟机环境，火焰图主要用于分析用户态与内核态函数分布特征。
* 所有火焰图文件均保存在 `flamegraphs/` 目录，可直接用于实验报告撰写。
