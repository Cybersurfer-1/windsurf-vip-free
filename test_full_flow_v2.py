"""
修复版本的完整注册流程测试
关键修复：Continue按钮不在表单内，需要直接点击
"""
import sys
import time
import random

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def find_continue_button(driver):
    """查找Continue按钮（支持多种方式）"""
    print("\n查找Continue按钮...")
    
    # 方法1: 通过文本和类型查找
    selectors = [
        "//button[contains(., 'Continue') and (@type='submit' or not(@type))]",
        "//button[@type='submit']",
        "button[type='submit']",
        "[data-testid='submit-button']"
    ]
    
    for selector in selectors:
        try:
            if selector.startswith("//"):
                elements = driver.find_elements(By.XPATH, selector)
            else:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
            
            for el in elements:
                if el.is_displayed() and el.is_enabled():
                    text = el.text.strip().lower()
                    if 'continue' in text or el.get_attribute('type') == 'submit':
                        print(f"  通过 '{selector}' 找到按钮")
                        return el
        except Exception as e:
            print(f"  选择器 '{selector}' 失败: {e}")
    
    # 方法2: JavaScript查找
    print("  使用JavaScript查找...")
    btn = driver.execute_script("""
        var buttons = document.querySelectorAll('button');
        for (var btn of buttons) {
            if (btn.offsetParent !== null && 
                !btn.disabled &&
                btn.innerText && 
                btn.innerText.toLowerCase().includes('continue')) {
                return btn;
            }
        }
        
        var submits = document.querySelectorAll('[type="submit"]');
        for (var el of submits) {
            if (el.offsetParent !== null && !el.disabled) {
                return el;
            }
        }
        
        return null;
    """)
    
    if btn:
        print("  通过JavaScript找到按钮")
        return btn
    
    print("  未找到Continue按钮")
    return None

def click_continue_button(driver, button):
    """点击Continue按钮（使用多种策略）"""
    print("点击Continue按钮...")
    
    # 策略1: 直接JavaScript点击
    print("  策略1: JavaScript点击")
    try:
        driver.execute_script("arguments[0].click();", button)
        time.sleep(3)
        return True
    except Exception as e:
        print(f"    失败: {e}")
    
    # 策略2: 模拟鼠标事件
    print("  策略2: 模拟鼠标事件")
    try:
        driver.execute_script("""
            var btn = arguments[0];
            var rect = btn.getBoundingClientRect();
            var x = rect.left + rect.width / 2;
            var y = rect.top + rect.height / 2;
            
            var events = ['mousedown', 'mouseup', 'click'];
            for (var eventName of events) {
                var evt = new MouseEvent(eventName, {
                    bubbles: true,
                    cancelable: true,
                    view: window,
                    clientX: x,
                    clientY: y
                });
                btn.dispatchEvent(evt);
            }
        """, button)
        time.sleep(3)
        return True
    except Exception as e:
        print(f"    失败: {e}")
    
    return False

def main():
    print("=== 完整注册流程测试 - 修复版本 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            # 等待页面加载
            time.sleep(5)
            
            status = bot.check_url_status()
            if not status:
                print("页面状态检查失败")
                return
            
            # 步骤1：填写First name
            print("\n=== 步骤1：填写First name ===")
            first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma"]
            first_name = random.choice(first_names)
            
            first_name_input = bot.wait.until(
                EC.presence_of_element_located((By.NAME, "firstName"))
            )
            bot.human_type(first_name_input, first_name)
            print(f"First name: {first_name}")
            
            # 步骤2：填写Last name
            print("\n=== 步骤2：填写Last name ===")
            last_names = ["Smith", "Johnson", "Brown", "Davis", "Wilson"]
            last_name = random.choice(last_names)
            
            last_name_input = bot.wait.until(
                EC.presence_of_element_located((By.NAME, "lastName"))
            )
            bot.human_type(last_name_input, last_name)
            print(f"Last name: {last_name}")
            
            # 步骤3：填写Email
            print("\n=== 步骤3：填写Email ===")
            test_email = f"test{random.randint(10000,99999)}@gmail.com"
            email_input = bot.wait.until(
                EC.presence_of_element_located((By.NAME, "email"))
            )
            bot.human_type(email_input, test_email)
            print(f"Email: {test_email}")
            
            # 步骤4：勾选隐私协议
            print("\n=== 步骤4：勾选隐私协议 ===")
            try:
                checkbox = bot.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                if not checkbox.is_selected():
                    bot.human_click(checkbox)
                    print("隐私协议已勾选")
            except Exception as e:
                print(f"勾选失败: {e}")
            
            time.sleep(1)
            
            # 步骤5：点击Continue按钮
            print("\n=== 步骤5：点击Continue按钮 ===")
            continue_btn = find_continue_button(bot.driver)
            
            if continue_btn:
                if click_continue_button(bot.driver, continue_btn):
                    print("Continue按钮点击成功")
                else:
                    print("所有点击策略都失败")
                    return
            else:
                print("未找到Continue按钮")
                return
            
            time.sleep(3)
            
            print(f"\n提交后URL: {bot.driver.current_url}")
            print(f"提交后标题: {bot.driver.title}")
            
            # 检查页面变化
            if "password" in bot.driver.current_url.lower():
                print("✅ 跳转到密码页面")
            elif "/register" in bot.driver.current_url:
                # 检查是否需要邮箱验证
                page_source = bot.driver.page_source.lower()
                if "verify" in page_source or "email" in page_source or "code" in page_source:
                    print("⚠️ 可能需要邮箱验证")
                else:
                    print("⚠️ 页面URL未明显变化")
            
            print("\n测试完成，保持浏览器打开...")
            input("按Enter关闭...")
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
