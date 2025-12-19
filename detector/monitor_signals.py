#!/usr/bin/env python3
"""
交易信号监控脚本 - 定时检测并发送通知
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
from typing import Dict, List

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detector.signal_detector import SignalDetector
from detector.notifier import MacOSNotifier
from config import BacktestConfig, DEFAULT_CONFIG


class SignalMonitor:
    """信号监控器"""
    
    def __init__(self, config: BacktestConfig = None, history_file: str = None):
        """
        初始化监控器
        
        Args:
            config: 策略配置
            history_file: 历史记录文件路径
        """
        self.detector = SignalDetector(config)
        self.config = config or DEFAULT_CONFIG
        
        # 历史记录文件路径
        if history_file is None:
            history_file = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "signal_history.json"
            )
        self.history_file = history_file
        
        # 加载历史记录
        self.history = self.load_history()
    
    def load_history(self) -> Dict:
        """加载检测历史记录"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载历史记录失败: {e}")
                return {}
        return {}
    
    def save_history(self):
        """保存检测历史记录"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存历史记录失败: {e}")
    
    def is_new_signal(self, signal: Dict, price_change_threshold: float = 5.0) -> bool:
        """
        判断是否为新信号（避免重复提示）
        
        Args:
            signal: 信号字典
            price_change_threshold: 价格变化阈值（百分比），超过此值才认为是新信号
            
        Returns:
            是否为新信号
        """
        symbol = signal['symbol']
        
        # 如果历史记录中没有该币种，认为是新信号
        if symbol not in self.history:
            return True
        
        history = self.history[symbol]
        old_price = history.get('price', 0)
        new_price = signal['price']
        
        # 计算价格变化百分比
        if old_price > 0:
            price_change_pct = abs((new_price - old_price) / old_price * 100)
            # 如果价格变化超过阈值，认为是新信号
            return price_change_pct >= price_change_threshold
        
        return True
    
    def record_signal(self, signal: Dict):
        """记录信号到历史"""
        symbol = signal['symbol']
        self.history[symbol] = {
            'timestamp': signal['timestamp'],
            'price': signal['price'],
            'funding_rate': signal['funding_rate'],
            'days_since_listing': signal['days_since_listing'],
            'notified': True
        }
        self.save_history()
    
    def run_once(self, verbose: bool = False) -> List[Dict]:
        """
        运行一次检测
        
        Args:
            verbose: 是否显示详细信息
            
        Returns:
            检测到的新信号列表
        """
        if verbose:
            print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始扫描...")
        
        # 扫描所有币种
        all_signals = self.detector.scan_all_symbols()
        
        # 过滤新信号
        new_signals = []
        for signal in all_signals:
            if self.is_new_signal(signal):
                new_signals.append(signal)
        
        if verbose:
            print(f"检测到 {len(all_signals)} 个信号，其中 {len(new_signals)} 个为新信号")
        
        # 发送通知并记录
        for signal in new_signals:
            symbol = signal['symbol']
            price = signal['price']
            funding_rate = signal['funding_rate']
            days = signal['days_since_listing']
            
            # 发送macOS通知
            success = MacOSNotifier.send_trading_signal(
                symbol=symbol,
                price=price,
                funding_rate=funding_rate,
                days_since_listing=days
            )
            
            if verbose:
                status = "✓" if success else "✗"
                print(f"{status} {symbol}: ${price:.4f} (费率: {funding_rate:.4f}%, 上线{days}天)")
            
            # 记录到历史
            self.record_signal(signal)
        
        return new_signals
    
    def run_loop(self, interval_minutes: int = 60, verbose: bool = False):
        """
        持续运行监控（定时检测）
        
        Args:
            interval_minutes: 检测间隔（分钟）
            verbose: 是否显示详细信息
        """
        print("=" * 80)
        print("交易信号监控器启动")
        print("=" * 80)
        print(f"检测间隔: {interval_minutes} 分钟")
        print(f"策略配置: {self.config}")
        print(f"历史记录文件: {self.history_file}")
        print()
        
        try:
            while True:
                new_signals = self.run_once(verbose=verbose)
                
                if new_signals:
                    print(f"\n✓ 检测到 {len(new_signals)} 个新信号，已发送通知")
                else:
                    if verbose:
                        print("  未检测到新信号")
                
                print(f"\n等待 {interval_minutes} 分钟后再次检测...")
                print(f"按 Ctrl+C 停止监控\n")
                
                time.sleep(interval_minutes * 60)
                
        except KeyboardInterrupt:
            print("\n\n收到停止信号，监控器已停止")
            print(f"历史记录已保存到: {self.history_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='币安期货做空信号监控器')
    parser.add_argument(
        '--interval',
        type=int,
        default=60,
        help='检测间隔（分钟），默认60分钟'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='只运行一次检测，不循环'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='显示详细信息'
    )
    parser.add_argument(
        '--config',
        type=str,
        help='自定义配置文件路径（暂不支持，使用默认配置）'
    )
    
    args = parser.parse_args()
    
    # 初始化监控器
    monitor = SignalMonitor(config=DEFAULT_CONFIG)
    
    if args.once:
        # 只运行一次
        print("=" * 80)
        print("交易信号检测（单次运行）")
        print("=" * 80)
        print()
        
        new_signals = monitor.run_once(verbose=args.verbose)
        
        if new_signals:
            print(f"\n检测完成！发现 {len(new_signals)} 个新信号:")
            for signal in new_signals:
                print(f"  - {signal['symbol']}: ${signal['price']:.4f}")
        else:
            print("\n检测完成！未发现新信号")
    else:
        # 持续运行
        monitor.run_loop(interval_minutes=args.interval, verbose=args.verbose)


if __name__ == "__main__":
    main()
