# 交易信号检测系统使用说明

## 功能概述

这是一个macOS专用的交易信号检测和提示系统，用于检测币安期货新币的做空交易信号。当检测到满足策略条件的币种时，会发送macOS系统通知提醒您。

## 特点

- ✅ **无需交易权限**：只需要读取API权限，适合VPN环境
- ✅ **自动检测**：定时扫描所有新币，检测交易信号
- ✅ **智能去重**：避免重复提示相同信号
- ✅ **历史记录**：保存检测历史，方便追踪
- ✅ **macOS通知**：使用系统原生通知，无需额外依赖

## 前置准备

### 1. 确保数据已准备

在运行检测之前，需要先获取新币列表和历史数据：

```bash
# 1. 获取新币列表
python get_binance_new_contracts.py

# 2. 获取历史数据
python fetch_all_data.py
```

### 2. 检查macOS通知权限

首次运行时，macOS可能会请求通知权限，请允许通知权限。

## 完整使用流程

### 第一次使用（初始化）

```bash
# 1. 获取今年所有新币列表
python get_binance_new_contracts.py

# 2. 下载历史数据（K线和资金费率）
python fetch_all_data.py
```

### 日常使用流程

#### 场景A：每天检查一次（推荐）

```bash
# 步骤1：检查哪些币种已满3天（可选，用于了解情况）
python detector/check_ready_symbols.py

# 步骤2：运行检测器，查找交易信号
python detector/monitor_signals.py --once --verbose
```

#### 场景B：每周检查一次

```bash
# 步骤1：更新新币列表（如果有新币上线）
python get_binance_new_contracts.py

# 步骤2：更新数据（获取最新K线和资金费率）
python fetch_all_data.py

# 步骤3：检查哪些币种已满3天
python detector/check_ready_symbols.py

# 步骤4：运行检测器
python detector/monitor_signals.py --once --verbose
```

#### 场景C：发现新币上线后

```bash
# 步骤1：获取最新新币列表
python get_binance_new_contracts.py

# 步骤2：等待3天（策略要求）

# 步骤3：3天后，更新数据
python fetch_all_data.py

# 步骤4：检查状态
python detector/check_ready_symbols.py

# 步骤5：运行检测器
python detector/monitor_signals.py --once --verbose
```

### 工具说明

#### 1. `check_ready_symbols.py` - 币种状态检查工具

检查哪些币种已经上线满N天，方便决定何时运行检测：

```bash
# 使用默认配置（3天）
python detector/check_ready_symbols.py

# 自定义天数
python detector/check_ready_symbols.py --days 5
```

**输出示例：**
```
================================================================================
币种状态检查（策略要求：上线满3天）
================================================================================
当前时间: 2025-01-18 10:00:00

✅ 已满3天，可以检测的币种（50个）:
--------------------------------------------------------------------------------
  BTCUSDT              - 上线于 2025-01-10 10:00:00 (8天前)
  ETHUSDT              - 上线于 2025-01-12 10:00:00 (6天前)
  ...

⏳ 未满3天，还需等待的币种（5个）:
--------------------------------------------------------------------------------
  NEWCOINUSDT          - 上线于 2025-01-16 10:00:00 (还需等待 1 天)
  ...

💡 建议：现在可以运行检测器了！
   命令: python detector/monitor_signals.py --once --verbose
```

#### 2. `monitor_signals.py` - 信号检测器

扫描所有币种，检测交易信号并发送通知：

```bash
# 单次检测（推荐用于手动运行）
python detector/monitor_signals.py --once --verbose

# 定时监控（适合后台运行）
python detector/monitor_signals.py --interval 60
```

### 快速参考命令

```bash
# 快速检查 + 检测（一条命令）
python detector/check_ready_symbols.py && python detector/monitor_signals.py --once --verbose

# 只检查状态
python detector/check_ready_symbols.py

# 只运行检测
python detector/monitor_signals.py --once --verbose

# 更新所有数据
python get_binance_new_contracts.py && python fetch_all_data.py
```

### 工作流程图

```
┌─────────────────────────────────────────────────────────┐
│  初始化阶段（只需一次）                                   │
│  python get_binance_new_contracts.py                    │
│  python fetch_all_data.py                               │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│  日常使用（每天或每周）                                   │
│                                                          │
│  步骤1: 检查状态（可选）                                 │
│  python detector/check_ready_symbols.py                 │
│         ↓                                                │
│  步骤2: 运行检测器                                       │
│  python detector/monitor_signals.py --once --verbose    │
│         ↓                                                │
│  步骤3: 收到通知？                                        │
│         ├─ 是 → 手动执行交易                              │
│         └─ 否 → 等待下次检测                             │
└─────────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│  发现新币上线时                                           │
│                                                          │
│  步骤1: 更新新币列表                                     │
│  python get_binance_new_contracts.py                    │
│         ↓                                                │
│  步骤2: 等待3天                                          │
│         ↓                                                │
│  步骤3: 更新数据                                         │
│  python fetch_all_data.py                               │
│         ↓                                                │
│  步骤4: 运行检测器                                       │
│  python detector/monitor_signals.py --once --verbose    │
└─────────────────────────────────────────────────────────┘
```

### 常见问题

**Q: 多久运行一次检测器？**  
A: 建议每天1次，或每周2-3次。

