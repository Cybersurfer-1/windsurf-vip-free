"""
简单Chrome测试 - 使用便携版Chrome
"""
import sys
import os
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 简单Chrome测试 - 便携版 ===")
    
    # 便携版Chrome路径
    chrome_path = os.path.join(os.getcwd(), "chrome", "chrome.exe")
    chromedriver_path = os.path.join(os.getcwd(), "chrome", "chromedriver.exe")
    user_data_dir = os.path.join(os.getcwd(), "chrome", "userdata")
    
    print(f"Chrome: {chrome_path}")
    print(f"ChromeDriver: {chromedriver_path}")
    print(f"UserData: {user_data_dir}")
    
    if not os.path.exists(chrome_path):
        print(f"错误: 便携版Chrome不存在")
        return
    
    # 创建Chrome选项
    options = Options()
    options.binary_location = chrome_path
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument(f'--user-data-dir={user_data_dir}')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-logging')
    options.add_argument('--disable-background-networking')
    options.add_argument('--disable-sync')
    options.add_argument('--disable-translate')
    
    # 移除webdriver特征
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    
    # 创建driver
    if os.path.exists(chromedriver_path):
        print("使用本地ChromeDriver")
        service = Service(chromedriver_path)
        driver = webdriver.Chrome(service=service, options=options)
    else:
        print("使用系统ChromeDriver")
        driver = webdriver.Chrome(options=options)
    
    driver.set_page_load_timeout(60)
    
    try:
        print("\n浏览器已打开，正在访问注册页面...")
        
        # 使用execute_script访问页面，绕过Selenium的页面加载等待
        driver.execute_script(f"window.location.href = '{REGISTER_URL}'")
        
        print(f"页面URL: {driver.current_url}")
        print(f"页面标题: {driver.title}")
        
        # 等待页面加载
        time.sleep(5)
        
        print(f"\n最终URL: {driver.current_url}")
        print(f"最终标题: {driver.title}")
        
        # 查找输入框
        print("\n查找页面元素...")
        try:
            first_name = driver.find_element(By.NAME, "firstName")
            print(f"✓ 找到firstName输入框")
        except Exception as e:
            print(f"✗ 未找到firstName: {e}")
        
        print("\n测试完成！浏览器将保持打开状态")
        input("按Enter关闭浏览器...")
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            driver.quit()
        except:
            pass

if __name__ == "__main__":
    main()
