#!/usr/bin/env python3
"""
macOS通知模块 - 发送系统桌面通知
使用macOS原生的osascript命令，无需额外依赖
"""

import subprocess
import os


class MacOSNotifier:
    """macOS系统通知器"""
    
    @staticmethod
    def send_notification(title: str, message: str, subtitle: str = "") -> bool:
        """
        发送macOS系统通知
        
        Args:
            title: 通知标题
            message: 通知内容
            subtitle: 副标题（可选）
            
        Returns:
            是否发送成功
        """
        try:
            # 使用osascript发送macOS通知
            script = f'''
            display notification "{message}" with title "{title}" subtitle "{subtitle}"
            '''
            
            subprocess.run(
                ['osascript', '-e', script],
                check=True,
                capture_output=True
            )
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"发送通知失败: {e}")
            return False
        except Exception as e:
            print(f"发送通知异常: {e}")
            return False
    
    @staticmethod
    def send_trading_signal(symbol: str, price: float, funding_rate: float, 
                           days_since_listing: int) -> bool:
        """
        发送交易信号通知
        
        Args:
            symbol: 币种符号
            price: 当前价格
            funding_rate: 资金费率
            days_since_listing: 上线天数
            
        Returns:
            是否发送成功
        """
        title = "交易信号提醒"
        subtitle = f"{symbol} - 做空信号"
        message = (
            f"价格: ${price:.4f}\n"
            f"资金费率: {funding_rate:.4f}%\n"
            f"上线天数: {days_since_listing} 天\n"
            f"建议操作: 做空"
        )
        
        return MacOSNotifier.send_notification(title, message, subtitle)
    
    @staticmethod
    def test_notification() -> bool:
        """测试通知功能"""
        return MacOSNotifier.send_notification(
            "测试通知",
            "如果您看到这条消息，说明通知功能正常工作",
            "交易信号检测系统"
        )


def main():
    """测试函数"""
    print("测试macOS通知功能...")
    
    # 测试基本通知
    print("\n1. 发送基本通知...")
    result = MacOSNotifier.test_notification()
    print(f"   结果: {'成功' if result else '失败'}")
    
    # 测试交易信号通知
    print("\n2. 发送交易信号通知...")
    result = MacOSNotifier.send_trading_signal(
        symbol="BTCUSDT",
        price=50000.0,
        funding_rate=0.01,
        days_since_listing=5
    )
    print(f"   结果: {'成功' if result else '失败'}")
    
    print("\n测试完成！")


if __name__ == "__main__":
    main()