**Q: 需要每次都更新数据吗？**  
A: 不需要。如果数据在1-2天内，可以直接运行检测器。

**Q: 检测器会重复提示吗？**  
A: 不会。系统会记录历史，同一币种价格变化小于5%不会重复提示。

**Q: 如何重置历史记录？**  
A: 删除 `detector/signal_history.json` 文件即可。

## 使用方法

### 方法1：单次检测

运行一次检测，检测完成后退出：

```bash
python detector/monitor_signals.py --once
```

显示详细信息：

```bash
python detector/monitor_signals.py --once --verbose
```

### 方法2：定时监控

每小时检测一次：

```bash
python detector/monitor_signals.py --interval 60
```

每天检测一次：

```bash
python detector/monitor_signals.py --interval 1440
```

每30分钟检测一次：

```bash
python detector/monitor_signals.py --interval 30 --verbose
```

### 方法3：后台运行

使用 `nohup` 在后台运行：

```bash
nohup python detector/monitor_signals.py --interval 60 > detector/monitor.log 2>&1 &
```

查看日志：

```bash
tail -f detector/monitor.log
```

停止后台进程：

```bash
# 查找进程ID
ps aux | grep monitor_signals

# 停止进程
kill <进程ID>
```

## 命令行参数

- `--interval <分钟>`: 检测间隔（分钟），默认60分钟
- `--once`: 只运行一次检测，不循环
- `--verbose`: 显示详细信息
- `--config <路径>`: 自定义配置文件（暂不支持）

## 检测逻辑

系统会检测以下条件（基于 `config.py` 中的配置）：

1. **上线天数**：币种上线满N天（默认3天）
2. **价格分位数**：当前价格 >= 过去N天的X分位（默认95分位）
3. **资金费率**：资金费率 > 阈值（默认0%）

当所有条件同时满足时，会发送通知。

## 通知内容

macOS通知包含以下信息：

- **标题**：交易信号提醒
- **副标题**：币种名称 - 做空信号
- **内容**：
  - 当前价格
  - 资金费率
  - 上线天数
  - 建议操作（做空）

## 去重机制

为了避免重复提示，系统会记录已提示的信号：

- 同一币种在价格变化超过5%前不会重复提示
- 历史记录保存在 `detector/signal_history.json`
- 可以手动删除该文件来重置历史记录

## 文件说明

- `signal_detector.py`: 信号检测逻辑
- `notifier.py`: macOS通知功能
- `monitor_signals.py`: 主监控脚本
- `check_ready_symbols.py`: 币种状态检查工具（检查哪些币种已满N天）
- `signal_history.json`: 检测历史记录（自动生成）
- `__init__.py`: 模块初始化文件

## 测试功能

### 测试通知功能

```bash
python detector/notifier.py
```

### 测试信号检测

```bash
python detector/signal_detector.py
```

### 测试币种状态检查

```bash
python detector/check_ready_symbols.py
```

## 配置调整

策略参数在 `config.py` 中配置：

```python
DAYS_AFTER_LISTING = 3      # 上线后等待天数
LOOKBACK_DAYS = 3          # 回看天数
PRICE_PERCENTILE = 95.0    # 价格分位数
MIN_FUNDING_RATE = 0.0     # 最小资金费率
```

修改配置后，需要重启监控脚本才能生效。

## 常见问题

### Q: 没有收到通知？

A: 检查以下几点：
1. macOS通知权限是否已授予
2. 系统通知中心是否开启
3. 运行 `python detector/notifier.py` 测试通知功能

### Q: 如何重置历史记录？

A: 删除 `detector/signal_history.json` 文件即可。

### Q: 检测频率如何设置？

A: 使用 `--interval` 参数设置检测间隔（分钟）。建议：
- 频繁检测：30-60分钟
- 日常监控：60-120分钟
- 定期检查：1440分钟（每天）

### Q: 可以同时运行多个监控实例吗？

A: 不建议，因为会共享同一个历史记录文件，可能导致冲突。

## 注意事项

1. **数据更新**：确保定期运行 `fetch_all_data.py` 更新数据
2. **网络连接**：需要稳定的网络连接访问币安API
3. **VPN环境**：如果使用VPN，确保VPN连接稳定
4. **资源占用**：定时检测会占用少量系统资源，建议间隔不要太短

## 示例输出

```
================================================================================
交易信号监控器启动
================================================================================
检测间隔: 60 分钟
策略配置: BacktestConfig(
  入场: 上线3天后, 价格>95.0分位, 费率>0.0%
  出场: 止盈30.0%, 止损15.0%, 超时30天
)
历史记录文件: /path/to/detector/signal_history.json

[2025-01-15 10:00:00] 开始扫描...
检测到 2 个信号，其中 1 个为新信号
✓ BTCUSDT: $50000.0000 (费率: 0.0100%, 上线5天)

✓ 检测到 1 个新信号，已发送通知

等待 60 分钟后再次检测...
按 Ctrl+C 停止监控
```

## 技术支持

如有问题，请检查：
1. Python版本（需要3.10+）
2. 依赖包是否已安装
3. 数据文件是否存在
4. macOS通知权限

---

**提示**：检测到信号后，请根据实际情况手动执行交易，本系统仅提供信号提醒功能。

