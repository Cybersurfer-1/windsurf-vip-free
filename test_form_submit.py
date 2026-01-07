"""
测试表单直接提交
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
    print("=== 表单直接提交测试 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            time.sleep(3)
            
            from selenium.webdriver.common.by import By
            
            print("\n=== 填写表单 ===")
            
            # 检查表单结构
            print("\n检查表单结构:")
            forms = bot.driver.find_elements(By.TAG_NAME, "form")
            print(f"找到 {len(forms)} 个表单:")
            
            for i, form in enumerate(forms):
                print(f"\n表单[{i}]:")
                try:
                    form_id = form.get_attribute("id") or "无ID"
                    action = form.get_attribute("action") or "无action"
                    method = form.get_attribute("method") or "未指定"
                    
                    # 获取表单内的所有输入元素
                    inputs = form.find_elements(By.TAG_NAME, "input")
                    print(f"  Action: {action}")
                    print(f"  Method: {method}")
                    print(f"  表单内输入框数量: {len(inputs)}")
                    for j, inp in enumerate(inputs):
                        name = inp.get_attribute("name") or ""
                        type_attr = inp.get_attribute("type") or "text"
                        value = inp.get_attribute("value") or ""
                        required = inp.get_attribute("required")
                        print(f"    Input[{j}]: name='{name}', type='{type_attr}', required={required}, value='{value[:20]}...'")
                        
                except Exception as e:
                    print(f"  分析表单失败: {e}")
            
            # 填写表单内的输入框
            print("\n填写表单内输入框:")
            try:
                password_input = form.find_element(By.NAME, "password")
                password_input.send_keys("TestPassword123!")
                print("填写password")
            except Exception as e:
                print(f"填写password失败: {e}")
            
            try:
                terms_checkbox = form.find_element(By.NAME, "terms")
                if not terms_checkbox.is_selected():
                    bot.driver.execute_script("arguments[0].click();", terms_checkbox)
                print("勾选terms")
            except Exception as e:
                print(f"勾选terms失败: {e}")
            
            # 检查表单外的输入框
            print("\n检查表单外输入框:")
            all_inputs = bot.driver.find_elements(By.TAG_NAME, "input")
            outside_form_inputs = []
            for inp in all_inputs:
                try:
                    parent = inp.find_element(By.XPATH, "..")
                    if form not in parent.find_elements(By.XPATH, ".//ancestor::form"):
                        name = inp.get_attribute("name") or ""
                        type_attr = inp.get_attribute("type") or "text"
                        if name:
                            outside_form_inputs.append(inp)
                            print(f"  表单外输入框: name='{name}', type='{type_attr}'")
                except:
                    pass
            
            if outside_form_inputs:
                print(f"\n发现 {len(outside_form_inputs)} 个表单外输入框!")
            
            # 尝试直接提交表单
            print("\n=== 直接提交表单 ===")
            url_before = bot.driver.current_url
            print(f"提交前 URL: {url_before}")
            
            # 使用JavaScript提交表单
            print("使用JavaScript提交表单...")
            bot.driver.execute_script("arguments[0].submit();", form)
            
            # 等待响应
            print("等待页面响应...")
            for i in range(15):
                time.sleep(1)
                url_after = bot.driver.current_url
                title_after = bot.driver.title
                print(f"  [{i+1}秒] URL: {url_after}, Title: {title_after[:50]}")
                
                if url_after != url_before:
                    print(f"\n✅ 页面URL已变化!")
                    break
            
            # 检查结果
            print(f"\n提交后 URL: {bot.driver.current_url}")
            print(f"提交后 Title: {bot.driver.title}")
            
            # 检查是否有Cloudflare验证
            page_source = bot.driver.page_source.lower()
            if "turnstile" in page_source or "cf-turnstile" in page_source or "challenge" in page_source:
                print("\n⚠️ 检测到Cloudflare验证!")
            else:
                print("\n未检测到Cloudflare验证")
            
            # 检查iframe
            iframes = bot.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"\n页面共有 {len(iframes)} 个iframe:")
            for i, iframe in enumerate(iframes):
                try:
                    src = iframe.get_attribute("src") or ""
                    title = iframe.get_attribute("title") or ""
                    print(f"  iframe[{i}]: src={src[:80] if src else 'None'}, title={title}")
                except Exception as e:
                    print(f"  iframe[{i}]: 读取失败 - {e}")
            
            # 检查Turnstile
            print("\n=== 检查Turnstile ===")
            turnstile_info = bot._detect_turnstile_in_shadow_dom()
            if turnstile_info:
                print(f"找到 {turnstile_info['count']} 个Turnstile相关元素")
            else:
                print("未找到Shadow DOM中的Turnstile元素")
            
            turnstile_clicked = bot._detect_and_click_turnstile()
            if turnstile_clicked:
                print("Turnstile检测和点击成功")
            else:
                print("Turnstile检测和点击失败")
            
            print("\n测试完成")
            time.sleep(30)
            
        except Exception as e:
            print(f"测试过程出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("浏览器启动失败")

if __name__ == "__main__":
    main()
