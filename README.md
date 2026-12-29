# ADS-RF-2GHz-BFG505-Amplifier

基于 **Keysight ADS 2020** 设计的 **2.0 GHz 两级 BFG505 微带射频放大器**（1 mm FR4 基板），包含 **AEL 自动建图脚本**（44 个器件、0 未连线引脚）、网表参考文件及 **Python 自动化优化/解析/绘图脚本**。

---

## 设计指标与仿真结果对比（1 ~ 3 GHz）

基板参数：`FR4`，介质厚度 $H = 1\text{ mm}$，$\varepsilon_r = 4.4$，$\tan\delta = 0.02$，铜厚 $T = 0.035\text{ mm}$；50 Ω 微带线宽 `W = 1.9 mm`，供电 `8 V`，器件 `BFG505 (SOT143R)` 四端模型。

| 性能指标 | 设计目标 | `amp_v2_final`（均衡/驻波优） | `amp_v3_final`（低噪声优） |
| :--- | :---: | :---: | :---: |
| **中心增益 `S21 @ 2 GHz`** | ≥ 12 dB | **`13.21 dB`** ✅ | **`14.38 dB`** ✅ |
| **全带增益范围 (1~3 GHz)** | — | `11.79 ~ 14.46 dB` | `11.51 ~ 18.48 dB` |
| **带内平坦度 (1~3 GHz)** | ±2 dB | **`±1.33 dB`** ✅ | `±3.49 dB` |
| **输入驻波 `Max VSWR1`** | ≤ 2.0 | **`1.78`** (`S11 ≤ -11.06 dB`) ✅ | **`1.42`** (`S11 ≤ -15.22 dB`) ✅ |
| **输出驻波 `Max VSWR2`** | ≤ 2.0 | **`1.80`** (`S22 ≤ -10.88 dB`) ✅ | `2.16` (`S22 ≤ -8.73 dB`) |
| **噪声系数 `NF @ 2 GHz`** | 尽量低 | `5.36 dB` | **`4.01 dB`** |
| **稳定因子 `Min K`** | > 1 | **`18.11`（无条件稳定）** ✅ | **`22.70`（无条件稳定）** ✅ |

---

## S 参数、驻波比、噪声系数与稳定性仿真曲线

![2 GHz BFG505 Amplifier Simulation Summary](docs/images/rf_sparam_vswr_summary.png)

> 注：以上曲线由 `scripts/plot_sparam.py` 直接调用 ADS `dsdump.exe` 解析 `amp_v2_final.ds` 与 `amp_v3_final.ds` 生成。

---

## 目录结构

```text
ADS-RF-2GHz-BFG505-Amplifier/
├── ael/
│   └── draw_amp2g.ael          # ADS 2020 两级放大器自动建图与连线检查 AEL 脚本
├── netlist/
│   ├── amp_v2_final.net        # 均衡/驻波达标版两级网表
│   └── amp_v3_final.net        # 低噪声优化版两级网表
├── scripts/
│   ├── sim_runner.py           # 调用 hpeesofsim 自动化批处理仿真脚本
│   ├── optimize_2stage_v2.py   # 两级微带匹配与反馈网络参数寻优脚本
│   ├── parse_ds.py             # 调用 dsdump 解析 ADS .ds 数据集并打印指标汇总
│   └── plot_sparam.py          # 一键绘制 S 参数/VSWR/NF/K 对比汇总图
└── docs/images/
    └── rf_sparam_vswr_summary.png
```

---

## ADS AEL 自动化建图与复现步骤

1. **挂载器件库**：在 ADS 2020 主窗口 `File > Manage Libraries...` 添加 `RF_Transistors_vendor_kit/lib.defs`（确保 `BFG505` 可用）。
2. **新建空白原理图** `amp2g` 并保持在前台，切回 **ADS 主窗口** 打开 `Tools > Command Line...`，执行：
   ```text
   load("ael/draw_amp2g.ael", "SimCmd");
   ```
   脚本自动放置 44 个元件并完成全部连线，日志输出 `verify: 0 unwired pin(s)`。
3. **Python 解析与绘图**（本地有 ADS 仿真生成的 `.ds` 文件时）：
   ```bash
   python scripts/parse_ds.py path/to/amp_v2_final.ds
   python scripts/plot_sparam.py path/to/amp_v2_final.ds path/to/amp_v3_final.ds
   ```
