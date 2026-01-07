"""
测试脚本：验证Shadow DOM和页面分析功能
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from auto_register import RegistrationBot
from config import REGISTER_URL
import logging
import time

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== Windsurf注册测试 ===")
    
    # 创建注册机器人
    bot = RegistrationBot(headless=False)
    
    # 测试启动
    print("正在启动浏览器...")
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            # 打开注册页面
            bot.driver.get(REGISTER_URL)
            print(f"已打开注册页面: {bot.driver.current_url}")
            print(f"页面标题: {bot.driver.title}")
            
            # 等待页面加载
            time.sleep(8)
            
            # 测试页面分析功能
            print("\n=== 测试页面分析功能 ===")
            bot._analyze_page_structure()
            
            # 测试Shadow DOM检测
            print("\n=== 测试Shadow DOM检测 ===")
            shadow_hosts = bot._check_shadow_dom()
            if shadow_hosts:
                print(f"发现Shadow DOM元素数量: {len(shadow_hosts)}")
            else:
                print("未发现Shadow DOM元素")
            
            # 打印当前所有iframe
            from selenium.webdriver.common.by import By
            iframes = bot.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"\n页面共有 {len(iframes)} 个iframe:")
            for i, iframe in enumerate(iframes):
                try:
                    src = iframe.get_attribute("src") or ""
                    title = iframe.get_attribute("title") or ""
                    cls = iframe.get_attribute("class") or ""
                    print(f"  iframe[{i}]: src={src[:60] if src else 'None'}, title={title}")
                except:
                    pass
            
            # 尝试点击Shadow DOM元素
            print("\n=== 尝试点击Shadow DOM元素 ===")
            bot._click_shadow_dom_element()
            
            print("\n测试完成")
            
        finally:
            # 清理
            bot.cleanup()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
