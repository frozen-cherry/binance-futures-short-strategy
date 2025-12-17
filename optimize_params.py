#!/usr/bin/env python3
"""
参数优化脚本 - 测试多种参数组合找出最优策略
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
from itertools import product
from config import BacktestConfig
from run_full_backtest import load_contracts, load_cached_data, backtest_symbol


def run_single_config(config, contracts):
    """运行单个配置的回测"""
    all_positions = []
    
    for contract in contracts:
        symbol = contract['symbol']
        listing_date = contract['listing_date']
        
        klines, funding_rates = load_cached_data(symbol, listing_date)
        if klines is None:
            continue
        
        positions = backtest_symbol(symbol, listing_date, klines, funding_rates, config)
        all_positions.extend(positions)
    
    return all_positions


def calculate_metrics(positions):
    """计算回测指标"""
    closed_positions = [p for p in positions if p.is_closed()]
    
    if not closed_positions:
        return {
            'total_trades': 0,
            'win_rate': 0,
            'avg_pnl': 0,
            'total_pnl': 0,
            'profit_factor': 0,
            'sharpe_ratio': 0,
        }
    
    total_trades = len(closed_positions)
    winning_trades = [p for p in closed_positions if p.pnl_pct > 0]
    
    win_count = len(winning_trades)
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
    
    avg_pnl = sum(p.pnl_pct for p in closed_positions) / total_trades
    total_pnl = sum(p.pnl_pct for p in closed_positions)
    
    # 盈亏比
    avg_win = sum(p.pnl_pct for p in winning_trades) / win_count if win_count > 0 else 0
    losing_trades = [p for p in closed_positions if p.pnl_pct <= 0]
    avg_loss = sum(p.pnl_pct for p in losing_trades) / len(losing_trades) if losing_trades else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
    
    # 夏普比率
    returns = [p.pnl_pct for p in closed_positions]
    if len(returns) >= 2:
        std_return = np.std(returns)
        sharpe_ratio = avg_pnl / std_return if std_return != 0 else 0
    else:
        sharpe_ratio = 0
    
    return {
        'total_trades': total_trades,
        'win_rate': round(win_rate, 2),
        'avg_pnl': round(avg_pnl, 2),
        'total_pnl': round(total_pnl, 2),
        'profit_factor': round(profit_factor, 2),
        'sharpe_ratio': round(sharpe_ratio, 4),
        'avg_win': round(avg_win, 2),
        'avg_loss': round(avg_loss, 2),
    }


def optimize_parameters():
    """参数优化主函数"""
    print("=" * 80)
    print("参数优化 - 测试多种组合")
    print("=" * 80)
    print()
    
    # 加载合约
    contracts = load_contracts()
    
    # 定义参数搜索空间（精简版，避免组合爆炸）
    param_grid = {
        'DAYS_AFTER_LISTING': [15, 20, 25],
        'PRICE_PERCENTILE': [88.0, 90.0, 92.0, 95.0],
        'TAKE_PROFIT_PCT': [15.0, 18.0, 20.0, 22.0],
        'STOP_LOSS_PCT': [7.0, 8.0, 9.0, 10.0],
        'MAX_HOLDING_DAYS': [20, 25, 30],
    }
    
    # 固定参数
    fixed_params = {
        'LOOKBACK_DAYS': 20,
        'MIN_FUNDING_RATE': 0.0,
    }
    
    # 生成所有组合
    param_names = list(param_grid.keys())
    param_values = [param_grid[name] for name in param_names]
    combinations = list(product(*param_values))
    
    total_combinations = len(combinations)
    print(f"总共 {total_combinations} 种参数组合\n")
    
    results = []
    
    for i, values in enumerate(combinations, 1):
        params = dict(zip(param_names, values))
        params.update(fixed_params)
        
        # 创建配置
        config = BacktestConfig(**params)
        
        print(f"[{i}/{total_combinations}] 测试: "
              f"上线{params['DAYS_AFTER_LISTING']}天, "
              f"分位{params['PRICE_PERCENTILE']}, "
              f"止盈{params['TAKE_PROFIT_PCT']}%, "
              f"止损{params['STOP_LOSS_PCT']}%, "
              f"超时{params['MAX_HOLDING_DAYS']}天", end=' ')
        
        # 运行回测
        positions = run_single_config(config, contracts)
        
        # 计算指标
        metrics = calculate_metrics(positions)
        
        print(f"-> 交易{metrics['total_trades']}笔, "
              f"胜率{metrics['win_rate']}%, "
              f"总盈亏{metrics['total_pnl']}%, "
              f"夏普{metrics['sharpe_ratio']}")
        
        # 保存结果
        result = {**params, **metrics}
        results.append(result)
    
    # 转换为DataFrame
    df = pd.DataFrame(results)
    
    # 按不同指标排序
    print("\n" + "=" * 80)
    print("优化结果")
    print("=" * 80)
    
    # 按夏普比率排序
    print("\n【按夏普比率排序 - Top 10】")
    top_sharpe = df.nlargest(10, 'sharpe_ratio')
    print(top_sharpe[['DAYS_AFTER_LISTING', 'PRICE_PERCENTILE', 'TAKE_PROFIT_PCT', 
                      'STOP_LOSS_PCT', 'MAX_HOLDING_DAYS', 'total_trades', 'win_rate', 
                      'total_pnl', 'profit_factor', 'sharpe_ratio']].to_string(index=False))
    
    # 按总盈亏排序
    print("\n【按总盈亏排序 - Top 10】")
    top_pnl = df.nlargest(10, 'total_pnl')
    print(top_pnl[['DAYS_AFTER_LISTING', 'PRICE_PERCENTILE', 'TAKE_PROFIT_PCT', 
                   'STOP_LOSS_PCT', 'MAX_HOLDING_DAYS', 'total_trades', 'win_rate', 
                   'total_pnl', 'profit_factor', 'sharpe_ratio']].to_string(index=False))
    
    # 按盈亏比排序
    print("\n【按盈亏比排序 - Top 10】")
    top_pf = df.nlargest(10, 'profit_factor')
    print(top_pf[['DAYS_AFTER_LISTING', 'PRICE_PERCENTILE', 'TAKE_PROFIT_PCT', 
                  'STOP_LOSS_PCT', 'MAX_HOLDING_DAYS', 'total_trades', 'win_rate', 
                  'total_pnl', 'profit_factor', 'sharpe_ratio']].to_string(index=False))
    
    # 导出完整结果
    df.to_csv('optimization_results.csv', index=False, encoding='utf-8-sig')
    print(f"\n完整结果已导出到: optimization_results.csv")
    
    # 显示最优参数
    best_idx = df['sharpe_ratio'].idxmax()
    best_params = df.loc[best_idx]
    
    print("\n" + "=" * 80)
    print("推荐的最优参数（基于夏普比率）")
    print("=" * 80)
    print(f"DAYS_AFTER_LISTING = {int(best_params['DAYS_AFTER_LISTING'])}")
    print(f"PRICE_PERCENTILE = {best_params['PRICE_PERCENTILE']}")
    print(f"TAKE_PROFIT_PCT = {best_params['TAKE_PROFIT_PCT']}")
    print(f"STOP_LOSS_PCT = {best_params['STOP_LOSS_PCT']}")
    print(f"MAX_HOLDING_DAYS = {int(best_params['MAX_HOLDING_DAYS'])}")
    print()
    print(f"预期表现:")
    print(f"  交易次数: {int(best_params['total_trades'])}")
    print(f"  胜率: {best_params['win_rate']}%")
    print(f"  总盈亏: {best_params['total_pnl']}%")
    print(f"  盈亏比: {best_params['profit_factor']}")
    print(f"  夏普比率: {best_params['sharpe_ratio']}")


if __name__ == "__main__":
    optimize_parameters()
