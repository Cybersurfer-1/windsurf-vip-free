"""
完整注册流程测试 - 修复版本
参考主项目register方法实现
"""
import sys
import os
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

def main():
    print("=== 完整注册流程测试 ===")
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            time.sleep(3)
            
            status = bot.check_url_status()
            if not status:
                print("页面状态检查失败")
                return
            
            # 步骤1：填写First name
            print("\n=== 步骤1：填写First name ===")
            try:
                first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma"]
                first_name = random.choice(first_names)
                
                first_name_input = bot.wait.until(
                    EC.presence_of_element_located((By.NAME, "firstName"))
                )
                bot.human_type(first_name_input, first_name)
                print(f"First name填写完成: {first_name}")
            except Exception as e:
                print(f"填写First name失败: {e}")
                return
            
            # 步骤2：填写Last name
            print("\n=== 步骤2：填写Last name ===")
            try:
                last_names = ["Smith", "Johnson", "Brown", "Davis", "Wilson"]
                last_name = random.choice(last_names)
                
                last_name_input = bot.wait.until(
                    EC.presence_of_element_located((By.NAME, "lastName"))
                )
                bot.human_type(last_name_input, last_name)
                print(f"Last name填写完成: {last_name}")
            except Exception as e:
                print(f"填写Last name失败: {e}")
                return
            
            # 步骤3：填写Email
            print("\n=== 步骤3：填写Email ===")
            test_email = f"test{random.randint(10000,99999)}@gmail.com"
            try:
                email_input = bot.wait.until(
                    EC.presence_of_element_located((By.NAME, "email"))
                )
                bot.human_type(email_input, test_email)
                print(f"Email填写完成: {test_email}")
            except Exception as e:
                print(f"填写Email失败: {e}")
                return
            
            # 步骤4：勾选隐私协议
            print("\n=== 步骤4：勾选隐私协议 ===")
            try:
                privacy_checkbox = bot.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                if not privacy_checkbox.is_selected():
                    bot.human_click(privacy_checkbox)
                    print("隐私协议已勾选")
                else:
                    print("隐私协议已勾选，跳过")
            except Exception as e:
                print(f"勾选隐私协议失败: {e}")
                print("尝试继续...")
            
            time.sleep(1)
            
            # 分析表单结构
            print("\n=== 分析表单结构 ===")
            form_info = bot._analyze_form_structure()
            all_inputs = bot._get_all_page_inputs()
            
            # 步骤5：点击Continue按钮（使用重试机制）
            print("\n=== 步骤5：点击Continue按钮 ===")
            
            bot._click_continue_with_retry(max_retries=3)
            # 不管点击结果，继续检查是否到达密码页面
            
            time.sleep(3)
            
            print(f"\n提交后URL: {bot.driver.current_url}")
            print(f"提交后标题: {bot.driver.title}")
            
            # 检测是否到达密码页面（通过元素检测，不依赖URL）
            if bot._check_password_page():
                print("✅ 检测到密码页面！")
                
                # 步骤6：填写密码
                print("\n=== 步骤6：填写密码 ===")
                test_password = f"Test{random.randint(1000,9999)}@abc"
                try:
                    password_input = bot.wait.until(
                        EC.presence_of_element_located((By.NAME, "password"))
                    )
                    bot.human_type(password_input, test_password)
                    print("密码填写完成")
                    
                    confirm_input = bot.wait.until(
                        EC.presence_of_element_located((By.NAME, "confirmPassword"))
                    )
                    bot.human_type(confirm_input, test_password)
                    print("密码确认完成")
                except Exception as e:
                    print(f"填写密码失败: {e}")
                    return
                
                # 点击Continue
                print("\n点击密码页面的Continue按钮...")
                if bot._click_continue_with_retry(max_retries=3):
                    print("密码页面Continue按钮点击成功")
                else:
                    print("密码页面Continue按钮点击失败")
                    return
                
                time.sleep(5)
                
                print(f"\n密码提交后URL: {bot.driver.current_url}")
                print(f"密码提交后标题: {bot.driver.title}")
            else:
                # 如果没检测到密码页面，打印页面信息并退出
                print("⚠️ 未检测到密码页面")
                page_source = bot.driver.page_source.lower()
                if "verify" in page_source or "challenge" in page_source or "turnstile" in page_source:
                    print("检测到Cloudflare验证，请手动完成验证")
                    input("完成后按Enter继续...")
                
                # 再次检查
                if bot._check_password_page():
                    print("✅ 检测到密码页面，继续流程...")
                else:
                    print("仍然未检测到密码页面，测试结束")
                    return
            
            # 检查当前页面状态
            page_source = bot.driver.page_source.lower()
            if "verify" in page_source or "challenge" in page_source or "turnstile" in page_source:
                print("检测到Cloudflare验证")
                if bot.handle_cloudflare_verification():
                    print("✅ Cloudflare验证通过")
                    print("验证通过，等待页面跳转...")
                    time.sleep(5)

                    for i in range(10):
                        current_url = bot.driver.current_url.lower()
                        page_source = bot.driver.page_source.lower()

                        if "onboarding" in current_url:
                            print("✅ 成功跳转到onboarding页面！")
                            break
                        elif "email" in current_url or "verify-email" in current_url:
                            print("✅ 跳转到邮箱验证页面！")
                            break
                        elif "password" in page_source and "confirm" in page_source:
                            print("⚠️ 检测到密码页面，可能需要重新输入密码")
                            break
                        elif "complete" in page_source or "success" in page_source:
                            print("✅ 检测到成功页面！")
                            break

                        print(f"等待页面跳转... ({i+1}/10) URL: {current_url}")
                        time.sleep(2)
                    else:
                        print("⚠️ 等待跳转超时，检查当前页面状态...")
                        page_source = bot.driver.page_source.lower()
                        if "verify" not in page_source and "challenge" not in page_source:
                            print("验证相关元素已消失，流程可能成功")
                        else:
                            print(f"⚠️ 当前页面URL: {bot.driver.current_url}")
                            print("验证元素仍存在，可能需要手动处理")
            
            # 检查是否跳转到onboarding
            if "onboarding" in bot.driver.current_url:
                print("✅ 成功跳转到onboarding页面！")
                print("测试流程完成")
            else:
                # 检查页面内容是否包含onboarding相关元素
                page_source = bot.driver.page_source.lower()
                if "welcome" in page_source or "get started" in page_source or "setup" in page_source:
                    print("✅ 检测到注册成功页面元素，流程完成！")
                else:
                    print(f"⚠️ 当前页面URL: {bot.driver.current_url}")
                    print("请在浏览器中查看当前状态")
            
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
