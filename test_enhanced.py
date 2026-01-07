"""
使用增强的Chrome配置测试windsurf.com访问
"""
import sys
import os
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from config import CHROME_EXECUTABLE, CHROME_DRIVER
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 增强Chrome配置测试 ===")
    
    print(f"Chrome: {CHROME_EXECUTABLE}")
    print(f"ChromeDriver: {CHROME_DRIVER}")
    
    options = Options()
    options.binary_location = CHROME_EXECUTABLE
    
    # 基础设置
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-gpu')
    
    # 禁用可能导致超时的功能
    options.add_argument('--disable-software-rasterizer')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-background-networking')
    options.add_argument('--disable-sync')
    options.add_argument('--disable-translate')
    options.add_argument('--disable-features=site-per-process,TranslateUI')
    
    # 模拟真实浏览器
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    
    # WebGL设置
    options.add_argument('--enable-unsafe-swiftshader')
    
    # 页面加载策略 - 不等待所有资源
    options.page_load_strategy = 'none'
    
    service = Service(CHROME_DRIVER)
    driver = webdriver.Chrome(service=service, options=options)
    
    # 设置长超时
    driver.set_page_load_timeout(120)
    
    # 移除webdriver特征
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': '''
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            window.chrome = { runtime: {}, loadTimes: () => {} };
        '''
    })
    
    try:
        print("\n测试访问windsurf.com...")
        
        # 直接导航
        driver.get("https://windsurf.com")
        
        # 等待页面加载
        print("等待页面响应...")
        time.sleep(10)
        
        # 检查当前URL
        print(f"当前URL: {driver.current_url}")
        print(f"页面标题: {driver.title[:100]}")
        
        # 检查是否有Cloudflare验证
        if "cloudflare" in driver.page_source.lower():
            print("检测到Cloudflare验证页面")
        
        # 等待更长时间让验证完成
        print("等待30秒让验证完成...")
        time.sleep(30)
        
        print(f"最终URL: {driver.current_url}")
        print(f"最终标题: {driver.title[:100]}")
        
        # 检查是否还在验证页面
        if "just a moment" in driver.title.lower() or "cloudflare" in driver.page_source.lower():
            print("仍在Cloudflare验证中")
        
        print("\n浏览器保持打开...")
        input("按Enter关闭...")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
