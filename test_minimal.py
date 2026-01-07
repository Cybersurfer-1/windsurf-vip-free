"""
最小配置Chrome测试
"""
import sys
import os
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from config import REGISTER_URL, CHROME_EXECUTABLE, CHROME_DRIVER
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 最小配置Chrome测试 ===")
    
    print(f"Chrome: {CHROME_EXECUTABLE}")
    print(f"ChromeDriver: {CHROME_DRIVER}")
    
    if not os.path.exists(CHROME_EXECUTABLE):
        print(f"错误: Chrome不存在")
        return
    
    # 最小配置选项
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.binary_location = CHROME_EXECUTABLE
    
    # 创建driver
    service = Service(CHROME_DRIVER)
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.set_page_load_timeout(60)
    
    try:
        print("\n正在访问页面...")
        driver.get(REGISTER_URL)
        
        time.sleep(3)
        
        print(f"URL: {driver.current_url}")
        print(f"标题: {driver.title}")
        
        # 查找输入框
        try:
            first_name = driver.find_element(By.NAME, "firstName")
            print("✓ 找到firstName输入框")
        except Exception as e:
            print(f"✗ 未找到firstName: {e}")
        
        print("\n浏览器保持打开，按Enter关闭...")
        input()
        
    except Exception as e:
        print(f"错误: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
