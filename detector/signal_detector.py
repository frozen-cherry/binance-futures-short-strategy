#!/usr/bin/env python3
"""
信号检测模块 - 检测币安期货新币的做空交易信号
复用回测策略的入场条件检查逻辑
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple

# 添加父目录到路径，以便导入config和fetch_all_data
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import BacktestConfig
from fetch_all_data import DataFetcher


class SignalDetector:
    """交易信号检测器"""
    
    def __init__(self, config: BacktestConfig = None):
        """
        初始化检测器
        
        Args:
            config: 策略配置，默认使用DEFAULT_CONFIG
        """
        from config import DEFAULT_CONFIG
        self.config = config or DEFAULT_CONFIG
        self.data_fetcher = DataFetcher()
    
    def load_contracts(self) -> List[Dict]:
        """加载合约列表"""
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        contracts_file = os.path.join(project_root, "binance_new_contracts_2025.json")
        
        with open(contracts_file, 'r', encoding='utf-8') as f:
            contracts = json.load(f)
        
        for contract in contracts:
            contract['listing_date'] = datetime.strptime(
                contract['listing_date_str'], '%Y-%m-%d %H:%M:%S'
            )
        return contracts
    
    def load_cached_data(self, symbol: str, listing_date: datetime) -> Tuple[Optional[pd.DataFrame], Optional[pd.DataFrame]]:
        """
        从缓存加载数据
        
        Returns:
            (klines, funding_rates) 元组，如果数据不存在则返回(None, None)
        """
        end_date = datetime.now()
        
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # 加载K线
        kline_file = os.path.join(
            project_root,
            "data_cache",
            "klines",
            f"{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        )
        
        if not os.path.exists(kline_file):
            return None, None
        
        klines = pd.read_csv(kline_file)
        klines['timestamp'] = pd.to_datetime(klines['timestamp'])
        
        # 加载资金费率
        funding_file = os.path.join(
            project_root,
            "data_cache",
            "funding_rates",
            f"{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        )
        
        if os.path.exists(funding_file):
            funding_rates = pd.read_csv(funding_file)
            funding_rates['fundingTime'] = pd.to_datetime(funding_rates['fundingTime'])
        else:
            funding_rates = pd.DataFrame()
        
        return klines, funding_rates
    
    def check_entry_signal(self, symbol: str, listing_date: datetime, 
                          klines: pd.DataFrame, funding_rates: pd.DataFrame) -> Optional[Dict]:
        """
        检查是否满足入场条件
        
        Args:
            symbol: 币种符号
            listing_date: 上线日期
            klines: K线数据
            funding_rates: 资金费率数据
            
        Returns:
            如果满足条件返回信号字典，否则返回None
            信号字典包含: symbol, price, timestamp, funding_rate, price_percentile等
        """
        if len(klines) == 0:
            return None
        
        current_date = datetime.now()
        current_price = klines.iloc[-1]['close']
        
        # 检查上线天数
        days_since_listing = (current_date - listing_date).days
        if days_since_listing < self.config.DAYS_AFTER_LISTING:
            return None
        
        # 检查价格分位数
        lookback_start = current_date - timedelta(days=self.config.LOOKBACK_DAYS)
        recent_klines = klines[
            (klines['timestamp'] >= lookback_start) & 
            (klines['timestamp'] <= current_date)
        ]
        
        if len(recent_klines) < self.config.LOOKBACK_DAYS * 0.8:
            return None
        
        price_percentile = np.percentile(recent_klines['high'], self.config.PRICE_PERCENTILE)
        if current_price < price_percentile:
            return None
        
        # 获取资金费率
        if len(funding_rates) > 0:
            rates_before = funding_rates[funding_rates['fundingTime'] <= current_date]
            funding_rate = rates_before.iloc[-1]['fundingRate'] if len(rates_before) > 0 else 0.0
        else:
            funding_rate = 0.0
        
        if funding_rate <= self.config.MIN_FUNDING_RATE:
            return None
        
        # 满足所有条件，返回信号
        return {
            'symbol': symbol,
            'price': float(current_price),
            'timestamp': current_date.isoformat(),
            'funding_rate': float(funding_rate),
            'price_percentile': float(price_percentile),
            'days_since_listing': days_since_listing,
            'signal_type': 'ENTRY_SHORT',
            'message': f'{symbol} 满足做空入场条件'
        }
    
    def scan_all_symbols(self, contracts: List[Dict] = None) -> List[Dict]:
        """
        扫描所有币种，检测交易信号
        
        Args:
            contracts: 合约列表，如果为None则自动加载
            
        Returns:
            检测到的信号列表
        """
        if contracts is None:
            contracts = self.load_contracts()
        
        signals = []
        
        for contract in contracts:
            symbol = contract['symbol']
            listing_date = contract['listing_date']
            
            # 加载数据
            klines, funding_rates = self.load_cached_data(symbol, listing_date)
            
            if klines is None:
                continue
            
            # 检查信号
            signal = self.check_entry_signal(symbol, listing_date, klines, funding_rates)
            
            if signal:
                signals.append(signal)
        
        return signals


def main():
    """测试函数"""
    print("=" * 80)
    print("交易信号检测器测试")
    print("=" * 80)
    
    detector = SignalDetector()
    print(f"\n使用配置:\n{detector.config}\n")
    
    print("正在扫描币种...")
    signals = detector.scan_all_symbols()
    
    print(f"\n检测到 {len(signals)} 个交易信号:\n")
    
    for signal in signals:
        print(f"【{signal['symbol']}】")
        print(f"  价格: ${signal['price']:.4f}")
        print(f"  资金费率: {signal['funding_rate']:.4f}%")
        print(f"  上线天数: {signal['days_since_listing']} 天")
        print(f"  检测时间: {signal['timestamp']}")
        print()


if __name__ == "__main__":
    main()
