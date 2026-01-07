#!/usr/bin/env python3
"""
完整回测脚本 - 一体化版本
直接使用缓存数据运行回测
"""

import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List, Optional, Dict
from enum import Enum
from collections import defaultdict

from config import BacktestConfig, DEFAULT_CONFIG


# ========== 回测引擎 ==========
class ExitReason(Enum):
    """出场原因"""
    TAKE_PROFIT = "止盈"
    STOP_LOSS = "止损"
    TIMEOUT = "超时"
    STILL_OPEN = "持仓中"


@dataclass
class Position:
    """持仓信息"""
    symbol: str
    entry_date: datetime
    entry_price: float
    exit_date: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: ExitReason = ExitReason.STILL_OPEN
    pnl_pct: float = 0.0
    holding_days: int = 0
    
    def update_exit(self, exit_date: datetime, exit_price: float, exit_reason: ExitReason):
        self.exit_date = exit_date
        self.exit_price = exit_price
        self.exit_reason = exit_reason
        self.holding_days = (exit_date - self.entry_date).days
        self.pnl_pct = (self.entry_price - self.exit_price) / self.entry_price * 100
    
    def is_closed(self) -> bool:
        return self.exit_reason != ExitReason.STILL_OPEN


def load_contracts():
    """加载合约列表"""
    with open("binance_new_contracts_2025.json", 'r', encoding='utf-8') as f:
        contracts = json.load(f)
    
    for contract in contracts:
        contract['listing_date'] = datetime.strptime(
            contract['listing_date_str'], '%Y-%m-%d %H:%M:%S'
        )
    return contracts


def load_cached_data(symbol, listing_date):
    """从缓存加载数据"""
    end_date = datetime.now()
    
    # 加载K线
    kline_file = f"data_cache/klines/{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
    if not os.path.exists(kline_file):
        return None, None
    
    klines = pd.read_csv(kline_file)
    klines['timestamp'] = pd.to_datetime(klines['timestamp'])
    
    # 加载资金费率
    funding_file = f"data_cache/funding_rates/{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
    if os.path.exists(funding_file):
        funding_rates = pd.read_csv(funding_file)
        funding_rates['fundingTime'] = pd.to_datetime(funding_rates['fundingTime'])
    else:
        funding_rates = pd.DataFrame()
    
    return klines, funding_rates


def backtest_symbol(symbol, listing_date, klines, funding_rates, config):
    """回测单个币种"""
    if len(klines) == 0:
        return []
    
    positions = []
    current_position = None
    
    for idx, row in klines.iterrows():
        current_date = row['timestamp']
        current_price = row['close']
        
        # 检查出场
        if current_position is not None:
            pnl_pct = (current_position.entry_price - current_price) / current_position.entry_price * 100
            holding_days = (current_date - current_position.entry_date).days
            
            exit_reason = None
            if pnl_pct >= config.TAKE_PROFIT_PCT:
                exit_reason = ExitReason.TAKE_PROFIT
            elif pnl_pct <= -config.STOP_LOSS_PCT:
                exit_reason = ExitReason.STOP_LOSS
            elif holding_days >= config.MAX_HOLDING_DAYS:
                exit_reason = ExitReason.TIMEOUT
            
            if exit_reason:
                current_position.update_exit(current_date, current_price, exit_reason)
                positions.append(current_position)
                current_position = None
        
        # 检查入场
        if current_position is None:
            days_since_listing = (current_date - listing_date).days
            if days_since_listing < config.DAYS_AFTER_LISTING:
                continue
            
            lookback_start = current_date - timedelta(days=config.LOOKBACK_DAYS)
            recent_klines = klines[
                (klines['timestamp'] >= lookback_start) & 
                (klines['timestamp'] <= current_date)
            ]
            
            if len(recent_klines) < config.LOOKBACK_DAYS * 0.8:
                continue
            
            # 计算过去3天的收盘价95分位数
            price_percentile = np.percentile(recent_klines['close'], config.PRICE_PERCENTILE)
            if current_price < price_percentile:
                continue
            
            # 获取资金费率
            if len(funding_rates) > 0:
                rates_before = funding_rates[funding_rates['fundingTime'] <= current_date]
                funding_rate = rates_before.iloc[-1]['fundingRate'] if len(rates_before) > 0 else 0.0
            else:
                funding_rate = 0.0
            
            if funding_rate <= config.MIN_FUNDING_RATE:
                continue
            
            # 开仓
            current_position = Position(
                symbol=symbol,
                entry_date=current_date,
                entry_price=current_price
            )
    
    # 强制平仓未平仓的持仓
    if current_position is not None:
        last_row = klines.iloc[-1]
        current_position.update_exit(last_row['timestamp'], last_row['close'], ExitReason.TIMEOUT)
        positions.append(current_position)
    
    return positions


