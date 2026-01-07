#!/usr/bin/env python3
"""
生成可视化数据 - 为网页准备JSON数据
"""

import json
import pandas as pd
from datetime import datetime
from run_full_backtest import load_contracts, load_cached_data


def generate_visualization_data():
    """生成可视化所需的数据"""
    print("正在生成可视化数据...")
    
    # 加载交易记录
    trades_df = pd.read_csv('full_backtest_results.csv')
    
    # 加载合约信息
    contracts = load_contracts()
    
    # 按币种分组
    symbols_data = {}
    
    for symbol in trades_df['symbol'].unique():
        symbol_trades = trades_df[trades_df['symbol'] == symbol]
        
        # 获取该币种的K线数据
        contract = next((c for c in contracts if c['symbol'] == symbol), None)
        if not contract:
            continue
        
        klines, _ = load_cached_data(symbol, contract['listing_date'])
        if klines is None or len(klines) == 0:
            continue
        
        # 找出该币种最后一笔交易的日期
        last_trade_date = pd.to_datetime(symbol_trades['exit_date'].max())
        
        # 确保K线数据覆盖所有交易
        klines_filtered = klines[klines['timestamp'] <= last_trade_date]
        
        # 准备K线数据（取所有数据，但限制最多200天避免文件过大）
        klines_data = []
        for _, row in klines_filtered.tail(200).iterrows():
            klines_data.append({
                'date': row['timestamp'].strftime('%Y-%m-%d'),
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
            })
        
        # 准备交易数据
        trades_data = []
        for _, trade in symbol_trades.iterrows():
            trades_data.append({
                'entry_date': trade['entry_date'],
                'entry_price': float(trade['entry_price']),
                'exit_date': trade['exit_date'],
                'exit_price': float(trade['exit_price']),
                'exit_reason': trade['exit_reason'],
                'pnl_pct': float(trade['pnl_pct']),
                'holding_days': int(trade['holding_days']),
            })
        
        # 计算该币种的统计
        total_pnl = symbol_trades['pnl_pct'].sum()
        win_count = len(symbol_trades[symbol_trades['pnl_pct'] > 0])
        win_rate = (win_count / len(symbol_trades) * 100) if len(symbol_trades) > 0 else 0
        
        symbols_data[symbol] = {
            'klines': klines_data,
            'trades': trades_data,
            'total_pnl': round(total_pnl, 2),
            'win_rate': round(win_rate, 2),
        }
    
    # 计算整体统计
    total_trades = len(trades_df)
    win_count = len(trades_df[trades_df['pnl_pct'] > 0])
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
    total_pnl = trades_df['pnl_pct'].sum()
    
    avg_win = trades_df[trades_df['pnl_pct'] > 0]['pnl_pct'].mean() if win_count > 0 else 0
    avg_loss = trades_df[trades_df['pnl_pct'] <= 0]['pnl_pct'].mean() if (total_trades - win_count) > 0 else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
    
    summary = {
        'total_trades': total_trades,
        'win_rate': round(win_rate, 2),
        'total_pnl': round(total_pnl, 2),
        'profit_factor': round(profit_factor, 2),
    }
    
    # 组合数据
    output_data = {
        'summary': summary,
        'symbols': symbols_data,
    }
    
    # 保存为JSON（用于其他用途）
    with open('backtest_data.json', 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    # 保存为JavaScript文件（供HTML使用）
    with open('backtest_data.js', 'w', encoding='utf-8') as f:
        json_str = json.dumps(output_data, ensure_ascii=False, indent=2)
        f.write(f'const BACKTEST_DATA = {json_str};\n')
    
    print(f"✅ 可视化数据已生成！")
    print(f"   - 币种数量: {len(symbols_data)}")
    print(f"   - 总交易数: {total_trades}")
    print(f"   - JSON文件: backtest_data.json")
    print(f"   - JS文件: backtest_data.js")
    print(f"\n请打开 visualization.html 查看可视化结果")


if __name__ == "__main__":
    generate_visualization_data()
