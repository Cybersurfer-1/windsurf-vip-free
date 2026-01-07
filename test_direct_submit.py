"""
直接通过JavaScript提交表单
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
    print("=== 直接表单提交测试 ===")
    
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
            print("填写First name: Test")
            
            last_name = bot.driver.find_element(By.NAME, "lastName")
            last_name.send_keys("User")
            print("填写Last name: User")
            
            email = bot.driver.find_element(By.NAME, "email")
            email.send_keys(f"test{random.randint(10000,99999)}@gmail.com")
            print("填写Email")
            
            terms = bot.driver.find_element(By.ID, "terms")
            if not terms.is_selected():
                bot.driver.execute_script("arguments[0].click();", terms)
            print("勾选条款")
            
            time.sleep(2)
            
            # 检查Continue按钮状态
            print("\n=== 提交前按钮状态 ===")
            continue_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            print(f"enabled: {continue_btn.is_enabled()}")
            print(f"disabled属性: {continue_btn.get_attribute('disabled')}")
            
            # 尝试1: 直接点击按钮
            print("\n=== 尝试1: 直接点击按钮 ===")
            try:
                bot.driver.execute_script("arguments[0].click();", continue_btn)
                print("点击成功")
            except Exception as e:
                print(f"点击失败: {e}")
            
            time.sleep(3)
            print(f"当前URL: {bot.driver.current_url}")
            
            if "verify" not in bot.driver.current_url.lower() and "email" not in bot.driver.current_url.lower():
                # 方法2: 模拟表单submit事件
                print("\n=== 尝试2: 模拟表单submit事件 ===")
                
                # 重新填写表单（页面可能刷新了）
                bot.driver.get(REGISTER_URL)
                time.sleep(5)
                
                first_name = bot.driver.find_element(By.NAME, "firstName")
                first_name.send_keys("Test")
                
                last_name = bot.driver.find_element(By.NAME, "lastName")
                last_name.send_keys("User")
                
                email = bot.driver.find_element(By.NAME, "email")
                email.send_keys(f"test2{random.randint(10000,99999)}@gmail.com")
                
                terms = bot.driver.find_element(By.ID, "terms")
                if not terms.is_selected():
                    bot.driver.execute_script("arguments[0].click();", terms)
                
                time.sleep(2)
                
                # 找到form并提交
                form = bot.driver.find_element(By.CSS_SELECTOR, "form")
                print(f"找到form: {form.get_attribute('outerHTML')[:200]}")
                
                # 直接提交表单
                print("执行表单提交...")
                bot.driver.execute_script("arguments[0].submit();", form)
                
                time.sleep(5)
                print(f"表单submit后URL: {bot.driver.current_url}")
            
            if "verify" not in bot.driver.current_url.lower() and "email" not in bot.driver.current_url.lower():
                # 方法3: 触发React的onSubmit
                print("\n=== 尝试3: 触发React onSubmit ===")
                
                bot.driver.get(REGISTER_URL)
                time.sleep(5)
                
                first_name = bot.driver.find_element(By.NAME, "firstName")
                first_name.send_keys("Test")
                
                last_name = bot.driver.find_element(By.NAME, "lastName")
                last_name.send_keys("User")
                
                email = bot.driver.find_element(By.NAME, "email")
                email.send_keys(f"test3{random.randint(10000,99999)}@gmail.com")
                
                terms = bot.driver.find_element(By.ID, "terms")
                if not terms.is_selected():
                    bot.driver.execute_script("arguments[0].click();", terms)
                
                time.sleep(2)
                
                # 触发表单提交
                result = bot.driver.execute_script("""
                    var form = document.querySelector('form');
                    if (!form) return 'no-form';
                    
                    // 查找提交按钮
                    var btn = document.querySelector('button[type="submit"]');
                    if (btn) {
                        // 创建并分发点击事件
                        var clickEvent = new MouseEvent('click', {
                            bubbles: true,
                            cancelable: true,
                            view: window
                        });
                        btn.dispatchEvent(clickEvent);
                        return 'click-dispatched';
                    }
                    
                    // 如果按钮不存在，直接提交表单
                    form.submit();
                    return 'form-submitted';
                """)
                print(f"提交结果: {result}")
                
                time.sleep(5)
                print(f"React提交后URL: {bot.driver.current_url}")
            
            # 检查最终结果
            print("\n=== 最终结果 ===")
            print(f"最终URL: {bot.driver.current_url}")
            print(f"最终标题: {bot.driver.title}")
            
            # 检查页面内容
            page_text = bot.driver.page_source.lower()
            if "verify" in page_text or "email" in page_text:
                print("✅ 页面显示邮箱验证")
            elif "onboarding" in bot.driver.current_url:
                print("✅ 跳转到onboarding页面")
            else:
                print("⚠️ 页面URL未明显变化")
            
            print("\n浏览器保持打开...")
            input("按Enter关闭...")
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
