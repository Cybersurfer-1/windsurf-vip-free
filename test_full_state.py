"""
完整测试：捕获点击前后的所有差异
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

def capture_page_state(driver, label="State"):
    """捕获页面状态快照"""
    print(f"\n{'='*50}")
    print(f"{label}")
    print(f"{'='*50}")
    
    print(f"URL: {driver.current_url}")
    print(f"标题: {driver.title}")
    
    # 获取body文本
    body = driver.find_element(By.TAG_NAME, "body")
    print(f"\nBody文本长度: {len(body.text)} 字符")
    
    # 检查所有input
    inputs = driver.find_elements(By.TAG_NAME, "input")
    print(f"\nInput数量: {len(inputs)}")
    for inp in inputs:
        try:
            name = inp.get_attribute('name') or ''
            type_ = inp.get_attribute('type') or ''
            value = inp.get_attribute('value') or ''
            disabled = inp.get_attribute('disabled') or ''
            displayed = inp.is_displayed()
            if displayed:
                print(f"  {name} ({type_}): value='{value[:30]}...' disabled={disabled}")
        except:
            pass
    
    # 检查所有button
    buttons = driver.find_elements(By.TAG_NAME, "button")
    print(f"\nButton数量: {len(buttons)}")
    for btn in buttons:
        try:
            if btn.is_displayed():
                text = btn.text.strip()[:30]
                disabled = btn.get_attribute('disabled') or ''
                print(f"  '{text}' disabled={disabled}")
        except:
            pass
    
    # 检查所有form
    forms = driver.find_elements(By.TAG_NAME, "form")
    print(f"\nForm数量: {len(forms)}")
    for i, form in enumerate(forms):
        try:
            action = form.get_attribute('action') or ''
            method = form.get_attribute('method') or ''
            html_len = len(form.get_attribute('outerHTML') or '')
            print(f"  Form[{i}]: action={action}, method={method}, HTML长度={html_len}")
        except:
            pass
    
    # 检查aria-describedby（可能包含验证消息）
    described = driver.find_elements(By.CSS_SELECTOR, "[aria-describedby]")
    print(f"\n有aria-describedby的元素: {len(described)}")
    for el in described[:3]:
        try:
            id_ = el.get_attribute('aria-describedby') or ''
            desc_el = driver.find_element(By.ID, id_) if id_ else None
            desc_text = desc_el.text if desc_el else ''
            print(f"  {el.get_attribute('name') or el.tag_name}: aria-describedby={id_}, 内容='{desc_text[:50]}'")
        except:
            pass
    
    # 检查所有class包含error/error的元素
    error_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='error'], [class*='invalid'], [class*='Error'], [class*='Invalid']")
    visible_errors = [el for el in error_elements if el.is_displayed() and el.text.strip()]
    print(f"\n可见错误元素: {len(visible_errors)}")
    for el in visible_errors[:3]:
        try:
            text = el.text.strip()[:100]
            cls = el.get_attribute('class') or ''
            print(f"  class='{cls}': {text}")
        except:
            pass

def check_console_for_blocking(driver):
    """检查控制台是否有阻止提交的消息"""
    print(f"\n{'='*50}")
    print("控制台日志")
    print(f"{'='*50}")
    
    try:
        logs = driver.get_log('browser')
        for log in logs[:10]:
            level = log['level']
            msg = log['message'][:200]
            print(f"  [{level}] {msg}")
    except Exception as e:
        print(f"  无法获取日志: {e}")

def try_native_click(driver, button):
    """使用原生click方法"""
    print("\n尝试原生click...")
    try:
        button.click()
        return True
    except Exception as e:
        print(f"  原生click失败: {e}")
        return False

def try_js_click(driver, button):
    """使用JavaScript click"""
    print("尝试JavaScript click...")
    try:
        driver.execute_script("arguments[0].click();", button)
        return True
    except Exception as e:
        print(f"  JS click失败: {e}")
        return False

def try_mouse_events(driver, button):
    """模拟鼠标事件序列"""
    print("尝试模拟鼠标事件...")
    try:
        driver.execute_script("""
            var btn = arguments[0];
            var rect = btn.getBoundingClientRect();
            var x = rect.left + rect.width / 2;
            var y = rect.top + rect.height / 2;
            
            var types = ['mousedown', 'mouseup', 'click', 'focus', 'blur'];
            for (var type of types) {
                var evt = new MouseEvent(type, {
                    bubbles: true,
                    cancelable: true,
                    view: window,
                    clientX: x,
                    clientY: y,
                    button: 0
                });
                btn.dispatchEvent(evt);
            }
        """, button)
        return True
    except Exception as e:
        print(f"  鼠标事件失败: {e}")
        return False

def main():
    print("=== 完整测试：捕获点击前后差异 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            time.sleep(5)
            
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
                    print("已勾选隐私协议")
            except Exception as e:
                print(f"勾选复选框失败: {e}")
            
            time.sleep(1)
            
            # 点击前状态
            capture_page_state(bot.driver, "点击前状态")
            
            # 查找Continue按钮
            submit_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            print(f"\n找到Continue按钮: 显示={submit_btn.is_displayed()}, 启用={submit_btn.is_enabled()}")
            
            # 尝试多种点击方法
            click_methods = [
                lambda: try_native_click(bot.driver, submit_btn),
                lambda: try_js_click(bot.driver, submit_btn),
                lambda: try_mouse_events(bot.driver, submit_btn),
            ]
            
            for i, click_method in enumerate(click_methods):
                print(f"\n--- 尝试点击方法 {i+1} ---")
                success = click_method()
                
                time.sleep(3)
                
                # 检查URL是否变化
                current_url = bot.driver.current_url
                print(f"点击后URL: {current_url}")
                
                if current_url != "https://windsurf.com/account/register":
                    print("✅ URL已变化！")
                    break
                
                # 检查页面内容是否有任何变化
                new_body_text = bot.driver.find_element(By.TAG_NAME, "body").text
                # 重新获取按钮检查是否还在
                try:
                    buttons = bot.driver.find_elements(By.XPATH, "//button[contains(., 'Continue')]")
                    print(f"Continue按钮数量: {len(buttons)}")
                except:
                    pass
                
                if i == len(click_methods) - 1:
                    print("所有点击方法都尝试完毕")
            
            # 点击后状态
            capture_page_state(bot.driver, "点击后状态")
            check_console_for_blocking(bot.driver)
            
            # 获取网络日志
            print(f"\n{'='*50}")
            print("检查是否有XHR请求")
            print(f"{'='*50}")
            try:
                logs = bot.driver.get_log('performance')
                # 查找包含register的请求
                register_logs = [log for log in logs if 'register' in str(log).lower()]
                print(f"相关请求数: {len(register_logs)}")
                for log in register_logs[:3]:
                    print(f"  {str(log)[:200]}")
            except Exception as e:
                print(f"  无法获取性能日志: {e}")
            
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
