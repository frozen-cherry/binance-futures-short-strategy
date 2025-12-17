# Binance Futures Short Strategy Backtester

🎯 币安新币做空策略回测系统 - 基于历史数据的量化交易策略回测工具

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 📊 项目简介

这是一个针对币安期货新上线币种的做空策略回测系统。通过分析2025年上线的248个新币种，发现**早期做空策略**能够实现显著收益。

### 🎉 核心成果

- **总盈亏**: +1335.16%
- **胜率**: 57.43%
- **交易次数**: 397笔
- **盈亏比**: 0.95

## ✨ 主要功能

### 1. 数据获取
- 自动获取币安期货新币列表
- 下载历史K线数据（日线）
- 获取资金费率数据
- 智能缓存机制，避免重复请求

### 2. 策略回测
- **早期做空策略**: 在上线3天后的高点入场
- 灵活的参数配置
- 精确的进出场逻辑
- 支持止盈、止损、超时三种出场方式

### 3. 数据分析
- 整体表现统计
- 按币种分析
- 按出场原因分析
- 导出CSV/Excel报告

### 4. 可视化展示
- 交互式网页界面
- K线图表展示
- 进出场点位标注
- 实时交易记录

### 5. 参数优化
- 网格搜索优化
- 多维度评估（夏普比率、总盈亏、盈亏比）
- 批量测试参数组合

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 获取新币列表

```bash
python get_binance_new_contracts.py
```

### 获取历史数据

```bash
python fetch_all_data.py
```

### 运行回测

```bash
python run_full_backtest.py
```

### 查看可视化

```bash
# 生成可视化数据
python generate_viz_data.py

# 转换为JavaScript格式
python -c "import json; data = json.load(open('backtest_data.json', encoding='utf-8')); print('const BACKTEST_DATA = ' + json.dumps(data, ensure_ascii=False) + ';')" > backtest_data.js

# 在浏览器中打开 visualization.html
```

## 📁 项目结构

```
short-hunter/
├── config.py                      # 策略配置
├── get_binance_new_contracts.py   # 获取新币列表
├── fetch_all_data.py              # 批量下载数据
├── run_full_backtest.py           # 运行回测
├── generate_viz_data.py           # 生成可视化数据
├── analyze_failure.py             # 策略分析工具
├── visualization.html             # 可视化网页
├── requirements.txt               # Python依赖
├── data_cache/                    # 数据缓存目录
│   ├── klines/                   # K线数据
│   └── funding_rates/            # 资金费率数据
└── README.md                      # 项目说明
```

## ⚙️ 策略配置

在 `config.py` 中可以调整策略参数：

```python
# 入场条件
DAYS_AFTER_LISTING = 3      # 上线后等待天数
LOOKBACK_DAYS = 3           # 回看天数
PRICE_PERCENTILE = 95.0     # 价格分位数（95%高点）
MIN_FUNDING_RATE = 0.0      # 最小资金费率

# 出场条件
TAKE_PROFIT_PCT = 30.0      # 止盈百分比
STOP_LOSS_PCT = 15.0        # 止损百分比
MAX_HOLDING_DAYS = 30       # 最大持仓天数
```

## 📈 策略逻辑

### 早期做空策略

1. **入场条件**（同时满足）：
   - 币种上线满3天
   - 当前价格 ≥ 过去3天的95分位（处于高点）
   - 资金费率 > 0%（避免负费率）

2. **出场条件**（任一触发）：
   - 止盈：盈利达到30%
   - 止损：亏损达到15%
   - 超时：持仓满30天

### 策略优势

- ✅ 抓住新币上线初期的泡沫高点
- ✅ 避开后期的剧烈波动
- ✅ 止盈目标符合新币跌幅特征
- ✅ 止损设置容忍合理波动

## 📊 回测结果

### 整体表现

| 指标 | 数值 |
|------|------|
| 总交易次数 | 397笔 |
| 胜率 | 57.43% |
| 平均盈亏 | +3.36% |
| 总盈亏 | +1335.16% |
| 盈亏比 | 0.95 |
| 平均持仓 | 14.2天 |

### 按出场原因统计

| 原因 | 次数 | 平均盈亏 | 平均持仓 |
|------|------|---------|---------|
| 止盈 | 136 | +36.04% | 11.5天 |
| 止损 | 159 | -29.60% | 8.1天 |
| 超时 | 102 | +11.17% | 27.4天 |

### Top 10 盈利币种

1. MAVIAUSDT: +182.13% (5笔, 100%胜率)
2. AIOTUSDT: +100.76% (4笔, 75%胜率)
3. LAYERUSDT: +97.79% (5笔, 80%胜率)
4. BMTUSDT: +92.32% (4笔, 75%胜率)
5. VINEUSDT: +84.99% (2笔, 100%胜率)

## 🔍 数据分析发现

### 新币价格特征

通过分析50个新币样本发现：

- 上线7天后平均跌幅：-15.87%
- 上线20天后平均跌幅：-35.07%
- 当前相对上线价平均跌幅：-67.44%
- 只有4%的币种当前价高于上线价

### 策略关键洞察

1. **时机很重要**：在上线3天后入场，而不是等待20天
2. **高点识别**：使用95分位能有效识别短期高点
3. **波动容忍**：15%止损能避免被正常波动扫出
4. **超时也盈利**：即使超时，平均也能盈利11.17%

## 🎨 可视化界面

项目包含精美的交互式可视化界面：

- 📊 实时统计面板
- 📈 K线图表展示
- 🎯 进出场点位标注
- 📋 详细交易记录
- 🎨 现代化UI设计

## ⚠️ 免责声明

本项目仅用于学习和研究目的，不构成任何投资建议。

- 历史回测结果不代表未来表现
- 实盘交易存在滑点、手续费等额外成本
- 市场环境变化可能导致策略失效
- 请谨慎评估风险，理性投资

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

- 数据来源：[Binance Futures API](https://binance-docs.github.io/apidocs/futures/cn/)
- 图表库：[Chart.js](https://www.chartjs.org/)

---

⭐ 如果这个项目对你有帮助，请给个Star！
