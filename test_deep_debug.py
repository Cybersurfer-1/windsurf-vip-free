"""
深度调试：检查Continue按钮点击后的页面状态
"""
import sys
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def check_all_validation_messages(driver):
    """检查所有验证消息"""
    print("\n=== 检查验证消息 ===")
    
    # 检查输入框的validationMessage
    inputs = driver.find_elements(By.TAG_NAME, "input")
    for inp in inputs:
        try:
            name = inp.get_attribute('name') or ''
            if name in ['firstName', 'lastName', 'email', 'agreeTOS']:
                vm = inp.get_attribute('validationMessage') or ''
                if vm:
                    print(f"  {name}: {vm}")
        except:
            pass
    
    # 检查aria-invalid
    invalids = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
    print(f"  aria-invalid元素: {len(invalids)}")
    for el in invalids[:3]:
        try:
            name = el.get_attribute('name') or el.get_attribute('id') or ''
            print(f"    {name}: {el.text[:50] if el.text else 'no text'}")
        except:
            pass

def check_console_errors(driver):
    """检查控制台错误"""
    print("\n=== 检查控制台错误 ===")
    logs = driver.get_log('browser')
    errors = [log for log in logs if log['level'] == 'SEVERE']
    
    if errors:
        for log in errors[:5]:
            print(f"  {log['message'][:100]}")
    else:
        print("  无严重错误")

def check_javascript_errors(driver):
    """检查JavaScript错误"""
    print("\n=== 检查JavaScript错误 ===")
    
    js_errors = driver.execute_script("""
        if (window.onerror) {
            return 'window.onerror is set';
        }
        return null;
    """)
    
    # 检查是否有未捕获的异常
    error_count = driver.execute_script("""
        var count = 0;
        try {
            // 检查全局错误计数器
            if (window.__jsErrors) {
                return window.__jsErrors.length;
            }
        } catch(e) {}
        return 0;
    """)
    
    print(f"  JS错误数: {error_count}")

def intercept_network_requests(driver):
    """检查是否有网络请求失败"""
    print("\n=== 检查网络请求 ===")
    
    # 尝试获取性能日志
    try:
        logs = driver.get_log('performance')
        # 筛选XHR/Fetch请求
        xhr_logs = [log for log in logs if 'XHR' in str(log) or 'Fetch' in str(log)]
        print(f"  XHR/Fetch请求数: {len(xhr_logs)}")
    except Exception as e:
        print(f"  无法获取网络日志: {e}")

