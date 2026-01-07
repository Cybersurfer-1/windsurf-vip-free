"""
详细表单分析测试：找出表单提交失败的原因
"""
import sys
import os
import time

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 详细表单分析测试 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            time.sleep(3)
            
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            print("\n=== 步骤1：填写姓名 ===")
            first_name_input = bot.driver.find_element(By.NAME, "firstName")
            first_name_input.send_keys("Test")
            print("填写First name: Test")
            
            last_name_input = bot.driver.find_element(By.NAME, "lastName")
            last_name_input.send_keys("User")
            print("填写Last name: User")
            
            time.sleep(1)
            
            print("\n=== 步骤2：填写邮箱 ===")
            import random
            test_email = f"test{random.randint(10000,99999)}@gmail.com"
            email_input = bot.driver.find_element(By.NAME, "email")
            email_input.send_keys(test_email)
            print(f"填写Email: {test_email}")
            
            time.sleep(1)
            
            print("\n=== 步骤3：勾选条款 ===")
            terms_checkbox = bot.driver.find_element(By.ID, "terms")
            if not terms_checkbox.is_selected():
                bot.driver.execute_script("arguments[0].click();", terms_checkbox)
                print("已勾选条款复选框")
            time.sleep(0.5)
            
            # 详细分析表单
            print("\n=== 详细表单分析 ===")
            
            forms = bot.driver.find_elements(By.TAG_NAME, "form")
            print(f"找到 {len(forms)} 个表单:")
            
            for i, form in enumerate(forms):
                print(f"\n表单[{i}]:")
                try:
                    form_id = form.get_attribute("id") or form.get_attribute("name") or "无ID"
                    action = form.get_attribute("action") or "无action"
                    method = form.get_attribute("method") or "未指定"
                    class_name = form.get_attribute("class") or ""
                    print(f"  ID/Name: {form_id}")
                    print(f"  Action: {action}")
                    print(f"  Method: {method}")
                    print(f"  Class: {class_name}")
                    
                    # 获取表单内的所有输入元素
                    inputs = form.find_elements(By.TAG_NAME, "input")
                    print(f"  输入框数量: {len(inputs)}")
                    for j, inp in enumerate(inputs):
                        name = inp.get_attribute("name") or ""
                        type_attr = inp.get_attribute("type") or "text"
                        id_attr = inp.get_attribute("id") or ""
                        value = inp.get_attribute("value") or ""
                        required = inp.get_attribute("required")
                        print(f"    Input[{j}]: name='{name}', type='{type_attr}', id='{id_attr}', value='{value[:30]}...' required={required}")
                    
                    buttons = form.find_elements(By.TAG_NAME, "button")
                    print(f"  按钮数量: {len(buttons)}")
                    for j, btn in enumerate(buttons):
                        text = btn.text.strip()[:30]
                        type_attr = btn.get_attribute("type") or "未指定"
                        disabled = btn.get_attribute("disabled")
                        print(f"    Button[{j}]: text='{text}', type='{type_attr}', disabled={disabled}")
                        
                except Exception as e:
                    print(f"  分析表单失败: {e}")
            
            # 检查所有按钮
            print("\n=== 所有按钮元素 ===")
            all_buttons = bot.driver.find_elements(By.TAG_NAME, "button")
            print(f"总共 {len(all_buttons)} 个按钮:")
            for i, btn in enumerate(all_buttons):
                try:
                    text = btn.text.strip()[:40]
                    type_attr = btn.get_attribute("type") or "button"
                    disabled = btn.get_attribute("disabled")
                    visible = btn.is_displayed()
                    enabled = btn.is_enabled()
                    class_name = btn.get_attribute("class") or ""
                    data_testid = btn.get_attribute("data-testid") or ""
                    print(f"  按钮[{i}]: text='{text}', type={type_attr}, visible={visible}, enabled={enabled}")
                    print(f"           class='{class_name}', data-testid='{data_testid}'")
                except Exception as e:
                    print(f"  按钮[{i}]: 读取失败 - {e}")
            
            # 分析页面结构 - 查找特定的form和submit相关的元素
            print("\n=== 查找submit相关的元素 ===")
            submit_elements = bot.driver.find_elements(By.CSS_SELECTOR, 
                "button[type='submit'], input[type='submit'], [type='submit']")
            print(f"找到 {len(submit_elements)} 个submit元素")
            
            # 查找 amplify 组件 (AWS Amplify UI)
            print("\n=== 查找Amplify组件 ===")
            amplify_elements = bot.driver.find_elements(By.CSS_SELECTOR, 
                "[class*='amplify'], [data-amplify-form], [data-testid*='amplify']")
            print(f"找到 {len(amplify_elements)} 个Amplify相关元素")
            
            # 尝试查找包含Continue的按钮并点击
            print("\n=== 步骤4：提交邮箱 ===")
            continue_button = None
            
            # 方法1：使用XPath查找包含Continue的按钮
            try:
                xpath_continue = "//button[contains(., 'Continue') and not(@disabled)]"
                elements = bot.driver.find_elements(By.XPATH, xpath_continue)
                for el in elements:
                    if el.is_displayed() and el.is_enabled():
                        continue_button = el
                        print(f"方法1成功: XPath找到Continue按钮")
                        break
            except Exception as e:
                print(f"方法1失败: {e}")
            
            if not continue_button:
                # 方法2：使用JavaScript查找
                try:
                    continue_button = bot.driver.execute_script("""
                        const buttons = document.querySelectorAll('button');
                        for (const btn of buttons) {
                            if (btn.innerText.toLowerCase().includes('continue') && 
                                !btn.disabled && btn.offsetParent !== null) {
                                return btn;
                            }
                        }
                        return null;
                    """)
                    if continue_button:
                        print("方法2成功: JavaScript找到Continue按钮")
                except Exception as e:
                    print(f"方法2失败: {e}")
            
            if continue_button:
                # 获取按钮信息
                btn_text = continue_button.text.strip()
                btn_tag = continue_button.tag_name
                btn_class = continue_button.get_attribute("class") or ""
                btn_id = continue_button.get_attribute("id") or ""
                btn_disabled = continue_button.get_attribute("disabled")
                btn_type = continue_button.get_attribute("type") or ""
                
                print(f"\n找到的Continue按钮:")
                print(f"  标签: {btn_tag}")
                print(f"  文本: {btn_text}")
                print(f"  Class: {btn_class}")
                print(f"  ID: {btn_id}")
                print(f"  Type: {btn_type}")
                print(f"  Disabled: {btn_disabled}")
                print(f"  Displayed: {continue_button.is_displayed()}")
                print(f"  Enabled: {continue_button.is_enabled()}")
                
                # 点击按钮
                print(f"\n点击Continue按钮...")
                
                # 记录点击前的URL和时间
                url_before = bot.driver.current_url
                title_before = bot.driver.title
                print(f"点击前 URL: {url_before}")
                print(f"点击前 Title: {title_before}")
                
                # 使用JavaScript点击
                bot.driver.execute_script("arguments[0].click();", continue_button)
                
                # 等待并检查变化
                print("\n等待页面响应...")
                for i in range(10):
                    time.sleep(1)
                    url_after = bot.driver.current_url
                    title_after = bot.driver.title
                    
                    print(f"  [{i+1}秒] URL: {url_after}, Title: {title_after[:50]}")
                    
                    if url_after != url_before:
                        print(f"\n✅ 页面URL已变化！")
                        break
                    if title_after != title_before:
                        print(f"\n✅ 页面标题已变化！")
                        break
                    
                    # 检查是否有错误提示
                    try:
                        error_elements = bot.driver.find_elements(By.CSS_SELECTOR, 
                            "[data-error], .error, [class*='error']")
                        if error_elements:
                            print(f"\n⚠️ 发现错误元素:")
                            for err in error_elements[:3]:
                                try:
                                    print(f"  - {err.text.strip()[:100]}")
                                except:
                                    pass
                    except:
                        pass
                
                print(f"\n点击后 URL: {bot.driver.current_url}")
                print(f"点击后 Title: {bot.driver.title}")
                
                # 深度分析页面
                print("\n=== 点击后页面分析 ===")
                bot._analyze_page_structure()
                
                # 检查iframe
                iframes = bot.driver.find_elements(By.TAG_NAME, "iframe")
                print(f"\n页面共有 {len(iframes)} 个iframe:")
                for i, iframe in enumerate(iframes):
                    try:
                        src = iframe.get_attribute("src") or ""
                        title = iframe.get_attribute("title") or ""
                        cls = iframe.get_attribute("class") or ""
                        style = iframe.get_attribute("style") or ""
                        print(f"  iframe[{i}]: src={src[:80] if src else 'None'}")
                        print(f"           title={title}, class={cls}")
                        print(f"           style={style[:50] if style else 'None'}...")
                    except Exception as e:
                        print(f"  iframe[{i}]: 读取失败 - {e}")
                
                # 检查Turnstile
                print("\n=== 检查Turnstile ===")
                page_source = bot.driver.page_source.lower()
                if "turnstile" in page_source or "cf-turnstile" in page_source:
                    print("⚠️ 检测到Turnstile验证!")
                else:
                    print("未检测到Turnstile验证")
                
                turnstile_info = bot._detect_turnstile_in_shadow_dom()
                if turnstile_info:
                    print(f"找到 {turnstile_info['count']} 个Turnstile相关元素")
                else:
                    print("未找到Shadow DOM中的Turnstile元素")
                
                # 尝试综合检测Turnstile
                print("\n=== 综合检测Turnstile ===")
                turnstile_clicked = bot._detect_and_click_turnstile()
                if turnstile_clicked:
                    print("Turnstile检测和点击成功")
                else:
                    print("Turnstile检测和点击失败")
            else:
                print("未找到Continue按钮")
            
            print("\n测试完成，保持浏览器打开以便查看结果")
            time.sleep(30)
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
