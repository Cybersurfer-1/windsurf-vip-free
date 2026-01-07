"""
检查页面DOM结构：input和button的嵌套关系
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

def analyze_dom_structure(driver):
    """分析DOM结构"""
    print("\n=== 分析DOM结构 ===")
    
    # 获取所有form
    forms = driver.find_elements(By.TAG_NAME, "form")
    print(f"找到 {len(forms)} 个表单")
    
    for i, form in enumerate(forms):
        try:
            form_html = form.get_attribute('outerHTML')
            print(f"\n--- Form[{i}] ---")
            print(f"action: {form.get_attribute('action')}")
            print(f"method: {form.get_attribute('method')}")
            print(f"HTML长度: {len(form_html)}")
            
            # 检查表单内的input
            inputs_in_form = form.find_elements(By.TAG_NAME, "input")
            print(f"表单内input数量: {len(inputs_in_form)}")
            for inp in inputs_in_form:
                name = inp.get_attribute('name') or ''
                type_ = inp.get_attribute('type') or ''
                print(f"  - {name} ({type_})")
            
            # 检查表单内的button
            buttons_in_form = form.find_elements(By.TAG_NAME, "button")
            print(f"表单内button数量: {len(buttons_in_form)}")
            for btn in buttons_in_form:
                text = btn.text.strip()[:30]
                btn_type = btn.get_attribute('type') or ''
                print(f"  - '{text}' (type={btn_type})")
            
            # 显示表单的HTML（截取前500字符）
            print(f"\n表单HTML预览:")
            print(form_html[:500])
            
        except Exception as e:
            print(f"  分析表单[{i}]失败: {e}")
    
    # 检查不在任何form内的input
    print("\n=== 检查不在form内的input ===")
    all_inputs = driver.find_elements(By.TAG_NAME, "input")
    for inp in all_inputs:
        try:
            in_form = False
            for form in forms:
                if inp in form.find_elements(By.TAG_NAME, "input"):
                    in_form = True
                    break
            
            if not in_form:
                name = inp.get_attribute('name') or ''
                type_ = inp.get_attribute('type') or ''
                print(f"  不在表单内的input: {name} ({type_})")
        except:
            pass
    
    # 检查不在任何form内的button
    print("\n=== 检查不在form内的button ===")
    all_buttons = driver.find_elements(By.TAG_NAME, "button")
    for btn in all_buttons:
        try:
            in_form = False
            for form in forms:
                if btn in form.find_elements(By.TAG_NAME, "button"):
                    in_form = True
                    break
            
            if not in_form:
                text = btn.text.strip()[:30]
                btn_type = btn.get_attribute('type') or ''
                print(f"  不在表单内的button: '{text}' (type={btn_type})")
        except:
            pass

def analyze_form_structure_detailed(driver):
    """详细分析表单结构"""
    print("\n=== 详细分析表单结构 ===")
    
    # 使用JavaScript获取更详细的DOM信息
    dom_info = driver.execute_script("""
        var forms = document.querySelectorAll('form');
        var result = [];
        
        for (var i = 0; i < forms.length; i++) {
            var form = forms[i];
            var inputs = form.querySelectorAll('input');
            var buttons = form.querySelectorAll('button');
            
            var inputInfo = [];
            for (var j = 0; j < inputs.length; j++) {
                inputInfo.push({
                    name: inputs[j].name,
                    type: inputs[j].type,
                    id: inputs[j].id,
                    tagName: inputs[j].tagName
                });
            }
            
            var buttonInfo = [];
            for (var j = 0; j < buttons.length; j++) {
                buttonInfo.push({
                    text: buttons[j].textContent ? buttons[j].textContent.trim().substring(0, 30) : '',
                    type: buttons[j].type,
                    tagName: buttons[j].tagName
                });
            }
            
            result.push({
                index: i,
                action: form.action,
                method: form.method,
                inputCount: inputs.length,
                buttonCount: buttons.length,
                inputs: inputInfo,
                buttons: buttonInfo,
                formText: form.textContent.substring(0, 200)
            });
        }
        
        return result;
    """)
    
    for form in dom_info:
        print(f"\n--- Form[{form['index']}] ---")
        print(f"  action: {form['action']}")
        print(f"  method: {form['method']}")
        print(f"  input数量: {form['inputCount']}")
        print(f"  button数量: {form['buttonCount']}")
        print(f"  inputs: {form['inputs']}")
        print(f"  buttons: {form['buttons']}")
        print(f"  form文本: {form['formText']}")

def check_form_association(driver):
    """检查按钮和表单的关联关系"""
    print("\n=== 检查按钮与表单的关联 ===")
    
    # 查找Continue按钮
    continue_btn = driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
    
    # 获取按钮的form属性
    form_id = continue_btn.get_attribute('form')
    print(f"按钮的form属性: '{form_id}'")
    
    # 检查按钮是否有onclick
    onclick = continue_btn.get_attribute('onclick')
    print(f"按钮的onclick: {onclick}")
    
    # 检查按钮的父元素
    parent = driver.execute_script("return arguments[0].parentNode;", continue_btn)
    print(f"按钮的父元素标签: {parent.tagName}")
    if parent.get_attribute('class'):
        print(f"父元素class: {parent.get_attribute('class')}")
    
    # 递归查找父form
    current = continue_btn
    for i in range(10):  # 最多向上查找10层
        parent = driver.execute_script("return arguments[0].parentNode;", current)
        if parent.tagName == 'form':
            print(f"找到祖先form（层级{i+1}）")
            print(f"  form action: {parent.get_attribute('action')}")
            print(f"  form method: {parent.get_attribute('method')}")
            break
        elif parent.tagName == 'body':
            print(f"直到body都没有找到祖先form（层级{i+1}）")
            break
        current = parent
    
    # 检查是否有表单外的input
    print("\n检查表单外的input...")
    forms = driver.find_elements(By.TAG_NAME, "form")
    all_inputs = driver.find_elements(By.TAG_NAME, "input")
    
    for inp in all_inputs:
        in_any_form = False
        for form in forms:
            form_inputs = form.find_elements(By.TAG_NAME, "input")
            if inp in form_inputs:
                in_any_form = True
                break
        
        if not in_any_form:
            name = inp.get_attribute('name') or 'unnamed'
            print(f"  ⚠️ 不在任何form内的input: name='{name}'")

def main():
    print("=== 检查页面DOM结构 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            time.sleep(5)
            
            # 填写基本信息（用于测试）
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
            
            # 分析DOM结构
            analyze_dom_structure(bot.driver)
            
            # 详细分析
            analyze_form_structure_detailed(bot.driver)
            
            # 检查表单关联
            check_form_association(bot.driver)
            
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
