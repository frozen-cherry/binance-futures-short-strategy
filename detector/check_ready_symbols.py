#!/usr/bin/env python3
"""
辅助工具：筛选出已经上线满N天的币种，方便决定何时运行检测
"""

import os
import sys
import json
from datetime import datetime

# 添加父目录到路径，以便导入config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DEFAULT_CONFIG


def check_ready_symbols(days_after_listing=None):
    """
    检查哪些币种已经上线满N天
    
    Args:
        days_after_listing: 上线后等待天数，如果为None则使用config中的默认值
    """
    # 使用配置中的默认值
    if days_after_listing is None:
        days_after_listing = DEFAULT_CONFIG.DAYS_AFTER_LISTING
    
    # 获取项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    contracts_file = os.path.join(project_root, "binance_new_contracts_2025.json")
    
    if not os.path.exists(contracts_file):
        print(f"❌ 文件不存在: {contracts_file}")
        print("请先运行: python get_binance_new_contracts.py")
        return
    
    with open(contracts_file, 'r', encoding='utf-8') as f:
        contracts = json.load(f)
    
    today = datetime.now()
    ready_symbols = []
    not_ready_symbols = []
    
    for contract in contracts:
        listing_date = datetime.strptime(
            contract['listing_date_str'], '%Y-%m-%d %H:%M:%S'
        )
        days_since = (today - listing_date).days
        
        if days_since >= days_after_listing:
            ready_symbols.append({
                'symbol': contract['symbol'],
                'listing_date': contract['listing_date_str'],
                'days_since': days_since
            })
        else:
            not_ready_symbols.append({
                'symbol': contract['symbol'],
                'listing_date': contract['listing_date_str'],
                'days_since': days_since,
                'days_remaining': days_after_listing - days_since
            })
    
    # 按上线时间排序
    ready_symbols.sort(key=lambda x: x['days_since'], reverse=True)
    not_ready_symbols.sort(key=lambda x: x['days_remaining'])
    
    # 输出结果
    print("=" * 80)
    print(f"币种状态检查（策略要求：上线满{days_after_listing}天）")
    print("=" * 80)
    print(f"当前时间: {today.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    print(f"✅ 已满{days_after_listing}天，可以检测的币种（{len(ready_symbols)}个）:")
    print("-" * 80)
    if ready_symbols:
        for item in ready_symbols[:20]:  # 只显示前20个
            print(f"  {item['symbol']:20s} - 上线于 {item['listing_date']} ({item['days_since']}天前)")
        if len(ready_symbols) > 20:
            print(f"  ... 还有 {len(ready_symbols) - 20} 个币种")
    else:
        print("  暂无")
    print()
    
    print(f"⏳ 未满{days_after_listing}天，还需等待的币种（{len(not_ready_symbols)}个）:")
    print("-" * 80)
    if not_ready_symbols:
        for item in not_ready_symbols[:10]:  # 只显示前10个
            print(f"  {item['symbol']:20s} - 上线于 {item['listing_date']} (还需等待 {item['days_remaining']} 天)")
        if len(not_ready_symbols) > 10:
            print(f"  ... 还有 {len(not_ready_symbols) - 10} 个币种")
    else:
        print("  暂无")
    print()
    
    print("=" * 80)
    if ready_symbols:
        print(f"💡 建议：现在可以运行检测器了！")
        print(f"   命令: python detector/monitor_signals.py --once --verbose")
    else:
        print(f"💡 建议：暂无可以检测的币种，请等待新币上线满{days_after_listing}天")
    print("=" * 80)
    
    return ready_symbols, not_ready_symbols


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='检查哪些币种已经上线满N天')
    parser.add_argument(
        '--days',
        type=int,
        default=None,
        help=f'上线后等待天数（默认使用config中的值：{DEFAULT_CONFIG.DAYS_AFTER_LISTING}天）'
    )
    
    args = parser.parse_args()
    check_ready_symbols(days_after_listing=args.days)