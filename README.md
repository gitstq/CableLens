<div align="center">

# 🔌 CableLens

**Cross-Platform USB-C Cable Intelligence Detection Tool**
**跨平台 USB-C 线缆能力智能检测工具**

[简体中文](#-项目介绍) | [繁體中文](#-繁體中文) | [English](#english)

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey.svg)]()
[![Zero Deps](https://img.shields.io/badge/Dependencies-Zero-success.svg)]()

<p>
  <b>CableLens</b> 是一款轻量级跨平台 USB-C 线缆能力智能检测工具，零核心依赖，纯 Python 标准库实现。支持 macOS、Linux、Windows 三大平台，自动识别 USB-C 线缆的数据传输速度、供电能力、替代模式等关键参数，并给出智能质量评分与使用建议。
</p>

</div>

---

## 🎉 项目介绍

### 痛点背景

USB-C 接口虽然统一了物理形态，但不同线缆的能力差异巨大——有的只支持 USB 2.0 充电，有的却能同时传输 40Gbps 数据 + 100W 供电 + DisplayPort 视频输出。用户经常困惑：

> ❓ "为什么我的 USB-C 线充电这么慢？"
> ❓ "这根线支持外接显示器吗？"
> ❓ "这根线是 USB 3.0 还是 USB 2.0？"

**CableLens** 就是为了解决这些困惑而生的。

### 核心价值

- 🔍 **一键检测**：自动识别所有已连接 USB 设备的完整能力参数
- 📊 **智能评分**：基于速度、供电、多功能性三维度给出 0-100 质量评分
- 🖥️ **跨平台**：原生支持 macOS、Linux、Windows，一套代码三种平台
- 📤 **多格式导出**：支持表格、JSON、CSV 三种输出格式
- ⏱️ **实时监控**：Watch 模式持续追踪设备变化
- 🚀 **零依赖**：纯 Python 标准库实现，无需安装任何第三方包

### 自研差异化亮点

与同类工具（如 WhatCable）相比，CableLens 的独特优势：

| 特性 | CableLens | WhatCable | 其他工具 |
|:---|:---:|:---:|:---:|
| 跨平台支持 | ✅ macOS/Linux/Windows | ❌ 仅 macOS | ❓ 部分 |
| CLI 工具 | ✅ 终端原生 | ❌ GUI 菜单栏 | ❓ 部分 |
| 质量评分系统 | ✅ 三维度智能评分 | ❌ 无 | ❌ 简单 |
| JSON/CSV 导出 | ✅ 结构化数据 | ❌ 无 | ❓ 部分 |
| 实时监控模式 | ✅ Watch 模式 | ❌ 无 | ❌ 无 |
| 零外部依赖 | ✅ 纯标准库 | ❌ Swift/SwiftUI | ❓ 依赖多 |
| 开源协议 | ✅ MIT | ✅ MIT | ❓ 不一 |

### 灵感来源

灵感来自 GitHub Trending 上的 [WhatCable](https://github.com/darrylmorley/whatcable) 项目（macOS USB-C 线缆检测工具），CableLens 在其解决的核心痛点基础上，通过独立自研实现了跨平台支持、CLI 优先、智能评分等差异化功能。

---

## ✨ 核心特性

### 🔍 智能检测
- **自动识别** USB / USB-C / Thunderbolt 设备类型
- **速度检测**：USB 2.0 → USB 3.2 Gen 2 → USB4 → Thunderbolt 5
- **供电分析**：BC 1.2 → PD 2.0 → PD 3.0 → PD 3.1 EPR (240W)
- **替代模式**：DisplayPort、HDMI、MHL、Thunderbolt 等
- **角色识别**：Host/Device (DFP/UFP)、Source/Sink 双角色支持

### 📊 质量评分系统
- **速度维度** (0-35分)：数据传输带宽能力
- **供电维度** (0-30分)：功率传输与充电能力
- **多功能维度** (0-35分)：替代模式、双角色等扩展能力
- **综合评级**：Limited / Basic / Average / Good / Excellent
- **智能建议**：根据评分自动给出升级和使用建议

### 🖥️ 跨平台支持
- **macOS**：通过 `system_profiler` 深度解析 USB 设备树
- **Linux**：通过 `/sys/class/typec` + `/sys/bus/usb` + `lsusb` 多源检测
- **Windows**：通过 PowerShell WMI/CIM 查询 USB 设备信息

### 📤 输出格式
- **表格模式**：美观的终端表格，含质量评分进度条
- **JSON 模式**：结构化数据，方便程序处理
- **CSV 模式**：电子表格兼容，方便数据分析
- **文件导出**：支持保存到本地文件

---

## 🚀 快速开始

### 环境要求

- Python 3.9 或更高版本
- macOS 10.15+ / Ubuntu 20.04+ / Windows 10 1809+
- 无需任何第三方依赖

### 安装

```bash
# 从 PyPI 安装（推荐）
pip install cablelens

# 或从源码安装
git clone https://github.com/gitstq/CableLens.git
cd CableLens
pip install -e .
```

### 基本使用

```bash
# 检测所有 USB 设备
cablelens

# 显示详细信息（VID、PID、序列号等）
cablelens --verbose

# 输出 JSON 格式
cablelens --format json

# 输出 CSV 格式
cablelens --format csv

# 保存报告到文件
cablelens --output report.json
cablelens --output report.csv
cablelens --output report.txt

# 实时监控模式（每 5 秒刷新）
cablelens --watch

# 自定义监控间隔（每 10 秒）
cablelens --watch --interval 10
```

### 查看帮助

```bash
cablelens --help
cablelens --version
```

---

## 📖 详细使用指南

### 基础检测

连接 USB-C 线缆后，直接运行：

```bash
$ cablelens
```

输出示例：

```
========================================================================
  CableLens - USB-C Cable Intelligence Report
========================================================================
  System: Linux 5.15.0 (x86_64)
  Detected: 2 device(s)
  Time: 2026-05-08 14:30:00
========================================================================

  [USB-C] Device #1: USB-C Digital AV Adapter
  ------------------------------------------------------------------
  Connection Type : USB-C
  Speed           : USB 3.2 Gen 1 (5 Gbps)
  Bandwidth       : 5.0 Gbps
  Power Delivery  : Yes
  Max Power       : 15.0W
  Current         : 3000mA
  Data Roles      : Host (DFP), Device (UFP)
  Power Roles     : Source, Sink
  Alt Modes       : DisplayPort
  Quality Score   : ██████████░░░░░░░░░░░░ 45/100 (Average)
  Charging Tier   : Basic Fast Charging (15W)

========================================================================
```

### 详细硬件信息

```bash
$ cablelens --verbose
```

会额外显示 Vendor ID、Product ID、序列号、设备类别等信息。

### JSON 输出（程序集成）

```bash
$ cablelens --format json
```

```json
[
  {
    "port_name": "USB-C Device",
    "connection_type": "USB-C",
    "speed": "USB 3.2 Gen 2 (10 Gbps)",
    "speed_gbps": 10.0,
    "power_delivery": true,
    "max_power_w": 27.0,
    "quality_score": 62,
    "quality_label": "Good"
  }
]
```

### 实时监控模式

```bash
$ cablelens --watch --interval 3
```

实时监控 USB 设备插拔变化，适合调试场景。

### 质量评分说明

| 分数区间 | 评级 | 说明 |
|:---:|:---:|:---|
| 80-100 | ⭐ Excellent | 顶级线缆，支持高速数据+大功率PD+多种替代模式 |
| 60-79 | ✅ Good | 优秀线缆，支持USB 3.x+PD+至少一种替代模式 |
| 40-59 | 📊 Average | 中等线缆，支持USB 3.x或PD，功能较全面 |
| 20-39 | 📋 Basic | 基础线缆，支持USB 2.0或有限PD功能 |
| 0-19 | ⚠️ Limited | 充电线缆，仅支持USB 2.0充电 |

---

## 💡 设计思路与迭代规划

### 设计理念

1. **CLI 优先**：终端是开发者最自然的工作环境，CLI 工具可无缝集成到自动化流程
2. **零依赖哲学**：纯 Python 标准库实现，降低安装门槛，减少安全风险
3. **平台原生适配**：每个平台使用最合适的系统 API，而非模拟层
4. **智能而非罗列**：不只是展示原始数据，而是通过评分和建议帮助用户理解

### 技术选型原因

- **Python**：跨平台兼容性最佳，标准库丰富，开发效率高
- **macOS system_profiler**：Apple 官方工具，提供最完整的 USB 设备信息
- **Linux sysfs typec**：内核原生 Type-C 子系统，信息最准确
- **Windows PowerShell WMI**：微软推荐的硬件信息查询方式

### 后续迭代计划

- [ ] **GUI 模式**：基于 Rich Text 的增强终端 UI
- [ ] **设备数据库**：建立 VID/PID 到设备名称的映射数据库
- [ ] **历史记录**：追踪线缆使用历史和老化趋势
- [ ] **充电曲线**：实时绘制充电功率变化曲线
- [ ] **PyPI 发布**：发布到 Python Package Index
- [ ] **Docker 支持**：容器化部署
- [ ] **Web UI**：基于 Flask 的浏览器界面

---

## 📦 打包与部署

### 从源码安装

```bash
git clone https://github.com/gitstq/CableLens.git
cd CableLens
pip install -e .
```

### 开发模式安装

```bash
pip install -e ".[dev]"
```

### 运行测试

```bash
python -m pytest tests/ -v
```

### 构建分发包

```bash
pip install build
python -m build
```

生成的包在 `dist/` 目录下。

### 兼容环境

| 平台 | 最低版本 | 检测方式 |
|:---|:---|:---|
| macOS | 10.15 Catalina | system_profiler |
| Linux | Kernel 5.4+ (推荐) | sysfs typec + lsusb |
| Windows | 10 1809+ | PowerShell WMI/CIM |
| Python | 3.9+ | - |

> **注意**：Linux 平台需要内核 5.4+ 才能完整支持 Type-C 子系统检测。低版本内核会自动降级到 lsusb 模式。

---

## 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

### 提交规范

使用 Angular 提交规范：

```
feat: 新增功能描述
fix: 修复问题描述
docs: 文档更新描述
refactor: 代码重构描述
test: 测试用例描述
chore: 构建/工具链描述
```

### Issue 反馈

提交 Issue 时请包含：
- 操作系统和版本
- Python 版本
- 连接的设备信息
- 完整的错误信息
- 复现步骤

详见 [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License
Copyright (c) 2026 LobsterDev
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

<div align="center">

**Made with ❤️ by [LobsterDev](https://github.com/gitstq)**

⭐ 如果这个项目对你有帮助，请给一个 Star！

</div>

---

## 繁體中文

<div align="center">

# 🔌 CableLens

**跨平台 USB-C 線纜能力智慧檢測工具**

</div>

### 🎉 專案介紹

**CableLens** 是一款輕量級跨平台 USB-C 線纜能力智慧檢測工具，零核心依賴，純 Python 標準庫實現。支援 macOS、Linux、Windows 三大平台，自動識別 USB-C 線纜的資料傳輸速度、供電能力、替代模式等關鍵參數，並給出智慧品質評分與使用建議。

#### 核心價值

- 🔍 **一鍵檢測**：自動識別所有已連接 USB 設備的完整能力參數
- 📊 **智慧評分**：基於速度、供電、多功能性三維度給出 0-100 品質評分
- 🖥️ **跨平台**：原生支援 macOS、Linux、Windows
- 📤 **多格式匯出**：支援表格、JSON、CSV 三種輸出格式
- ⏱️ **即時監控**：Watch 模式持續追蹤設備變化
- 🚀 **零依賴**：純 Python 標準庫實現

### ✨ 核心特性

- **智慧檢測**：自動識別 USB / USB-C / Thunderbolt 設備類型
- **速度檢測**：USB 2.0 → USB 3.2 Gen 2 → USB4 → Thunderbolt 5
- **供電分析**：BC 1.2 → PD 2.0 → PD 3.0 → PD 3.1 EPR (240W)
- **替代模式**：DisplayPort、HDMI、MHL、Thunderbolt 等
- **品質評分系統**：速度(35分) + 供電(30分) + 多功能(35分) = 綜合評分

### 🚀 快速開始

```bash
# 安裝
pip install cablelens

# 基本使用
cablelens              # 檢測所有 USB 設備
cablelens --verbose    # 顯示詳細資訊
cablelens --format json  # JSON 格式輸出
cablelens --watch      # 即時監控模式
```

### 📖 詳細使用指南

| 評分區間 | 評級 | 說明 |
|:---:|:---:|:---|
| 80-100 | ⭐ Excellent | 頂級線纜 |
| 60-79 | ✅ Good | 優秀線纜 |
| 40-59 | 📊 Average | 中等線纜 |
| 20-39 | 📋 Basic | 基礎線纜 |
| 0-19 | ⚠️ Limited | 充電線纜 |

### 📦 打包與部署

```bash
git clone https://github.com/gitstq/CableLens.git
cd CableLens
pip install -e .
python -m pytest tests/ -v
```

### 🤝 貢獻指南

歡迎社群貢獻！請使用 Angular 提交規範，詳見 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

<div align="center">

# 🔌 CableLens

**Cross-Platform USB-C Cable Intelligence Detection Tool**

</div>

### 🎉 Introduction

**CableLens** is a lightweight, cross-platform USB-C cable capability detection tool with zero core dependencies, built entirely with Python's standard library. It supports macOS, Linux, and Windows, automatically identifying USB-C cable data transfer speeds, power delivery capabilities, alternate modes, and other key parameters, with intelligent quality scoring and usage recommendations.

#### Core Value

- 🔍 **One-Click Detection**: Automatically identifies full capability profiles of all connected USB devices
- 📊 **Smart Scoring**: 0-100 quality score based on speed, power, and versatility dimensions
- 🖥️ **Cross-Platform**: Native support for macOS, Linux, and Windows
- 📤 **Multi-Format Export**: Table, JSON, and CSV output formats
- ⏱️ **Real-Time Monitoring**: Watch mode for continuous device tracking
- 🚀 **Zero Dependencies**: Pure Python standard library implementation

### ✨ Key Features

- **Smart Detection**: Auto-identify USB / USB-C / Thunderbolt device types
- **Speed Detection**: USB 2.0 → USB 3.2 Gen 2 → USB4 → Thunderbolt 5
- **Power Analysis**: BC 1.2 → PD 2.0 → PD 3.0 → PD 3.1 EPR (240W)
- **Alternate Modes**: DisplayPort, HDMI, MHL, Thunderbolt, etc.
- **Quality Scoring**: Speed (35pts) + Power (30pts) + Versatility (35pts) = Overall Score

### 🚀 Quick Start

```bash
# Install
pip install cablelens

# Basic usage
cablelens              # Detect all USB devices
cablelens --verbose    # Show detailed hardware info
cablelens --format json  # JSON output
cablelens --watch      # Real-time monitoring mode
```

### 📖 Usage Guide

| Score Range | Rating | Description |
|:---:|:---:|:---|
| 80-100 | ⭐ Excellent | Premium cable |
| 60-79 | ✅ Good | Great cable |
| 40-59 | 📊 Average | Decent cable |
| 20-39 | 📋 Basic | Basic cable |
| 0-19 | ⚠️ Limited | Charge-only cable |

### 📦 Build & Deploy

```bash
git clone https://github.com/gitstq/CableLens.git
cd CableLens
pip install -e .
python -m pytest tests/ -v
```

### 🤝 Contributing

Community contributions are welcome! Please use Angular commit conventions. See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

**Made with ❤️ by [LobsterDev](https://github.com/gitstq)**

</div>
