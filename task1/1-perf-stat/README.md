# 考核题 1.1 — 多场景微架构指标采集

## 一、环境准备

### 1.1 测试环境

| 项目 | 信息 |
|------|------|
| 操作系统 | Ubuntu 22.04 LTS |
| 内核版本 | 7.0.0-22-generic |
| CPU 型号 | Intel(R) Core(TM) i9-14900HX |
| 虚拟化平台 | VMware Workstation Pro |
| 性能工具 | `perf`、`stress-ng`、`FlameGraph` |

> **说明：** 本测试运行于 VMware 虚拟机，硬件 PMU 未透传，`perf` 无法采集硬件事件（如 `cache-misses`、`TLB-misses`），输出中显示为 `<not supported>`。因此，本实验主要使用软件事件（`cpu-clock`、`task-clock`、`context-switches`、`page-faults`、`cycles`、`instructions` 等）以及 tracepoint 事件进行分析。

---

### 1.2 安装必要工具

```bash
sudo apt update
sudo apt install -y stress-ng linux-tools-common linux-tools-$(uname -r) gcc git make
```

---

### 1.3 解决 perf 权限问题

```bash
sudo sysctl -w kernel.perf_event_paranoid=1
```

---

### 1.4 确认 stress-ng 支持的方法

查看 CPU 方法：

```bash
stress-ng --cpu-method list
```

查看 VM 方法：

```bash
stress-ng --vm-method list
```

本实验确认支持如下五种负载：

| 序号 | 负载类型 | 方法名 |
|------|----------|---------|
| ① | 整数运算 | `int64` |
| ② | 矩阵浮点 | `matrixprod` |
| ③ | 连续访存 | `read64` |
| ④ | 随机访存 | `rand-set` |
| ⑤ | 分支密集型 | `queens` |

---

# 二、perf stat 数据采集

## 2.1 采集说明

所有测试均使用 `perf stat` 采集软件事件：

- cpu-clock
- task-clock
- context-switches
- cpu-migrations
- page-faults
- cycles
- instructions

并使用 `tee` 同时保存输出到 `results/` 目录。

---

## 2.2 五类负载采集命令

### （1）整数运算（int64）

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/1-perf-stat

sudo perf stat -e cpu-clock,task-clock,context-switches,cpu-migrations,page-faults,cycles,instructions \
-- stress-ng --cpu 1 --cpu-method int64 -t 30s \
2>&1 | tee results/int64.txt
```

---

### （2）矩阵浮点（matrixprod）

```bash
sudo perf stat -e cpu-clock,task-clock,context-switches,cpu-migrations,page-faults,cycles,instructions \
-- stress-ng --cpu 1 --cpu-method matrixprod -t 30s \
2>&1 | tee results/matrixprod.txt
```

---

### （3）连续访存（read64）

```bash
sudo perf stat -e cpu-clock,task-clock,context-switches,cpu-migrations,page-faults,cycles,instructions \
-- stress-ng --vm 1 --vm-bytes 1G --vm-method read64 --vm-keep -t 30s \
2>&1 | tee results/read64.txt
```

---

### （4）随机访存（rand-set）

```bash
sudo perf stat -e cpu-clock,task-clock,context-switches,cpu-migrations,page-faults,cycles,instructions \
-- stress-ng --vm 1 --vm-bytes 512M --vm-method rand-set -t 30s \
2>&1 | tee results/rand-set.txt
```

---

### （5）分支密集型（queens）

```bash
sudo perf stat -e cpu-clock,task-clock,context-switches,cpu-migrations,page-faults,cycles,instructions \
-- stress-ng --cpu 1 --cpu-method queens -t 30s \
2>&1 | tee results/queens.txt
```

---

## 2.3 生成结果文件

完成测试后，`results/` 目录应包含：

```text
results/
├── int64.txt
├── matrixprod.txt
├── read64.txt
├── rand-set.txt
├── queens.txt
└── rand-set-tracepoint.txt
```

---

# 三、使用 Tracepoint 补充分析

由于 VMware 虚拟机无法采集硬件 PMU 事件，因此进一步采用 Linux Tracepoint 事件分析随机访存行为。

---

## 3.1 采集命令

```bash
sudo perf stat \
-e syscalls:sys_enter_mmap,syscalls:sys_enter_brk,sched:sched_switch,kmem:kmalloc \
-- stress-ng --vm 1 --vm-bytes 512M --vm-method rand-set -t 30s \
2>&1 | tee results/rand-set-tracepoint.txt
```

---

## 3.2 原始采集结果

```text
Performance counter stats for 'stress-ng --vm 1 --vm-bytes 512M --vm-method rand-set -t 30s':

               187      syscalls:sys_enter_mmap
                 3      syscalls:sys_enter_brk
               725      sched:sched_switch
         7,209,724      kmem:kmalloc

      30.158713966 seconds time elapsed

      16.062394000 seconds user
      14.017170000 seconds sys
```

---

## 3.3 结果摘要

| Tracepoint 事件 | 数量 | 含义 |
|-----------------|------|------|
| syscalls:sys_enter_mmap | 187 | 内存映射系统调用 |
| syscalls:sys_enter_brk | 3 | 堆空间调整系统调用 |
| sched:sched_switch | 725 | CPU 调度切换次数 |
| kmem:kmalloc | 7,209,724 | 内核动态内存分配次数 |

---

## 3.4 结果分析

通过 Tracepoint 数据可以观察到：

- `kmem:kmalloc` 共发生 **7,209,724 次**，说明随机访存负载触发了大量内核内存分配操作。
- `sched:sched_switch` 共发生 **725 次**，平均约 **24 次/秒**，说明调度较为频繁。
- 用户态运行时间为 **16.06 秒**，内核态运行时间为 **14.02 秒**，内核态约占总运行时间 **46.5%**。
- 相比计算密集型负载，随机访存负载更多时间消耗在内核内存管理，符合随机访存程序的典型特点。

---

# 四、实验复现

## 4.1 复现步骤

进入实验目录：

```bash
cd ~/2026CVM-kaohe-lian-zehang/task1/1-perf-stat
```

确认工具安装完成：

参考 **第一章 环境准备**。

依次执行：

- int64
- matrixprod
- read64
- rand-set
- queens

五条采集命令，每条运行约 **30 秒**。

如需补充分析，再执行 Tracepoint 命令。

最后查看结果：

```bash
ls -l results/
```

---

## 4.2 替代方法说明

若当前版本 `stress-ng` 不支持 `read64` 或 `rand-set` 方法，可执行：

```bash
stress-ng --vm-method list
```

查看支持的方法，并使用功能相近的方法替代，例如：

- `readword` 替代 `read64`
- `randread` 替代 `rand-set`

同时在实验报告中注明替换情况。

---

# 五、注意事项

- 所有 `perf stat` 命令均需使用 `sudo` 执行。
- 每项测试持续约 **30 秒**，请耐心等待测试完成。
- 若某条命令执行失败，请检查 `stress-ng` 是否支持对应方法。
- VMware 虚拟机无法透传硬件 PMU，因此硬件事件会显示为 `<not supported>`，属于正常现象。
- 本实验采用软件事件与 Tracepoint 事件进行分析，符合虚拟化环境下的性能分析方法。
- 所有采集结果均保存在 `results/` 目录，可直接用于实验报告撰写。