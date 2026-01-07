"""
详细调试表单提交机制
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

def check_validation_errors(driver):
    """检查表单验证错误"""
    print("\n=== 检查验证错误 ===")
    
    error_selectors = [
        "[data-error]",
        ".error",
        "[class*='error']",
        "[class*='invalid']",
        "[role='alert']",
        ".amplify-field--error",
        "[data-invalid]"
    ]
    
    found_errors = False
    for selector in error_selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in elements:
                if el.is_displayed() and el.text.strip():
                    text = el.text.strip()[:100]
                    tag = el.tag_name
                    cls = el.get_attribute('class') or ''
                    print(f"  错误元素 <{tag} class='{cls}'>: {text}")
                    found_errors = True
        except Exception as e:
            print(f"  选择器 {selector} 检查失败: {e}")
    
    if not found_errors:
        print("  未发现验证错误")
    
    return found_errors

def check_input_validation(driver):
    """检查输入框的验证状态"""
    print("\n=== 检查输入框验证状态 ===")
    
    input_names = ["firstName", "lastName", "email", "agreeTOS"]
    
    for name in input_names:
        try:
            inp = driver.find_element(By.NAME, name)
            if inp.is_displayed():
                validity = inp.get_attribute('validity') or ''
                validation_message = inp.get_attribute('validationMessage') or ''
                will_validate = inp.get_attribute('willValidate') or ''
                required = inp.get_attribute('required') or ''
                
                print(f"  输入框 {name}:")
                print(f"    required: {required}")
                print(f"    validationMessage: {validation_message[:50] if validation_message else 'None'}")
                
                # 检查父元素是否有错误类
                try:
                    parent = inp.find_element(By.XPATH, "./..")
                    parent_class = parent.get_attribute('class') or ''
                    if 'error' in parent_class.lower() or 'invalid' in parent_class.lower():
                        print(f"    父元素有错误类: {parent_class}")
                except:
                    pass
        except Exception as e:
            print(f"  输入框 {name}: 未找到或错误 - {e}")

def check_form_submit_mechanism(driver):
    """检查表单提交机制"""
    print("\n=== 检查表单提交机制 ===")
    
    # 检查表单元素
    forms = driver.find_elements(By.TAG_NAME, "form")
    print(f"找到 {len(forms)} 个表单")
    
    for i, form in enumerate(forms):
        try:
            html = form.get_attribute('outerHTML')[:500]
            action = form.get_attribute('action') or ''
            method = form.get_attribute('method') or ''
            id_ = form.get_attribute('id') or ''
            
            print(f"\n  表单[{i}]:")
            print(f"    id: {id_}")
            print(f"    action: {action}")
            print(f"    method: {method}")
            print(f"    HTML: {html}...")
            
            # 检查表单内的submit按钮
            submit_btns = form.find_elements(By.CSS_SELECTOR, "[type='submit'], button[type='submit']")
            print(f"    提交按钮数量: {len(submit_btns)}")
            for btn in submit_btns:
                text = btn.text.strip()[:30]
                disabled = btn.get_attribute('disabled')
                print(f"      按钮: text='{text}', disabled={disabled}")
        except Exception as e:
            print(f"  表单[{i}] 错误: {e}")
    
    # 检查表单外的Continue按钮
    print("\n=== 检查表单外的Continue按钮 ===")
    continue_btns = driver.find_elements(By.XPATH, "//button[contains(., 'Continue')]")
    print(f"找到 {len(continue_btns)} 个Continue按钮")
    for btn in continue_btns:
        try:
            if btn.is_displayed():
                text = btn.text.strip()[:30]
                disabled = btn.is_enabled()
                btn_type = btn.get_attribute('type') or ''
                form_id = btn.get_attribute('form') or ''
                print(f"  可见按钮: text='{text}', type='{btn_type}', form='{form_id}', enabled={disabled}")
        except:
            pass
    
    # 检查是否有JavaScript事件监听器
    print("\n=== 检查表单提交事件 ===")
    form_info = driver.execute_script("""
        var forms = document.querySelectorAll('form');
        var results = [];
        
        for (var i = 0; i < forms.length; i++) {
            var form = forms[i];
            var hasSubmitHandler = false;
            
            // 检查onsubmit属性
            if (form.onsubmit) {
                hasSubmitHandler = true;
            }
            
            // 尝试检测事件监听器
            var listeners = [];
            if (form._events) {
                listeners = form._events;
            }
            
            results.push({
                index: i,
                action: form.action,
                method: form.method,
                hasOnsubmit: !!form.onsubmit,
                innerHTML_length: form.innerHTML.length
            });
        }
        
        return results;
    """)
    
    for info in form_info:
        print(f"  表单[{info['index']}]: action={info['action']}, hasOnsubmit={info['hasOnsubmit']}")

def simulate_proper_form_submit(driver):
    """模拟正确的表单提交流程"""
    print("\n=== 模拟正确表单提交 ===")
    
    # 方法1: 找到关联表单的submit按钮
    print("\n方法1: 点击关联表单的submit按钮")
    
    # 找到所有表单
    forms = driver.find_elements(By.TAG_NAME, "form")
    
    for i, form in enumerate(forms):
        try:
            # 查找表单内的submit按钮
            submit_btn = form.find_element(By.CSS_SELECTOR, "[type='submit'], button[type='submit']")
            
            if submit_btn and submit_btn.is_displayed():
                print(f"  找到表单[{i}]的提交按钮")
                
                # 检查按钮是否被禁用
                disabled = submit_btn.get_attribute('disabled')
                print(f"    按钮disabled: {disabled}")
                
                if disabled:
                    print("    按钮被禁用，需要先解决验证问题")
                    continue
                
                # 移除disabled属性并点击
                driver.execute_script("arguments[0].removeAttribute('disabled');", submit_btn)
                time.sleep(0.5)
                
                # 点击按钮
                driver.execute_script("arguments[0].click();", submit_btn)
                print("    已点击提交按钮")
                
                time.sleep(3)
                print(f"    新URL: {driver.current_url}")
                
                if driver.current_url != "https://windsurf.com/account/register?":
                    return True
                    
        except Exception as e:
            print(f"  方法1失败: {e}")
    
    # 方法2: 直接触发表单的submit事件
    print("\n方法2: 直接触发表单submit事件")
    try:
        for form in forms:
            # 触发submit事件
            driver.execute_script("""
                var form = arguments[0];
                var event = new Event('submit', { bubbles: true, cancelable: true });
                var prevented = !form.dispatchEvent(event);
                if (!prevented) {
                    console.log('Submit event not prevented, calling form.submit()');
                    form.submit();
                } else {
                    console.log('Submit event was prevented');
                }
            """, form)
            
            time.sleep(3)
            print(f"  提交后URL: {driver.current_url}")
            
            if driver.current_url != "https://windsurf.com/account/register?":
                return True
    except Exception as e:
        print(f"  方法2失败: {e}")
    
    return False

def main():
    print("=== 详细调试表单提交机制 ===")
    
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
            
            # 检查验证状态
            check_validation_errors(bot.driver)
            check_input_validation(bot.driver)
            
            # 检查表单提交机制
            check_form_submit_mechanism(bot.driver)
            
            # 模拟正确表单提交
            success = simulate_proper_form_submit(bot.driver)
            
            if success:
                print("\n✅ 表单提交成功！")
            else:
                print("\n⚠️ 表单提交失败")
            
            print(f"\n最终URL: {bot.driver.current_url}")
            print(f"最终标题: {bot.driver.title}")
            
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
