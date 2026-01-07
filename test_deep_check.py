"""
深度检查表单禁用原因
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
    print("=== 深度检查表单禁用原因 ===")
    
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
            
            last_name = bot.driver.find_element(By.NAME, "lastName")
            last_name.send_keys("User")
            
            email = bot.driver.find_element(By.NAME, "email")
            email.send_keys("test61693@gmail.com")
            
            terms = bot.driver.find_element(By.ID, "terms")
            if not terms.is_selected():
                bot.driver.execute_script("arguments[0].click();", terms)
            
            time.sleep(2)
            
            # 检查Continue按钮的完整属性
            print("\n=== Continue按钮完整分析 ===")
            continue_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            
            attrs = continue_btn.get_attribute('outerHTML')
            print(f"按钮HTML: {attrs[:200]}")
            
            print(f"\n属性详情:")
            print(f"  disabled: {continue_btn.get_attribute('disabled')}")
            print(f"  aria-disabled: {continue_btn.get_attribute('aria-disabled')}")
            print(f"  readonly: {continue_btn.get_attribute('readonly')}")
            print(f"  form: {continue_btn.get_attribute('form')}")
            print(f"  type: {continue_btn.get_attribute('type')}")
            print(f"  data-loading: {continue_btn.get_attribute('data-loading')}")
            print(f"  aria-busy: {continue_btn.get_attribute('aria-busy')}")
            
            # 检查按钮的父元素
            print("\n=== 按钮父元素分析 ===")
            parent = bot.driver.execute_script("return arguments[0].parentElement;", continue_btn)
            parent_html = parent.get_attribute('outerHTML')[:300]
            print(f"父元素HTML: {parent_html}")
            
            # 检查是否有form元素
            form = bot.driver.execute_script("return arguments[0].closest('form');", continue_btn)
            if form:
                form_id = form.get_attribute('id') or '无ID'
                form_action = form.get_attribute('action') or '无action'
                print(f"\n所在表单: id={form_id}, action={form_action}")
            
            # 检查是否有事件监听器
            print("\n=== 检查按钮事件监听器 ===")
            events = bot.driver.execute_script("""
                var btn = arguments[0];
                var events = [];
                
                // 检查onclick
                if (btn.onclick) events.push('onclick');
                
                // 获取所有事件监听器（需要浏览器支持）
                try {
                    var listeners = getEventListeners(btn);
                    Object.keys(listeners).forEach(function(key) {
                        events.push(key);
                    });
                } catch(e) {
                    events.push('无法获取详细监听器');
                }
                
                return events;
            """)
            print(f"事件监听器: {events}")
            
            # 检查form的onsubmit
            print("\n=== 检查表单提交事件 ===")
            form = bot.driver.execute_script("return arguments[0].closest('form');", continue_btn)
            if form:
                onsubmit = form.get_attribute('onsubmit') or '无'
                print(f"表单onsubmit: {onsubmit[:100] if onsubmit else '无'}")
            
            # 尝试用JavaScript移除disabled属性并点击
            print("\n=== 尝试强制启用按钮 ===")
            bot.driver.execute_script("arguments[0].removeAttribute('disabled');", continue_btn)
            time.sleep(0.5)
            
            print(f"移除disabled后enabled: {continue_btn.is_enabled()}")
            
            if continue_btn.is_enabled():
                print("尝试点击已启用的按钮...")
                try:
                    bot.driver.execute_script("arguments[0].click();", continue_btn)
                    print("点击成功！")
                    
                    time.sleep(3)
                    print(f"\n点击后URL: {bot.driver.current_url}")
                    print(f"点击后标题: {bot.driver.title}")
                except Exception as e:
                    print(f"点击失败: {e}")
            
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
