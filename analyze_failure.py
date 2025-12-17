#!/usr/bin/env python3
"""
快速分析脚本 - 分析为什么做空策略失效
"""

import json
import pandas as pd
from datetime import datetime
from config import BacktestConfig
from run_full_backtest import load_contracts, load_cached_data, backtest_symbol


def analyze_strategy_failure():
    """分析策略失败的原因"""
    print("=" * 80)
    print("策略失效分析")
    print("=" * 80)
    print()
    
    contracts = load_contracts()
    
    # 统计所有币种的价格表现
    price_stats = []
    
    for contract in contracts[:50]:  # 只分析前50个
        symbol = contract['symbol']
        listing_date = contract['listing_date']
        
        klines, _ = load_cached_data(symbol, listing_date)
        if klines is None or len(klines) < 30:
            continue
        
        # 计算上线后不同时期的涨跌幅
        listing_price = klines.iloc[0]['close']
        
        # 7天后
        if len(klines) > 7:
            price_7d = klines.iloc[7]['close']
            change_7d = (price_7d - listing_price) / listing_price * 100
        else:
            change_7d = None
        
        # 20天后
        if len(klines) > 20:
            price_20d = klines.iloc[20]['close']
            change_20d = (price_20d - listing_price) / listing_price * 100
        else:
            change_20d = None
        
        # 最高价
        max_price = klines['high'].max()
        max_change = (max_price - listing_price) / listing_price * 100
        
        # 最低价
        min_price = klines['low'].min()
        min_change = (min_price - listing_price) / listing_price * 100
        
        # 当前价
        current_price = klines.iloc[-1]['close']
        current_change = (current_price - listing_price) / listing_price * 100
        
        price_stats.append({
            'symbol': symbol,
            'listing_date': listing_date.strftime('%Y-%m-%d'),
            'change_7d': change_7d,
            'change_20d': change_20d,
            'max_change': max_change,
            'min_change': min_change,
            'current_change': current_change,
        })
    
    df = pd.DataFrame(price_stats)
    
    # 统计分析
    print("【价格变化统计】")
    print(f"样本数量: {len(df)}")
    print()
    
    print("上线后7天涨跌幅:")
    print(f"  平均: {df['change_7d'].mean():.2f}%")
    print(f"  中位数: {df['change_7d'].median():.2f}%")
    print(f"  上涨比例: {(df['change_7d'] > 0).sum() / len(df) * 100:.1f}%")
    print()
    
    print("上线后20天涨跌幅:")
    print(f"  平均: {df['change_20d'].mean():.2f}%")
    print(f"  中位数: {df['change_20d'].median():.2f}%")
    print(f"  上涨比例: {(df['change_20d'] > 0).sum() / len(df) * 100:.1f}%")
    print()
    
    print("历史最大涨幅:")
    print(f"  平均: {df['max_change'].mean():.2f}%")
    print(f"  中位数: {df['max_change'].median():.2f}%")
    print()
    
    print("历史最大跌幅:")
    print(f"  平均: {df['min_change'].mean():.2f}%")
    print(f"  中位数: {df['min_change'].median():.2f}%")
    print()
    
    print("当前相对上线价涨跌:")
    print(f"  平均: {df['current_change'].mean():.2f}%")
    print(f"  中位数: {df['current_change'].median():.2f}%")
    print(f"  上涨比例: {(df['current_change'] > 0).sum() / len(df) * 100:.1f}%")
    print()
    
    # 结论
    print("=" * 80)
    print("分析结论")
    print("=" * 80)
    
    avg_max_up = df['max_change'].mean()
    avg_max_down = abs(df['min_change'].mean())
    
    print(f"\n1. 新币平均最大涨幅: {avg_max_up:.1f}%")
    print(f"2. 新币平均最大跌幅: {avg_max_down:.1f}%")
    print(f"3. 涨跌比: {avg_max_up / avg_max_down:.2f}")
    
    if avg_max_up > avg_max_down * 1.5:
        print("\n⚠️ 结论: 新币整体呈上涨趋势，做空策略天然劣势！")
        print("   建议: 考虑做多策略或双向策略")
    
    # 导出详细数据
    df.to_csv('price_analysis.csv', index=False, encoding='utf-8-sig')
    print(f"\n详细数据已导出到: price_analysis.csv")


if __name__ == "__main__":
    analyze_strategy_failure()