def trigger_form_submit_correctly(driver):
    """正确触发表单提交"""
    print("\n=== 正确触发表单提交 ===")
    
    # 方法1: 找到Continue按钮的父表单或关联表单
    print("方法1: 查找并提交关联表单")
    
    submit_btn = driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
    
    # 获取按钮的form属性
    form_id = submit_btn.get_attribute('form')
    print(f"  按钮的form属性: '{form_id}'")
    
    if form_id:
        # 如果有form属性，找到该表单并提交
        form = driver.find_element(By.ID, form_id)
        driver.execute_script("form.submit();", form)
        time.sleep(3)
        print(f"  提交后URL: {driver.current_url}")
        return True
    
    # 方法2: 查找包含此按钮的表单
    print("方法2: 查找包含Continue按钮的表单")
    try:
        # 通过祖先元素查找
        form = submit_btn.find_element(By.XPATH, "./ancestor::form[1]")
        print(f"  找到祖先表单")
        
        # 触发表单的submit事件
        driver.execute_script("""
            var form = arguments[0];
            var event = new Event('submit', { bubbles: true, cancelable: true });
            var prevented = !form.dispatchEvent(event);
            if (prevented) {
                console.log('Submit was prevented, trying form.submit()');
                form.submit();
            }
        """, form)
        time.sleep(3)
        print(f"  提交后URL: {driver.current_url}")
        return True
    except Exception as e:
        print(f"  失败: {e}")
    
    # 方法3: 模拟完整的点击流程（mousedown -> mouseup -> click）
    print("方法3: 模拟完整鼠标点击流程")
    try:
        driver.execute_script("""
            var btn = arguments[0];
            var rect = btn.getBoundingClientRect();
            var x = rect.left + rect.width / 2;
            var y = rect.top + rect.height / 2;
            
            // 模拟完整点击序列
            var events = [
                { type: 'mousedown', x: x, y: y },
                { type: 'mouseup', x: x, y: y },
                { type: 'click', x: x, y: y },
                { type: 'focus', x: 0, y: 0 }
            ];
            
            for (var evt of events) {
                try {
                    var event = new MouseEvent(evt.type, {
                        bubbles: true,
                        cancelable: true,
                        view: window,
                        clientX: evt.x,
                        clientY: evt.y,
                        button: 0
                    });
                    btn.dispatchEvent(event);
                } catch(e) {}
            }
            
            // 尝试触发onclick
            if (btn.onclick) {
                btn.onclick();
            }
        """, submit_btn)
        time.sleep(3)
        print(f"  提交后URL: {driver.current_url}")
        return True
    except Exception as e:
        print(f"  失败: {e}")
    
    # 方法4: 使用ActionChains点击
    print("方法4: 使用ActionChains点击")
    try:
        actions = ActionChains(driver)
        actions.move_to_element(submit_btn).click().perform()
        time.sleep(3)
        print(f"  提交后URL: {driver.current_url}")
        return True
    except Exception as e:
        print(f"  失败: {e}")
    
    return False

def check_page_for_obstructions(driver):
    """检查页面是否有阻碍提交的元素"""
    print("\n=== 检查页面阻碍元素 ===")
    
    # 检查是否有模态框
    modals = driver.find_elements(By.CSS_SELECTOR, 
        "[role='dialog'], .modal, .overlay, [class*='modal'], [class*='overlay']")
    visible_modals = [m for m in modals if m.is_displayed()]
    print(f"  模态框数量: {len(visible_modals)}")
    
    # 检查是否有loading spinner
    loaders = driver.find_elements(By.CSS_SELECTOR, 
        "[class*='loading'], [class*='spinner'], [role='status']")
    visible_loaders = [l for l in loaders if l.is_displayed()]
    print(f"  loading元素: {len(visible_loaders)}")
    
    # 检查Cloudflare挑战
    cf_challenges = driver.find_elements(By.CSS_SELECTORATOR,
        "#cf-challenge-running, .challenge-running, [id*='challenge']")
    print(f"  Cloudflare挑战: {len(cf_challenges)}")

def main():
    print("=== 深度调试：检查Continue点击后的页面状态 ===")
    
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
            
            # 点击前检查
            print(f"\n点击前URL: {bot.driver.current_url}")
            check_all_validation_messages(bot.driver)
            
            # 查找Continue按钮
            submit_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            print(f"找到Continue按钮: {submit_btn.is_displayed()}, enabled: {submit_btn.is_enabled()}")
            
            # 点击
            print("\n点击Continue按钮...")
            bot.human_click(submit_btn)
            
            time.sleep(3)
            
            # 点击后检查
            print(f"\n点击后URL: {bot.driver.current_url}")
            print(f"点击后标题: {bot.driver.title}")
            
            check_all_validation_messages(bot.driver)
            check_console_errors(bot.driver)
            
            # 尝试其他提交方法
            print("\n尝试其他提交方法...")
            if trigger_form_submit_correctly(bot.driver):
                print("✅ 提交方法成功!")
            else:
                print("所有提交方法都失败")
            
            print(f"\n最终URL: {bot.driver.current_url}")
            print(f"最终标题: {bot.driver.title}")
            
            # 检查是否需要邮箱验证
            page_text = bot.driver.page_source.lower()
            if "verify" in page_text or "email" in page_text or "check your email" in page_text:
                print("\n⚠️ 需要邮箱验证")
            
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
