#!/usr/bin/env python3
"""
获取币安今年上线的所有合约币种
按上线时间排序
"""

import requests
import time
from datetime import datetime
import json


def get_all_futures_symbols():
    """获取所有合约交易对"""
    url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
    response = requests.get(url)
    data = response.json()
    
    symbols = []
    for symbol_info in data['symbols']:
        if symbol_info['status'] == 'TRADING':
            symbols.append(symbol_info['symbol'])
    
    return symbols


def get_listing_date(symbol):
    """获取交易对的上线时间（通过获取最早的K线数据）"""
    url = "https://fapi.binance.com/fapi/v1/klines"
    params = {
        'symbol': symbol,
        'interval': '1d',
        'startTime': 0,  # 从最早开始
        'limit': 1
    }
    
    try:
        response = requests.get(url, params=params)
        data = response.json()
        
        if data and len(data) > 0:
            # K线数据的第一个元素是开盘时间（毫秒时间戳）
            listing_timestamp = data[0][0]
            listing_date = datetime.fromtimestamp(listing_timestamp / 1000)
            return listing_date
        else:
            return None
    except Exception as e:
        print(f"获取 {symbol} 上线时间失败: {e}")
        return None


def main():
    print("正在获取所有合约交易对...")
    symbols = get_all_futures_symbols()
    print(f"共找到 {len(symbols)} 个交易对\n")
    
    # 今年的开始时间
    current_year = datetime.now().year
    year_start = datetime(current_year, 1, 1)
    
    print(f"正在查询 {current_year} 年上线的合约...")
    new_contracts = []
    
    for i, symbol in enumerate(symbols, 1):
        print(f"进度: {i}/{len(symbols)} - 正在查询 {symbol}...", end='\r')
        
        listing_date = get_listing_date(symbol)
        
        if listing_date and listing_date >= year_start:
            new_contracts.append({
                'symbol': symbol,
                'listing_date': listing_date,
                'listing_date_str': listing_date.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 避免请求过快，稍微延迟
        time.sleep(0.1)
    
    print("\n")
    
    # 按上线时间排序
    new_contracts.sort(key=lambda x: x['listing_date'])
    
    # 输出结果
    print(f"\n{'='*80}")
    print(f"{current_year} 年上线的合约币种（共 {len(new_contracts)} 个）")
    print(f"{'='*80}\n")
    
    for i, contract in enumerate(new_contracts, 1):
        print(f"{i:3d}. {contract['symbol']:20s} - 上线时间: {contract['listing_date_str']}")
    
    # 保存到JSON文件
    output_file = f'binance_new_contracts_{current_year}.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(new_contracts, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n结果已保存到: {output_file}")
    
    # 保存到CSV文件
    csv_file = f'binance_new_contracts_{current_year}.csv'
    with open(csv_file, 'w', encoding='utf-8') as f:
        f.write("序号,币种,上线时间\n")
        for i, contract in enumerate(new_contracts, 1):
            f.write(f"{i},{contract['symbol']},{contract['listing_date_str']}\n")
    
    print(f"结果已保存到: {csv_file}")


if __name__ == "__main__":
    main()
