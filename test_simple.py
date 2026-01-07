"""
使用简单配置测试windsurf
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
    print("=== 简单配置测试windsurf ===")
    
    options = Options()
    options.binary_location = CHROME_EXECUTABLE
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-software-rasterizer')
    options.add_argument('--disable-web-security')
    options.add_argument('--disable-features=IsolateOrigins,site-per-process')
    
    service = Service(CHROME_DRIVER)
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.set_page_load_timeout(60)
    
    try:
        print("\n直接访问windsurf...")
        driver.get("https://windsurf.com")
        
        for i in range(10):
            time.sleep(1)
            print(f"等待... {i+1}s URL: {driver.current_url}")
            if "windsurf" in driver.current_url:
                break
        
        print(f"\n最终URL: {driver.current_url}")
        print(f"标题: {driver.title[:50]}")
        
        # 检查是否有关闭
        try:
            print(f"窗口数量: {len(driver.window_handles)}")
        except:
            print("浏览器已关闭!")
        
        print("\n浏览器保持打开，按Enter关闭...")
        input()
        
    except Exception as e:
        print(f"错误: {e}")
    finally:
        try:
            driver.quit()
        except:
            print("浏览器已关闭")

if __name__ == "__main__":
    main()
