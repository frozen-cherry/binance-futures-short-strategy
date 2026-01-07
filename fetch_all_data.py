#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据获取脚本 - 获取所有248个币种的历史数据并缓存
"""

import os
import json
import time
import requests
from datetime import datetime
import pandas as pd


class DataFetcher:
    """币安数据获取器"""
    
    def __init__(self, cache_dir: str = "data_cache", max_retries: int = 3):
        self.cache_dir = cache_dir
        self.base_url = "https://fapi.binance.com"
        self.max_retries = max_retries
        
        # 创建缓存目录
        os.makedirs(cache_dir, exist_ok=True)
        os.makedirs(os.path.join(cache_dir, "klines"), exist_ok=True)
        os.makedirs(os.path.join(cache_dir, "funding_rates"), exist_ok=True)
    
    def _make_request(self, url: str, params: dict, retry_count: int = 0):
        """发送HTTP请求，带重试机制"""
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response
        except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
            if retry_count < self.max_retries:
                wait_time = (retry_count + 1) * 2
                print(f"  请求失败，{wait_time}秒后重试... (尝试 {retry_count + 1}/{self.max_retries})")
                time.sleep(wait_time)
                return self._make_request(url, params, retry_count + 1)
            else:
                print(f"  请求失败，已达最大重试次数: {e}")
                return None
    
    def get_klines(self, symbol: str, start_date: datetime, end_date: datetime, 
                   interval: str = '1d', use_cache: bool = True):
        """获取K线数据"""
        cache_file = os.path.join(
            self.cache_dir, "klines", 
            f"{symbol}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        )
        
        # 检查缓存
        if use_cache and os.path.exists(cache_file):
            print(f"  K线: 使用缓存")
            df = pd.read_csv(cache_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df
        
        # 从API获取
        print(f"  K线: 从API获取...", end='')
        
        start_ts = int(start_date.timestamp() * 1000)
        end_ts = int(end_date.timestamp() * 1000)
        
        all_klines = []
        current_ts = start_ts
        
        while current_ts < end_ts:
            url = f"{self.base_url}/fapi/v1/klines"
            params = {
                'symbol': symbol,
                'interval': interval,
                'startTime': current_ts,
                'endTime': end_ts,
                'limit': 1500
            }
            
            response = self._make_request(url, params)
            if response is None:
                break
            
            try:
                klines = response.json()
                if not klines:
                    break
                
                all_klines.extend(klines)
                current_ts = klines[-1][0] + 1
                time.sleep(0.1)
                
            except Exception as e:
                print(f" 失败: {e}")
                break
        
        if not all_klines:
            print(" 无数据")
            return pd.DataFrame()
        
        # 转换为DataFrame
        df = pd.DataFrame(all_klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base',
            'taker_buy_quote', 'ignore'
        ])
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
        
        # 保存缓存
        df.to_csv(cache_file, index=False)
        print(f" 成功 ({len(df)}条)")
        
        return df
    
    def get_funding_rates(self, symbol: str, start_date: datetime, end_date: datetime,
                         use_cache: bool = True):
        """获取资金费率数据"""
        cache_file = os.path.join(
            self.cache_dir, "funding_rates",
            f"{symbol}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        )
        
        # 检查缓存
        if use_cache and os.path.exists(cache_file):
            print(f"  费率: 使用缓存")
            df = pd.read_csv(cache_file)
            df['fundingTime'] = pd.to_datetime(df['fundingTime'])
            return df
        
        # 从API获取
        print(f"  费率: 从API获取...", end='')
        
        start_ts = int(start_date.timestamp() * 1000)
        end_ts = int(end_date.timestamp() * 1000)
        
        all_rates = []
        current_ts = start_ts
        
        while current_ts < end_ts:
            url = f"{self.base_url}/fapi/v1/fundingRate"
            params = {
                'symbol': symbol,
                'startTime': current_ts,
                'endTime': end_ts,
                'limit': 1000
            }
            
            response = self._make_request(url, params)
            if response is None:
                break
            
            try:
                rates = response.json()
                if not rates:
                    break
                
                all_rates.extend(rates)
                current_ts = rates[-1]['fundingTime'] + 1
                time.sleep(0.1)
                
            except Exception as e:
                print(f" 失败: {e}")
                break
        
        if not all_rates:
            print(" 无数据")
            return pd.DataFrame()
        
        # 转换为DataFrame
        df = pd.DataFrame(all_rates)
        df['fundingTime'] = pd.to_datetime(df['fundingTime'], unit='ms')
        df['fundingRate'] = df['fundingRate'].astype(float) * 100
        
        # 保存缓存
        df.to_csv(cache_file, index=False)
        print(f" 成功 ({len(df)}条)")
        
        return df


def main():
    """主函数"""
    print("=" * 80)
    print("数据获取 - 248个币种")
    print("=" * 80)
    print()
    
    # 加载合约列表
    with open("binance_new_contracts_2025.json", 'r', encoding='utf-8') as f:
        contracts = json.load(f)
    
    for contract in contracts:
        contract['listing_date'] = datetime.strptime(
            contract['listing_date_str'], '%Y-%m-%d %H:%M:%S'
        )
    
    print(f"共 {len(contracts)} 个合约\n")
    
    # 创建数据获取器
    fetcher = DataFetcher()
    end_date = datetime.now()
    
    # 统计
    success_count = 0
    failed_count = 0
    cached_count = 0
    
    # 获取所有数据
    for i, contract in enumerate(contracts, 1):
        symbol = contract['symbol']
        listing_date = contract['listing_date']
        
        print(f"[{i}/{len(contracts)}] {symbol}")
        
        try:
            # 检查是否已有缓存
            kline_cache = os.path.join(
                "data_cache/klines",
                f"{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
            )
            funding_cache = os.path.join(
                "data_cache/funding_rates",
                f"{symbol}_{listing_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
            )
            
            has_cache = os.path.exists(kline_cache) and os.path.exists(funding_cache)
            
            # 获取K线数据
            klines = fetcher.get_klines(symbol, listing_date, end_date)
            
            # 获取资金费率
            funding_rates = fetcher.get_funding_rates(symbol, listing_date, end_date)
            
            if len(klines) > 0:
                if has_cache:
                    cached_count += 1
                else:
                    success_count += 1
                print(f"  ✓ 完成\n")
            else:
                failed_count += 1
                print(f"  ✗ 失败\n")
            
        except Exception as e:
            failed_count += 1
            print(f"  ✗ 错误: {e}\n")
            continue
    
    # 打印统计
    print("=" * 80)
    print("数据获取完成")
    print("=" * 80)
    print(f"已有缓存: {cached_count} 个")
    print(f"新获取成功: {success_count} 个")
    print(f"失败: {failed_count} 个")
    print(f"总计可用: {cached_count + success_count} 个")
    print()
    print(f"数据已保存到: data_cache/ 目录")
    print(f"  - K线数据: data_cache/klines/")
    print(f"  - 资金费率: data_cache/funding_rates/")
    print()
    print("现在可以运行完整回测了:")
    print("  python run_full_backtest.py")


if __name__ == "__main__":
    main()
