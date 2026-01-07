"""
测试浏览器是否能访问普通页面
"""
import sys
import os
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from auto_register import RegistrationBot
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 测试浏览器基本功能 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("✓ 浏览器启动成功")
        
        try:
            # 先测试访问百度
            print("\n测试访问百度...")
            bot.driver.get("https://www.baidu.com")
            time.sleep(3)
            print(f"百度URL: {bot.driver.current_url}")
            print(f"百度标题: {bot.driver.title[:30]}")
            
            # 再测试访问 windsurf
            print("\n测试访问windsurf...")
            bot.driver.get("https://windsurf.com")
            time.sleep(5)
            print(f"Windsurf URL: {bot.driver.current_url}")
            print(f"Windsurf 标题: {bot.driver.title[:30]}")
            
            # 最后访问注册页面
            print("\n访问注册页面...")
            bot.driver.get("https://windsurf.com/account/register")
            time.sleep(5)
            print(f"注册页面URL: {bot.driver.current_url}")
            
            print("\n浏览器保持打开，按Enter关闭...")
            input()
            
        except Exception as e:
            print(f"错误: {e}")
        finally:
            bot.cleanup()
    else:
        print("✗ 浏览器启动失败")

if __name__ == "__main__":
    main()
