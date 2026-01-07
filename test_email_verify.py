"""
测试Windsurf邮箱验证流程
关键发现：点击Continue后需要检查邮箱验证链接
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

def check_email_verification_prompt(driver):
    """检查是否显示邮箱验证提示"""
    print("\n=== 检查邮箱验证提示 ===")
    
    # 查找包含"verify"、"email"、"check"、"confirm"等关键词的元素
    keywords = ["verify", "email", "check", "confirm", "sent", "link"]
    
    for keyword in keywords:
        try:
            elements = driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{keyword}')]")
            for el in elements:
                if el.is_displayed():
                    text = el.text.strip()[:200]
                    tag = el.tag_name
                    print(f"  [{keyword}] <{tag}>: {text}")
        except Exception as e:
            pass
    
    # 检查特定的选择器
    selectors = [
        "[class*='email']", "[class*='verify']", "[class*='sent']",
        "[class*='link']", "[class*='confirm']", "[class*='pending']",
        "[role='status']", "[role='alert']", "[aria-live]"
    ]
    
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in elements:
                if el.is_displayed() and el.text.strip():
                    text = el.text.strip()[:100]
                    print(f"  选择器 '{selector}': {text}")
        except:
            pass

def check_page_state_after_submit(driver):
    """检查提交后的页面状态"""
    print("\n=== 检查提交后页面状态 ===")
    
    # 检查所有文本内容
    body_text = driver.find_element(By.TAG_NAME, "body").text
    print(f"页面主要内容预览:\n{body_text[:500]}...")
    
    # 检查是否有隐藏的form或验证步骤
    hidden_forms = driver.find_elements(By.CSS_SELECTOR, "form[style*='display: none'], form[style*='display:none']")
    print(f"隐藏表单数量: {len(hidden_forms)}")
    
    # 检查是否有额外的输入框（验证码输入等）
    extra_inputs = driver.find_elements(By.CSS_SELECTOROR, "input:not([name='firstName']):not([name='lastName']):not([name='email']):not([name='agreeTOS'])")
    print(f"额外输入框数量: {len(extra_inputs)}")
    for inp in extra_inputs[:5]:
        try:
            name = inp.get_attribute('name') or ''
            type_ = inp.get_attribute('type') or ''
            if name:
                print(f"  {name} ({type_})")
        except:
            pass

def check_if_waiting_for_verification(driver):
    """检查是否在等待邮箱验证"""
    print("\n=== 检查等待邮箱验证状态 ===")
    
    # 页面状态指示器
    page_source = driver.page_source.lower()
    
    # 检查关键消息
    messages = [
        ("check your email", "请检查邮箱"),
        ("verify your email", "验证邮箱"),
        ("email sent", "邮件已发送"),
        ("click the link", "点击链接"),
        ("confirm your email", "确认邮箱"),
        ("verify your account", "验证账户"),
        ("we sent", "我们已发送"),
        ("verification link", "验证链接")
    ]
    
    found_messages = []
    for eng, chn in messages:
        if eng in page_source:
            found_messages.append(chn)
            print(f"  ✅ 发现: {chn}")
    
    if not found_messages:
        print("  未发现明显的邮箱验证提示")
    
    # 检查按钮变化
    buttons = driver.find_elements(By.TAG_NAME, "button")
    for btn in buttons:
        try:
            if btn.is_displayed():
                text = btn.text.strip().lower()
                if 'resend' in text or 'send again' in text or 'retry' in text:
                    print(f"  发现重发按钮: {btn.text.strip()}")
        except:
            pass
    
    return len(found_messages) > 0

def main():
    print("=== 测试Windsurf邮箱验证流程 ===")
    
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
            print(f"填写邮箱: {email_input.get_attribute('value')}")
            
            # 勾选复选框
            try:
                checkbox = bot.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                if not checkbox.is_selected():
                    checkbox.click()
                    print("已勾选隐私协议")
            except Exception as e:
                print(f"勾选复选框失败: {e}")
            
            time.sleep(1)
            
            # 点击Continue
            print("\n点击Continue按钮...")
            submit_btn = bot.driver.find_element(By.XPATH, "//button[contains(., 'Continue')]")
            bot.driver.execute_script("arguments[0].click();", submit_btn)
            
            time.sleep(3)
            
            print(f"\n点击后URL: {bot.driver.current_url}")
            print(f"点击后标题: {bot.driver.title}")
            
            # 检查邮箱验证提示
            check_email_verification_prompt(bot.driver)
            
            # 检查页面状态
            check_page_state_after_submit(bot.driver)
            
            # 检查是否在等待验证
            is_waiting = check_if_waiting_for_verification(bot.driver)
            
            if is_waiting:
                print("\n✅ 检测到邮箱验证流程")
                print("   Windsurf注册流程：")
                print("   1. 填写邮箱后点击Continue")
                print("   2. 系统发送验证邮件")
                print("   3. 用户需要点击邮件中的链接验证邮箱")
                print("   4. 验证后才能继续设置密码和完成注册")
            else:
                print("\n⚠️ 未检测到邮箱验证提示")
                print("   可能流程与预期不同")
            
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
