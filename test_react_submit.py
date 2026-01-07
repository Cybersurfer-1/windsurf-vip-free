"""
分析React表单提交流程
关键发现：input和button都不在form内，需要通过JavaScript处理提交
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

def analyze_react_form_submission(driver):
    """分析React表单提交流程"""
    print("\n=== 分析React表单提交 ===")
    
    # 检查是否有全局的表单提交处理器
    form_handler_info = driver.execute_script("""
        var info = {};
        
        // 检查document上的事件监听器（无法直接获取，但可以检查window对象）
        info.windowHandlers = [];
        
        // 检查表单的提交事件
        var forms = document.querySelectorAll('form');
        info.formsWithOnsubmit = 0;
        for (var i = 0; i < forms.length; i++) {
            if (forms[i].onsubmit) {
                info.formsWithOnsubmit++;
            }
        }
        
        // 检查React相关的全局变量
        info.reactFound = !!window.React;
        info.reactDOMFound = !!window.ReactDOM;
        
        // 检查表单数据存储
        info.formDataValues = {};
        var inputs = document.querySelectorAll('input');
        for (var i = 0; i < inputs.length; i++) {
            if (inputs[i].name) {
                info.formDataValues[inputs[i].name] = inputs[i].value;
            }
        }
        
        // 查找可能处理表单提交的JavaScript函数
        info.globalFunctions = [];
        for (var key in window) {
            if (typeof window[key] === 'function') {
                var name = key.toLowerCase();
                if (name.includes('submit') || name.includes('register') || name.includes('form')) {
                    info.globalFunctions.push(key);
                }
            }
        }
        
        return info;
    """)
    
    print(f"有onsubmit的表单: {form_handler_info['formsWithOnsubmit']}")
    print(f"React存在: {form_handler_info['reactFound']}")
    print(f"ReactDOM存在: {form_handler_info['reactDOMFound']}")
    print(f"表单数据: {form_handler_info['formDataValues']}")
    print(f"相关全局函数: {form_handler_info['globalFunctions']}")

def find_form_submit_logic(driver):
    """查找表单提交逻辑"""
    print("\n=== 查找表单提交逻辑 ===")
    
    # 获取Continue按钮并检查其事件监听器
    continue_btn = driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
    
    # 获取按钮的所有父元素
    parent_info = driver.execute_script("""
        var btn = arguments[0];
        var parents = [];
        var current = btn.parentNode;
        while (current && current.tagName !== 'BODY' && parents.length < 5) {
            parents.push({
                tag: current.tagName,
                class: current.className ? current.className.substring(0, 50) : '',
                id: current.id || ''
            });
            current = current.parentNode;
        }
        return parents;
    """, continue_btn)
    
    print("按钮的父元素链:")
    for i, p in enumerate(parent_info):
        print(f"  {i}: <{p['tag']}> class='{p['class']}' id='{p['id']}'")

def try_react_form_submit(driver):
    """尝试React表单提交"""
    print("\n=== 尝试React表单提交 ===")
    
    # 方法1: 查找并触发React的onSubmit处理器
    print("方法1: 查找React onSubmit处理器")
    submit_result = driver.execute_script("""
        var result = { success: false, message: '' };
        
        // 查找所有表单
        var forms = document.querySelectorAll('form');
        var targetForm = null;
        
        // 查找包含Continue按钮的表单或最外层表单
        for (var i = 0; i < forms.length; i++) {
            var text = forms[i].textContent || '';
            if (text.includes('First name') && text.includes('Email')) {
                targetForm = forms[i];
                break;
            }
        }
        
        if (!targetForm && forms.length > 0) {
            targetForm = forms[0];
        }
        
        if (targetForm) {
            // 尝试触发React的SyntheticEvent
            var event = new Event('submit', { bubbles: true, cancelable: true });
            var prevented = !targetForm.dispatchEvent(event);
            
            if (prevented) {
                // 如果事件被阻止，尝试直接调用表单submit
                try {
                    targetForm.submit();
                    result.success = true;
                    result.message = '直接调用form.submit()';
                } catch(e) {
                    result.message = 'form.submit()失败: ' + e.message;
                }
            } else {
                result.success = true;
                result.message = '触发submit事件';
            }
        } else {
            result.message = '未找到目标表单';
        }
        
        return result;
    """)
    
    print(f"  结果: {submit_result}")
    
    time.sleep(3)
    print(f"  当前URL: {driver.current_url}")
    
    return submit_result.get('success', False)

def find_form_data_handler(driver):
    """查找处理表单数据的JavaScript"""
    print("\n=== 查找表单数据处理器 ===")
    
    # 分析页面上的事件监听器
    event_analysis = driver.execute_script("""
        var analysis = {};
        
        // 获取所有input的值
        var inputData = {};
        var inputs = document.querySelectorAll('input');
        for (var i = 0; i < inputs.length; i++) {
            var inp = inputs[i];
            if (inp.name) {
                inputData[inp.name] = {
                    value: inp.value,
                    type: inp.type,
                    required: inp.required,
                    validity: inp.validity ? inp.validity.valid : null
                };
            }
        }
        analysis.inputData = inputData;
        
        // 检查表单提交机制
        analysis.submitMechanism = 'unknown';
        
        // 查找包含注册相关逻辑的script标签
        var scripts = document.querySelectorAll('script');
        analysis.hasInlineScripts = scripts.length > 0;
        
        // 尝试查找处理数据的函数
        analysis.dataHandlers = [];
        var bodyText = document.body ? document.body.textContent : '';
        if (bodyText.includes('handleSubmit')) {
            analysis.submitMechanism = '可能使用handleSubmit函数';
        }
        if (bodyText.includes('onSubmit')) {
            analysis.submitMechanism = '可能使用onSubmit属性';
        }
        
        return analysis;
    """)
    
    print(f"Input数据: {event_analysis['inputData']}")
    print(f"提交机制: {event_analysis['submitMechanism']}")

def simulate_proper_submit(driver):
    """模拟正确的表单提交流程"""
    print("\n=== 模拟正确的表单提交 ===")
    
    # 获取Continue按钮
    continue_btn = driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
    
    # 尝试多种提交策略
    strategies = [
        {
            'name': '直接表单数据提交',
            'script': '''
                var formData = new FormData();
                
                // 收集所有input的值
                var inputs = document.querySelectorAll('input');
                for (var i = 0; i < inputs.length; i++) {
                    if (inputs[i].name) {
                        formData.append(inputs[i].name, inputs[i].value);
                    }
                }
                
                // 查找表单
                var forms = document.querySelectorAll('form');
                var targetForm = null;
                for (var i = 0; i < forms.length; i++) {
                    var text = forms[i].textContent || '';
                    if (text.includes('First name') && text.includes('Email')) {
                        targetForm = forms[i];
                        break;
                    }
                }
                
                if (targetForm) {
                    // 将input添加到表单
                    var formInputs = targetForm.querySelectorAll('input');
                    for (var i = 0; i < formInputs.length; i++) {
                        if (formInputs[i].name) {
                            formData.append(formInputs[i].name, formInputs[i].value);
                        }
                    }
                }
                
                // 使用fetch提交
                var url = 'https://windsurf.com/account/register';
                var method = 'POST';
                
                fetch(url, {
                    method: method,
                    body: formData,
                    credentials: 'include'
                })
                .then(function(response) {
                    console.log('Fetch成功:', response.status);
                    return response.text();
                })
                .then(function(text) {
                    console.log('响应长度:', text.length);
                })
                .catch(function(err) {
                    console.log('Fetch失败:', err.message);
                });
                
                return '提交请求已发送';
            '''
        },
        {
            'name': '触发React合成事件',
            'script': '''
                var continueBtn = document.querySelector('button[type="submit"]');
                if (continueBtn) {
                    // 创建并分发React风格的合成事件
                    var event = new MouseEvent('click', {
                        bubbles: true,
                        cancelable: true,
                        view: window
                    });
                    
                    // 保存原始的onclick
                    var originalOnclick = continueBtn.onclick;
                    
                    // 尝试直接触发onclick
                    if (originalOnclick) {
                        originalOnclick.call(continueBtn, event);
                        return '触发onclick处理程序';
                    }
                    
                    // 分发click事件
                    continueBtn.dispatchEvent(event);
                    return '分发click事件';
                }
                return '未找到Continue按钮';
            '''
        },
        {
            'name': '查找并调用handleSubmit',
            'script': '''
                // 尝试查找handleSubmit或类似函数
                var handlers = [];
                
                // 在window对象上查找
                for (var key in window) {
                    if (key.toLowerCase().includes('submit') && typeof window[key] === 'function') {
                        handlers.push(key);
                    }
                }
                
                // 查找组件实例
                var root = document.getElementById('root') || document.body;
                
                // 查找data属性或onSubmit处理器
                var forms = document.querySelectorAll('form');
                for (var i = 0; i < forms.length; i++) {
                    var onsubmit = forms[i].getAttribute('onsubmit') || '';
                    var onSubmit = forms[i].getAttribute('onSubmit') || '';
                    if (onsubmit || onSubmit) {
                        handlers.push('found_onsubmit_attribute');
                    }
                }
                
                // 查找form元素的onSubmit
                var formWithOnSubmit = document.querySelector('form[onsubmit], form[onSubmit]');
                if (formWithOnSubmit) {
                    handlers.push('found_form_with_onsubmit');
                }
                
                return handlers.join(', ') || '未找到处理程序';
            '''
        }
    ]
    
    for strategy in strategies:
        print(f"\n尝试: {strategy['name']}")
        try:
            result = driver.execute_script(strategy['script'])
            print(f"  执行结果: {result}")
            time.sleep(3)
            print(f"  URL: {driver.current_url}")
            
            if driver.current_url != 'https://windsurf.com/account/register':
                print(f"  ✅ 成功！URL已变化")
                return True
        except Exception as e:
            print(f"  失败: {e}")
    
    return False

def main():
    print("=== 分析React表单提交流程 ===")
    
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
                if not checkbox.is_displayed():
                    print("复选框不可见")
                else:
                    if not checkbox.is_selected():
                        checkbox.click()
                        print("已勾选隐私协议")
            except Exception as e:
                print(f"勾选复选框失败: {e}")
            
            time.sleep(1)
            
            # 分析React表单提交
            analyze_react_form_submission(bot.driver)
            
            # 查找表单提交逻辑
            find_form_submit_logic(bot.driver)
            
            # 查找表单数据处理器
            find_form_data_handler(bot.driver)
            
            # 尝试正确的提交方式
            print("\n尝试正确的表单提交...")
            success = simulate_proper_submit(bot.driver)
            
            if success:
                print("\n✅ 表单提交成功！")
            else:
                print("\n⚠️ 所有提交策略都失败")
                print("\n这可能是因为：")
                print("1. 需要Cloudflare验证")
                print("2. 需要邮箱验证（点击邮件中的链接）")
                print("3. 表单使用了更复杂的React状态管理")
            
            print(f"\n最终URL: {bot.driver.current_url}")
            print(f"最终标题: {bot.driver.title}")
            
            # 获取页面截图
            try:
                screenshot_path = r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free\test_screenshot.png"
                bot.driver.save_screenshot(screenshot_path)
                print(f"\n截图已保存: {screenshot_path}")
            except Exception as e:
                print(f"截图失败: {e}")
            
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
