"""
检查表单验证失败原因
"""
import sys
import os
import time
import random

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium.webdriver.common.by import By
from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 检查表单验证失败原因 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            # 等待页面加载
            time.sleep(5)
            
            # 填写表单
            print("\n=== 填写表单 ===")
            first_name = bot.driver.find_element(By.NAME, "firstName")
            first_name.send_keys("Test")
            print("填写First name")
            
            last_name = bot.driver.find_element(By.NAME, "lastName")
            last_name.send_keys("User")
            print("填写Last name")
            
            email = bot.driver.find_element(By.NAME, "email")
            email.send_keys("test61693@gmail.com")
            print("填写Email")
            
            terms = bot.driver.find_element(By.ID, "terms")
            if not terms.is_selected():
                bot.driver.execute_script("arguments[0].click();", terms)
                print("勾选条款")
            
            time.sleep(2)
            
            # 检查Continue按钮状态
            print("\n=== 检查Continue按钮状态 ===")
            continue_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            print(f"visible: {continue_btn.is_displayed()}")
            print(f"enabled: {continue_btn.is_enabled()}")
            print(f"disabled属性: {continue_btn.get_attribute('disabled')}")
            print(f"aria-disabled: {continue_btn.get_attribute('aria-disabled')}")
            
            # 检查所有可能阻止提交的验证错误
            print("\n=== 查找验证错误消息 ===")
            error_selectors = [
                "[data-error]", 
                ".error", 
                "[class*='error']", 
                "[role='alert']",
                "[aria-live]",
                "[aria-describedby]",
                ".invalid",
                ":invalid",
                "[data-invalid]"
            ]
            
            for selector in error_selectors:
                try:
                    elements = bot.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        for el in elements:
                            if el.is_displayed():
                                text = el.text.strip()[:100]
                                tag = el.tag_name
                                cls = el.get_attribute('class') or ''
                                print(f"错误元素 <{tag} class='{cls}'>: {text}")
                except:
                    pass
            
            # 检查input元素的验证状态
            print("\n=== 检查输入框验证状态 ===")
            inputs = bot.driver.find_elements(By.TAG_NAME, "input")
            for inp in inputs:
                try:
                    name = inp.get_attribute('name') or ''
                    type_ = inp.get_attribute('type') or ''
                    validity = inp.get_attribute('validity') or ''
                    validation_message = inp.get_attribute('validationMessage') or ''
                    will_validate = inp.get_attribute('willValidate') or ''
                    
                    if name and type_ != 'hidden':
                        print(f"输入框 {name}:")
                        print(f"  validity: {validity[:100] if validity else 'None'}")
                        print(f"  validationMessage: {validation_message[:50] if validation_message else 'None'}")
                        print(f"  willValidate: {will_validate}")
                except:
                    pass
            
            # 检查是否有隐藏的验证消息
            print("\n=== 查找所有错误相关元素 ===")
            all_elements = bot.driver.find_elements(By.XPATH, "//*[contains(text(), 'valid') or contains(text(), 'invalid') or contains(text(), 'required') or contains(text(), 'email') or contains(text(), 'format')]")
            for el in all_elements[:10]:
                try:
                    if el.is_displayed():
                        text = el.text.strip()[:100]
                        tag = el.tag_name
                        print(f"<{tag}>: {text}")
                except:
                    pass
            
            # 检查是否有Cloudflare验证
            print("\n=== 检查Cloudflare验证 ===")
            cf_elements = bot.driver.find_elements(By.CSS_SELECTOR, 
                ".cf-turnstile, [data-sitekey], .turnstile, #cf-turnstile, iframe[title*='Turnstile'], iframe[title*='challenge']")
            if cf_elements:
                print(f"找到 {len(cf_elements)} 个Cloudflare元素")
            else:
                print("未找到Cloudflare验证元素")
            
            # 检查iframe
            iframes = bot.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"页面共有 {len(iframes)} 个iframe")
            for i, iframe in enumerate(iframes):
                try:
                    src = iframe.get_attribute("src") or ""
                    title = iframe.get_attribute("title") or ""
                    print(f"  iframe[{i}]: src={src[:80]}, title={title}")
                except:
                    pass
            
            print("\n浏览器保持打开，请查看验证状态...")
            input("按Enter关闭...")
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
