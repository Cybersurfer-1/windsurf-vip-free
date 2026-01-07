"""诊断Turnstile验证问题的测试脚本 - 简化版本"""
import os
import sys
import time
import random
import logging
from pathlib import Path

project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

from config import REGISTER_URL
from auto_register import RegistrationBot
from selenium.webdriver.common.by import By

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logging.getLogger('undetected_chromedriver').setLevel(logging.WARNING)


def main():
    print("=== Turnstile验证诊断测试 ===")
    print("="*60)
    
    bot = RegistrationBot(headless=False)
    
    if bot.setup_driver():
        print("浏览器启动成功")
        
        try:
            bot.driver.get(REGISTER_URL)
            print(f"打开页面: {bot.driver.current_url}")
            
            time.sleep(3)
            
            # 步骤1：填写First name
            print("\n=== 步骤1：填写First name ===")
            first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma"]
            first_name = random.choice(first_names)
            first_name_input = bot.wait.until(
                lambda d: d.find_element(By.NAME, "firstName")
            )
            bot.human_type(first_name_input, first_name)
            print(f"First name填写完成: {first_name}")
            
            # 步骤2：填写Last name
            print("\n=== 步骤2：填写Last name ===")
            last_names = ["Smith", "Johnson", "Brown", "Davis", "Wilson"]
            last_name = random.choice(last_names)
            last_name_input = bot.wait.until(
                lambda d: d.find_element(By.NAME, "lastName")
            )
            bot.human_type(last_name_input, last_name)
            print(f"Last name填写完成: {last_name}")
            
            # 步骤3：填写Email
            print("\n=== 步骤3：填写Email ===")
            import uuid
            unique_id = str(uuid.uuid4())[:8]
            test_email = f"test{unique_id}@gmail.com"
            email_input = bot.wait.until(
                lambda d: d.find_element(By.NAME, "email")
            )
            bot.human_type(email_input, test_email)
            print(f"Email填写完成: {test_email}")
            
            # 步骤4：勾选隐私协议
            print("\n=== 步骤4：勾选隐私协议 ===")
            try:
                privacy_checkbox = bot.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                if not privacy_checkbox.is_selected():
                    bot.human_click(privacy_checkbox)
                    print("隐私协议已勾选")
            except Exception as e:
                print(f"勾选隐私协议失败: {e}")
            
            time.sleep(1)
            
            # 步骤5：点击Continue按钮
            print("\n=== 步骤5：点击Continue按钮 ===")
            bot._click_continue_with_retry(max_retries=3)

            print(f"\n提交后URL: {bot.driver.current_url}")

            # 等待页面变化
            time.sleep(5)

            # 诊断：检查页面状态
            print("\n=== 诊断：检查表单提交状态 ===")
            page_source = bot.driver.page_source.lower()

            # 检查错误消息
            if "already" in page_source or "exist" in page_source or "used" in page_source:
                print("⚠️ 检测到错误消息：邮箱可能已被注册")

            # 检查表单是否仍然存在
            forms = bot.driver.find_elements(By.TAG_NAME, "form")
            print(f"表单数量: {len(forms)}")

            # 检查所有输入字段
            inputs = bot.driver.find_elements(By.TAG_NAME, "input")
            print(f"输入字段数量: {len(inputs)}")
            for inp in inputs:
                name = inp.get_attribute("name") or ""
                type_val = inp.get_attribute("type") or ""
                visible = inp.is_displayed() if inputs else False
                if visible or name in ["firstName", "lastName", "email"]:
                    print(f"  - {name} (type={type_val}, visible={visible})")

            # 检查是否有隐藏的验证挑战
            if "turnstile" in page_source or "challenge" in page_source or "cloudflare" in page_source:
                print("\n检测到Cloudflare验证页面！")
                if bot.handle_cloudflare_verification():
                    print("✅ Cloudflare验证通过")
                    time.sleep(3)
                    # 验证后重新检查页面状态
                    print(f"\n验证后URL: {bot.driver.current_url}")
            
            # 检查是否到达密码页面（验证后或直接跳转）
            if bot._check_password_page():
                print("✅ 检测到密码页面！")
                
                # 步骤6：填写密码
                print("\n=== 步骤6：填写密码 ===")
                test_password = f"Test{random.randint(1000,9999)}@abc"
                password_input = bot.wait.until(
                    lambda d: d.find_element(By.NAME, "password")
                )
                bot.human_type(password_input, test_password)
                print("密码填写完成")
                
                confirm_input = bot.wait.until(
                    lambda d: d.find_element(By.NAME, "confirmPassword")
                )
                bot.human_type(confirm_input, test_password)
                print("确认密码完成")
                
                # 点击Continue
                print("\n点击密码页面的Continue按钮...")
                if bot._click_continue_with_retry(max_retries=3):
                    print("Continue按钮点击成功")
                
                time.sleep(5)
                
                print(f"\n密码提交后URL: {bot.driver.current_url}")
            else:
                print("⚠️ 未检测到密码页面")
                page_source = bot.driver.page_source.lower()
                if "verify" in page_source or "challenge" in page_source or "turnstile" in page_source:
                    print("检测到Cloudflare验证页面")
                
                print(f"当前URL: {bot.driver.current_url}")
            
            # 检查是否需要处理Cloudflare验证
            page_source = bot.driver.page_source.lower()
            if "verify" in page_source or "challenge" in page_source or "turnstile" in page_source:
                print("\n检测到Cloudflare验证")
                if bot.handle_cloudflare_verification():
                    print("✅ Cloudflare验证通过")
                    time.sleep(5)
            
            # 检查最终结果
            print("\n=== 检查最终结果 ===")
            current_url = bot.driver.current_url.lower()
            page_source = bot.driver.page_source.lower()
            
            if "onboarding" in current_url:
                print("✅ 成功跳转到onboarding页面！")
            elif "email" in current_url or "verify" in current_url:
                print("✅ 跳转到邮箱验证页面！")
            elif "welcome" in page_source or "success" in page_source:
                print("✅ 检测到成功页面！")
            else:
                print(f"⚠️ 当前页面URL: {current_url}")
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
