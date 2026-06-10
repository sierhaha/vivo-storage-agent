# vivo 手机存储分析 Agent

基于 Android 文件系统课程知识的综合实战项目。通过 ADB 远程执行 shell 命令，扫描 vivo 手机（或其他 Android 设备）的文件系统，分析存储占用，生成可视化报告。

## 数据流

```
手机 (Android)
   │
   ├─ USB 数据线
   │
ADB 协议 (端口 5037)
   │
   ├─ adb shell "df -h /data"                  # 分区概览
   ├─ adb shell "du -sk /storage/emulated/0/*/" # 目录占用
   ├─ adb shell "find ... -size +100M"         # 大文件
   ├─ adb shell "pm list packages -3"          # 第三方应用
   └─ adb shell "du -sk .../Android/data/*/"   # 应用存储
   │
   ▼
Python 解析原始输出 → 结构化数据
   │
   ▼
分析引擎（压力评估 / 热点识别 / 类型统计）
   │
   ▼
三路输出 ──→ JSON（Dify / AI 深度分析）
            ├── TXT（终端查看）
            └── HTML（浏览器可视化）
```

## 快速开始

### 环境要求

- Python 3.8+
- ADB (platform-tools) 已安装并加入 PATH
- Android 手机开启 USB 调试

### 运行

```bash
# 1. 确认手机连接
adb devices
# 输出示例: 3513940284000W1  device

# 2. 运行分析
python main.py
```

### 输出

```
reports/
├── vivo_storage_20260610_222624.json    # 机器可读，供 Dify/AI 分析
├── vivo_storage_20260610_222624.txt     # 人类可读，终端查看
└── vivo_storage_20260610_222624.html    # 可视化，浏览器打开
```

## 项目结构

```
vivo_storage_agent/
├── main.py            入口，编排 6 步流水线
├── adb_client.py      ADB 命令封装（subprocess）
├── scanner.py         存储扫描，5 种扫描模式
├── analyzer.py        数据分析（压力/热点/类型）
├── reporter.py        报告生成（JSON + TXT）
├── report_html.py     HTML 可视化（深色风仪表盘+条形图）
├── config.py          配置常量
└── reports/           输出目录（自动创建）
```

## 模块详解

### `adb_client.py` — 管道工

```
ADBClient.get_devices()     → adb devices           → 检测手机是否连上
ADBClient.run("df -h")      → adb shell <command>   → 执行任意 shell 命令
```

所有命令都走 `subprocess.run(['adb', '-s', <device>, 'shell', <cmd>])`，与手动敲 `adb shell` 完全等价。

支持指定设备（多手机场景）、超时控制、错误处理。

### `scanner.py` — 采集员（5 种扫描）

| 方法 | 发送的命令 | 获取的数据 |
|------|-----------|-----------|
| `get_disk_usage()` | `df -h /data` | 分区总大小、已用、可用、使用率 |
| `scan_sdcard_dirs()` | `du -sk /*/ \| sort -rn` | 每个目录 KB 占用，排序 TOP 20 |
| `find_large_files()` | `find . -size +100M -exec ls -lh` | 所有 >100MB 的单个文件 |
| `get_app_list()` | `pm list packages -3` | 所有第三方应用包名 |
| `get_app_external_storage()` | `du -sk Android/data/<pkg>/` | 各应用外部存储占用 |

**注意：** 部分 Android 设备的 busybox 不支持 `sort -h`（人类可读排序），因此本项目统一使用 `du -sk`（固定 KB 单位）+ `sort -rn`（纯数字排序），在 Python 中将 KB 转换为人类可读格式。

### `analyzer.py` — 分析师

- **压力评估**：使用率分段评级
  - 0-50% → `good` 充足
  - 50-75% → `moderate` 适中
  - 75-90% → `warning` 紧张
  - 90%+  → `critical` 严重不足
- **热点识别**：筛选超过阈值（默认 500MB）的目录作为清理建议
- **文件类型统计**：按扩展名统计大文件分布

### `reporter.py` — 写报告

- **JSON**：原样 dump 结构化数据，供 Dify / AI Agent 做自动化清理建议
- **TXT**：格式化排版，路径理论验证附录

### `report_html.py` — 可视化

读取报告数据，渲染为深色风 HTML，包含：

- **环形仪表盘**：conic-gradient 实现，直观展示使用率
- **条形图**：目录占用和应用存储 TOP N
- **表格**：大文件清单
- **类型标签**：文件扩展名分布统计

无外部依赖，纯 HTML + CSS。

## 核心功能

1. **全局概览** — `/data` 分区总空间、已用、可用、使用率
2. **目录透视** — `/storage/emulated/0` 下各目录占用排序
3. **大文件猎人** — 扫描 >100MB 的单个文件
4. **应用画像** — 第三方应用的外部存储（`Android/data/`）占用
5. **压力评估** — 基于使用率给出存储状态评级
6. **三格式报告** — JSON + TXT + HTML

## 权限边界

```
可访问（ADB shell 权限）                不可访问（需 Root）
─────────────────────────              ────────────────
/storage/emulated/0/                   /data/data/<pkg>/
/sdcard/                               /system/
/data/media/0/                         /etc/
/data/user/0/ (df 级别)                其他应用的内部数据库
```

**无需 Root：** 本脚本仅使用 ADB shell 权限，不触及 `/data/data/` 禁区。

**Scoped Storage：** Android 11+ 设备上，部分应用的 `Android/data/` 目录可能返回 Permission denied，这是系统的隐私保护设计，非脚本错误。此时可以通过系统设置 → 存储 → 对应应用来清理。

## 为什么不用手机自带的存储管理？

手机自带的分析粒度较粗（"微信 2G、相册 5G"）。这个工具能：

1. **看到所有目录的精确占用** — 如发现 `MT2/` 占了 5.5G，自带统计不会告诉你
2. **看到每个应用在 `Android/data/` 下的精确大小** — QQ vs 微信一目了然
3. **输出结构化 JSON** — 可喂给 Dify / AI 做自动化清理建议
4. **不装 App、不 Root** — 有 USB 调试权限即可

## 进阶：接入 Dify

将生成的 JSON 报告通过 HTTP 节点发送给 Dify 工作流，让 LLM 分析存储结构并给出清理建议。

## 课程关联

```
第1课 分区与 FUSE     → 理解 /storage/emulated/0 的扫描路径
第2课 路径迷思        → 使用 /sdcard 与 /storage/emulated/0 的等价性
第3课 沙盒机制        → 理解为何无法扫描 /data/data/
第4课 Scoped Storage → 理解 Android/data/ 的访问限制
第5课 ADB 实践       → 本项目的全部命令基础
第6课 Root 禁区      → 明确本项目的权限边界（不 Root）
```

## 技术栈

- **Python 3** — stdlib only（subprocess、json、glob）
- **ADB** — Android Debug Bridge 协议
- **HTML/CSS** — 纯前端可视化，零依赖
