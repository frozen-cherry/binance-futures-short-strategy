#!/usr/bin/env python3
"""
优化后的策略配置
基于248个币种的回测结果调整
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class BacktestConfig:
    """回测策略配置"""
    
    # 入场条件参数 - 早期做空策略
    DAYS_AFTER_LISTING: int = 3           # 上线3天后（抓住初期泡沫）
    LOOKBACK_DAYS: int = 3                # 回看3天（短期高点）
    PRICE_PERCENTILE: float = 95.0        # 价格分位数（真正的高点）
    MIN_FUNDING_RATE: float = 0.0         # 最小资金费率
    
    # 出场条件参数 - 适应高波动
    TAKE_PROFIT_PCT: float = 30.0         # 止盈30%（新币跌幅大）
    STOP_LOSS_PCT: float = 15.0           # 止损15%（容忍波动）
    MAX_HOLDING_DAYS: int = 30            # 最大持仓30天
    
    # 数据获取参数
    DATA_CACHE_DIR: str = "data_cache"    # 数据缓存目录
    RATE_LIMIT_DELAY: float = 0.1         # API请求延迟（秒）
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'DAYS_AFTER_LISTING': self.DAYS_AFTER_LISTING,
            'LOOKBACK_DAYS': self.LOOKBACK_DAYS,
            'PRICE_PERCENTILE': self.PRICE_PERCENTILE,
            'MIN_FUNDING_RATE': self.MIN_FUNDING_RATE,
            'TAKE_PROFIT_PCT': self.TAKE_PROFIT_PCT,
            'STOP_LOSS_PCT': self.STOP_LOSS_PCT,
            'MAX_HOLDING_DAYS': self.MAX_HOLDING_DAYS,
        }
    
    def __str__(self) -> str:
        """字符串表示"""
        return (
            f"BacktestConfig(\n"
            f"  入场: 上线{self.DAYS_AFTER_LISTING}天后, "
            f"价格>{self.PRICE_PERCENTILE}分位, "
            f"费率>{self.MIN_FUNDING_RATE}%\n"
            f"  出场: 止盈{self.TAKE_PROFIT_PCT}%, "
            f"止损{self.STOP_LOSS_PCT}%, "
            f"超时{self.MAX_HOLDING_DAYS}天\n"
            f")"
        )


# 默认配置（优化后）
DEFAULT_CONFIG = BacktestConfig()


# 参数优化的搜索空间
OPTIMIZATION_GRID = {
    'DAYS_AFTER_LISTING': [15, 20, 25],
    'LOOKBACK_DAYS': [15, 20, 25],
    'PRICE_PERCENTILE': [88.0, 90.0, 92.0, 95.0],
    'MIN_FUNDING_RATE': [-0.01, 0.0, 0.01],
    'TAKE_PROFIT_PCT': [15.0, 18.0, 20.0, 22.0],
    'STOP_LOSS_PCT': [7.0, 8.0, 9.0, 10.0],
    'MAX_HOLDING_DAYS': [20, 25, 30],
}


# ============ 其他可选配置方案 ============

# 保守型配置（追求高盈亏比）
CONSERVATIVE_CONFIG = BacktestConfig(
    DAYS_AFTER_LISTING=20,
    LOOKBACK_DAYS=20,
    PRICE_PERCENTILE=95.0,
    MIN_FUNDING_RATE=0.0,
    TAKE_PROFIT_PCT=20.0,
    STOP_LOSS_PCT=8.0,
    MAX_HOLDING_DAYS=25,
)

# 激进型配置（追求高胜率）
AGGRESSIVE_CONFIG = BacktestConfig(
    DAYS_AFTER_LISTING=25,
    LOOKBACK_DAYS=15,
    PRICE_PERCENTILE=92.0,
    MIN_FUNDING_RATE=0.01,
    TAKE_PROFIT_PCT=18.0,
    STOP_LOSS_PCT=9.0,
    MAX_HOLDING_DAYS=20,
)
