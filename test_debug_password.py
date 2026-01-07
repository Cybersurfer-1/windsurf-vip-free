"""
调试密码页面元素
"""
import sys
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 调试密码页面元素 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            time.sleep(3)
            
            # 填写基本信息
            print("\n填写基本信息...")
            first_name_input = bot.wait.until(EC.presence_of_element_located((By.NAME, "firstName")))
            first_name_input.send_keys("Test")
            
            last_name_input = bot.driver.find_element(By.NAME, "lastName")
            last_name_input.send_keys("User")
            
            email_input = bot.driver.find_element(By.NAME, "email")
            email_input.send_keys(f"test{int(time.time())}@gmail.com")
            
            # 勾选复选框
            try:
                checkbox = bot.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                if not checkbox.is_selected():
                    checkbox.click()
            except:
                print("未找到复选框")
            
            time.sleep(1)
            
            # 直接提交表单
            print("\n直接提交表单...")
            forms = bot.driver.find_elements(By.TAG_NAME, "form")
            if forms:
                bot.driver.execute_script("""
                    var form = arguments[0];
                    var event = new Event('submit', { bubbles: true, cancelable: true });
                    form.dispatchEvent(event);
                    if (!event.defaultPrevented) {
                        form.submit();
                    }
                """, forms[0])
                print("表单已提交")
            
            time.sleep(5)
            
            print(f"\n当前URL: {bot.driver.current_url}")
            
            # 等待页面稳定
            time.sleep(3)
            
            # 检查是否到达密码页面
            page_source = bot.driver.page_source.lower()
            if "password" in page_source or "create password" in page_source:
                print("✅ 到达密码页面")
                
                # 获取所有输入元素
                print("\n=== 所有输入元素 ===")
                inputs = bot.driver.find_elements(By.TAG_NAME, "input")
                print(f"找到 {len(inputs)} 个input元素:")
                for i, inp in enumerate(inputs):
                    try:
                        name = inp.get_attribute('name') or ''
                        type_ = inp.get_attribute('type') or ''
                        id_ = inp.get_attribute('id') or ''
                        placeholder = inp.get_attribute('placeholder') or ''
                        visible = inp.is_displayed()
                        print(f"  input[{i}]: name='{name}' type='{type_}' id='{id_}' placeholder='{placeholder}' visible={visible}")
                    except Exception as e:
                        print(f"  input[{i}]: 错误 - {e}")
                
                # 尝试找到密码输入框
                print("\n=== 查找密码输入框 ===")
                password_selectors = [
                    "[name='password']",
                    "[name='pwd']",
                    "[type='password']",
                    "[placeholder*='password']",
                    "[placeholder*='Password']",
                    "[placeholder*='密码']"
                ]
                
                for selector in password_selectors:
                    try:
                        elements = bot.driver.find_elements(By.CSS_SELECTOR, selector)
                        for el in elements:
                            if el.is_displayed():
                                name = el.get_attribute('name') or ''
                                placeholder = el.get_attribute('placeholder') or ''
                                print(f"找到密码输入框: {selector} -> name='{name}' placeholder='{placeholder}'")
                                break
                    except Exception as e:
                        print(f"选择器 {selector} 失败: {e}")
                
                # 检查所有可见元素
                print("\n=== 页面中的所有按钮 ===")
                buttons = bot.driver.find_elements(By.TAG_NAME, "button")
                print(f"找到 {len(buttons)} 个button元素:")
                for i, btn in enumerate(buttons):
                    try:
                        text = btn.text.strip()[:30]
                        type_ = btn.get_attribute('type') or ''
                        visible = btn.is_displayed()
                        print(f"  button[{i}]: text='{text}' type='{type_}' visible={visible}")
                    except Exception as e:
                        print(f"  button[{i}]: 错误 - {e}")
                
                # 检查所有form元素
                print("\n=== 页面中的所有表单 ===")
                forms = bot.driver.find_elements(By.TAG_NAME, "form")
                print(f"找到 {len(forms)} 个form元素:")
                for i, form in enumerate(forms):
                    try:
                        html = form.get_attribute('outerHTML')[:300]
                        print(f"  form[{i}]: {html}")
                    except Exception as e:
                        print(f"  form[{i}]: 错误 - {e}")
            else:
                print("⚠️ 未到达密码页面")
                print(f"当前页面标题: {bot.driver.title}")
                print(f"页面URL: {bot.driver.current_url}")
            
            print("\n调试完成，保持浏览器打开...")
            input("按Enter关闭...")
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
