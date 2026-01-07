"""
使用标准Selenium测试，不使用undetected-chromedriver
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
    print("=== 标准Selenium测试 ===")
    
    print(f"Chrome: {CHROME_EXECUTABLE}")
    print(f"ChromeDriver: {CHROME_DRIVER}")
    
    options = Options()
    options.binary_location = CHROME_EXECUTABLE
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-gpu')
    
    # 移除webdriver特征
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    
    service = Service(CHROME_DRIVER)
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.set_page_load_timeout(60)
    
    try:
        # 测试百度
        print("\n测试访问百度...")
        driver.get("https://www.baidu.com")
        time.sleep(2)
        print(f"百度URL: {driver.current_url}")
        
        # 测试windsurf
        print("\n测试访问windsurf...")
        driver.get("https://windsurf.com")
        time.sleep(5)
        print(f"Windsurf URL: {driver.current_url}")
        print(f"Windsurf 标题: {driver.title[:50]}")
        
        print("\n浏览器保持打开，按Enter关闭...")
        input()
        
    except Exception as e:
        print(f"错误: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
