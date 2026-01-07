"""
调试windsurf页面结构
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

def main():
    print("=== 调试windsurf页面结构 ===")
    
    options = Options()
    options.binary_location = CHROME_EXECUTABLE
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-gpu')
    options.add_argument('--enable-unsafe-swiftshader')
    options.page_load_strategy = 'none'
    
    service = Service(CHROME_DRIVER)
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(120)
    
    try:
        print("\n访问windsurf注册页面...")
        driver.get("https://windsurf.com/account/register")
        
        # 等待页面加载
        print("等待10秒...")
        time.sleep(10)
        
        print(f"\n当前URL: {driver.current_url}")
        print(f"页面标题: {driver.title}")
        
        # 检查页面状态
        ready_state = driver.execute_script("return document.readyState")
        print(f"文档就绪状态: {ready_state}")
        
        # 检查所有输入元素
        print("\n=== 所有输入元素 ===")
        inputs = driver.find_elements(By.TAG_NAME, "input")
        print(f"找到 {len(inputs)} 个input元素:")
        for i, inp in enumerate(inputs):
            try:
                name = inp.get_attribute('name') or ''
                type_ = inp.get_attribute('type') or ''
                id_ = inp.get_attribute('id') or ''
                placeholder = inp.get_attribute('placeholder') or ''
                visible = inp.is_displayed()
                print(f"  input[{i}]: name='{name}' type='{type_}' id='{id_}' placeholder='{placeholder}' visible={visible}")
            except:
                print(f"  input[{i}]: 无法获取信息")
        
        # 检查所有表单
        print("\n=== 所有表单 ===")
        forms = driver.find_elements(By.TAG_NAME, "form")
        print(f"找到 {len(forms)} 个form元素:")
        for i, form in enumerate(forms):
            try:
                action = form.get_attribute('action') or ''
                id_ = form.get_attribute('id') or ''
                class_ = form.get_attribute('class') or ''
                inputs_in_form = form.find_elements(By.TAG_NAME, "input")
                print(f"  form[{i}]: action='{action}' id='{id_}' class='{class_}'")
                print(f"         包含 {len(inputs_in_form)} 个input元素")
            except:
                print(f"  form[{i}]: 无法获取信息")
        
        # 检查所有按钮
        print("\n=== 所有按钮 ===")
        buttons = driver.find_elements(By.TAG_NAME, "button")
        print(f"找到 {len(buttons)} 个button元素:")
        for i, btn in enumerate(buttons):
            try:
                text = btn.text.strip()[:30]
                type_ = btn.get_attribute('type') or ''
                class_ = btn.get_attribute('class') or ''
                visible = btn.is_displayed()
                enabled = btn.is_enabled()
                print(f"  button[{i}]: text='{text}' type='{type_}' visible={visible} enabled={enabled}")
            except:
                print(f"  button[{i}]: 无法获取信息")
        
        # 检查是否存在iframe
        print("\n=== 所有iframe ===")
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        print(f"找到 {len(iframes)} 个iframe元素:")
        for i, iframe in enumerate(iframes):
            try:
                src = iframe.get_attribute('src') or ''
                title = iframe.get_attribute('title') or ''
                style = iframe.get_attribute('style') or ''
                print(f"  iframe[{i}]: src='{src[:80]}' title='{title}'")
            except:
                print(f"  iframe[{i}]: 无法获取信息")
        
        # 检查页面是否有Cloudflare相关内容
        print("\n=== 页面内容检查 ===")
        page_source = driver.page_source.lower()
        if "cloudflare" in page_source:
            print("检测到Cloudflare相关内容")
        if "turnstile" in page_source:
            print("检测到Turnstile相关内容")
        if "challenge" in page_source:
            print("检测到Challenge相关内容")
        
        # 检查是否有React/Vue等框架的加载标记
        if "react" in page_source or "vue" in page_source:
            print("检测到前端框架内容")
        
        # 尝试查找包含"name"的input
        print("\n=== 查找name相关输入框 ===")
        name_selectors = [
            "[name='firstName']", "[name='lastName']", "[name='email']",
            "[name='first_name']", "[name='last_name']", "[name='mail']",
            "[id='firstName']", "[id='lastName']", "[id='email']",
            "[placeholder*='first']", "[placeholder*='First']",
            "[placeholder*='email']", "[placeholder*='Email']"
        ]
        
        for selector in name_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    for el in elements:
                        if el.is_displayed():
                            name = el.get_attribute('name') or ''
                            placeholder = el.get_attribute('placeholder') or ''
                            print(f"  找到: {selector} -> name='{name}' placeholder='{placeholder}'")
            except:
                pass
        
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