def analyze_results(positions):
    """分析回测结果"""
    closed_positions = [p for p in positions if p.is_closed()]
    
    if not closed_positions:
        print("没有产生任何交易")
        return
    
    # 整体指标
    total_trades = len(closed_positions)
    winning_trades = [p for p in closed_positions if p.pnl_pct > 0]
    losing_trades = [p for p in closed_positions if p.pnl_pct <= 0]
    
    win_count = len(winning_trades)
    loss_count = len(losing_trades)
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
    
    avg_pnl = sum(p.pnl_pct for p in closed_positions) / total_trades
    avg_win = sum(p.pnl_pct for p in winning_trades) / win_count if win_count > 0 else 0
    avg_loss = sum(p.pnl_pct for p in losing_trades) / loss_count if loss_count > 0 else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
    
    total_pnl = sum(p.pnl_pct for p in closed_positions)
    max_win = max(p.pnl_pct for p in closed_positions)
    max_loss = min(p.pnl_pct for p in closed_positions)
    avg_holding_days = sum(p.holding_days for p in closed_positions) / total_trades
    
    # 打印报告
    print("=" * 80)
    print("回测结果报告")
    print("=" * 80)
    print()
    print("【整体指标】")
    print(f"总交易次数: {total_trades}")
    print(f"盈利次数: {win_count} | 亏损次数: {loss_count}")
    print(f"胜率: {win_rate:.2f}%")
    print(f"平均盈亏: {avg_pnl:.2f}%")
    print(f"平均盈利: {avg_win:.2f}% | 平均亏损: {avg_loss:.2f}%")
    print(f"盈亏比: {profit_factor:.2f}")
    print(f"总盈亏: {total_pnl:.2f}%")
    print(f"最大盈利: {max_win:.2f}% | 最大亏损: {max_loss:.2f}%")
    print(f"平均持仓天数: {avg_holding_days:.1f}天")
    print()
    
    # 按出场原因统计
    exit_stats = defaultdict(lambda: {'count': 0, 'total_pnl': 0.0, 'holding_days': []})
    for pos in closed_positions:
        reason = pos.exit_reason.value
        exit_stats[reason]['count'] += 1
        exit_stats[reason]['total_pnl'] += pos.pnl_pct
        exit_stats[reason]['holding_days'].append(pos.holding_days)
    
    print("【按出场原因统计】")
    for reason, stats in exit_stats.items():
        avg_pnl = stats['total_pnl'] / stats['count']
        avg_days = sum(stats['holding_days']) / len(stats['holding_days'])
        print(f"\n{reason}:")
        print(f"  次数: {stats['count']}")
        print(f"  总盈亏: {stats['total_pnl']:.2f}%")
        print(f"  平均盈亏: {avg_pnl:.2f}%")
        print(f"  平均持仓: {avg_days:.1f}天")
    print()
    
    # 按币种统计
    symbol_stats = defaultdict(lambda: {'trades': 0, 'wins': 0, 'total_pnl': 0.0})
    for pos in closed_positions:
        symbol_stats[pos.symbol]['trades'] += 1
        symbol_stats[pos.symbol]['total_pnl'] += pos.pnl_pct
        if pos.pnl_pct > 0:
            symbol_stats[pos.symbol]['wins'] += 1
    
    symbol_list = []
    for symbol, stats in symbol_stats.items():
        stats['win_rate'] = (stats['wins'] / stats['trades'] * 100) if stats['trades'] > 0 else 0
        stats['avg_pnl'] = stats['total_pnl'] / stats['trades']
        symbol_list.append((symbol, stats))
    
    symbol_list.sort(key=lambda x: x[1]['total_pnl'], reverse=True)
    
    print("【按币种统计 - Top 20】")
    print(f"{'币种':<20} {'交易次数':<10} {'胜率':<10} {'总盈亏':<12} {'平均盈亏':<12}")
    print("-" * 80)
    for symbol, stats in symbol_list[:20]:
        print(f"{symbol:<20} {stats['trades']:<10} {stats['win_rate']:<10.2f} {stats['total_pnl']:<12.2f} {stats['avg_pnl']:<12.2f}")
    
    print()
    print("=" * 80)
    
    # 导出CSV
    records = []
    for p in closed_positions:
        records.append({
            'symbol': p.symbol,
            'entry_date': p.entry_date.strftime('%Y-%m-%d'),
            'entry_price': p.entry_price,
            'exit_date': p.exit_date.strftime('%Y-%m-%d'),
            'exit_price': p.exit_price,
            'exit_reason': p.exit_reason.value,
            'pnl_pct': round(p.pnl_pct, 2),
            'holding_days': p.holding_days,
        })
    
    df = pd.DataFrame(records)
    df.to_csv("full_backtest_results.csv", index=False, encoding='utf-8-sig')
    print(f"交易记录已导出到: full_backtest_results.csv")


def main():
    """主函数"""
    print("=" * 80)
    print("完整回测 - 248个币种")
    print("=" * 80)
    
    config = DEFAULT_CONFIG
    print(f"\n使用配置:\n{config}\n")
    
    # 加载合约
    contracts = load_contracts()
    print(f"共加载 {len(contracts)} 个合约\n")
    
    # 回测所有币种
    all_positions = []
    success_count = 0
    
    for i, contract in enumerate(contracts, 1):
        symbol = contract['symbol']
        listing_date = contract['listing_date']
        
        print(f"[{i}/{len(contracts)}] 回测 {symbol}...", end=' ')
        
        klines, funding_rates = load_cached_data(symbol, listing_date)
        
        if klines is None:
            print("无缓存数据，跳过")
            continue
        
        positions = backtest_symbol(symbol, listing_date, klines, funding_rates, config)
        all_positions.extend(positions)
        success_count += 1
        
        print(f"产生 {len(positions)} 笔交易")
    
    print(f"\n成功回测 {success_count} 个币种")
    print(f"总共产生 {len(all_positions)} 笔交易\n")
    
    # 分析结果
    analyze_results(all_positions)


if __name__ == "__main__":
    main()
