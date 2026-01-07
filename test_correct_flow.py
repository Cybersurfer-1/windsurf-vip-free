"""
修正后的注册流程：
1. 打开页面 → 填写基本信息 → 点击Continue → 此时触发Cloudflare验证
2. 验证通过 → 跳转到密码页面 → 填写密码
"""
import sys
import time
import random

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from stealth_config import StealthConfig, HumanBehavior
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def check_turnstile_status(driver):
    """检查Turnstile验证状态"""
    turnstile_info = {}
    
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    turnstile_iframes = []
    
    for iframe in iframes:
        try:
            src = iframe.get_attribute('src') or ''
            if 'turnstile' in src.lower() or 'challenges' in src.lower():
                turnstile_iframes.append({
                    'src': src[:100],
                    'visible': iframe.is_displayed()
                })
        except:
            pass
    
    turnstile_info['iframes'] = turnstile_iframes
    print(f"Turnstile iframe数量: {len(turnstile_iframes)}")
    
    for i, iframe in enumerate(turnstile_iframes):
        print(f"  [{i}] visible={iframe['visible']}")
    
    return turnstile_info


def wait_for_turnstile_completion(driver, timeout=60):
    """等待Turnstile验证完成"""
    print("\n=== 等待Turnstile验证 ===")
    
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        # 检查是否有Turnstile iframe
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        turnstile_visible = False
        
        for iframe in iframes:
            try:
                src = iframe.get_attribute('src') or ''
                if 'turnstile' in src.lower():
                    if iframe.is_displayed():
                        turnstile_visible = True
                        print("  Turnstile验证框可见，等待完成...")
                        break
            except:
                pass
        
        if not turnstile_visible:
            # 验证已完成，检查页面状态
            current_url = driver.current_url
            
            # 如果URL变化或检测到密码页面，说明验证通过
            page_source = driver.page_source.lower()
            if "password" in current_url.lower() or "create password" in page_source:
                print("✅ Turnstile验证通过！已到达密码页面")
                return True
            
            print(f"  验证完成，URL: {current_url}")
            
            # 再等一下看是否跳转
            time.sleep(2)
            
            if "password" in driver.current_url.lower():
                print("✅ 已到达密码页面")
                return True
        
        time.sleep(2)
    
    print("⚠️ 等待验证超时")
    return False


def fill_basic_info(driver):
    """填写基本信息"""
    print("\n=== 填写基本信息 ===")
    
    try:
        first_name_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "firstName"))
        )
        print("找到firstName输入框")
        HumanBehavior.human_type(first_name_input, "Test")
        print("填写firstName完成")
    except Exception as e:
        print(f"填写firstName失败: {e}")
        return False
    
    try:
        last_name_input = driver.find_element(By.NAME, "lastName")
        HumanBehavior.human_type(last_name_input, "User")
        print("填写lastName完成")
    except Exception as e:
        print(f"填写lastName失败: {e}")
        return False
    
    try:
        email_input = driver.find_element(By.NAME, "email")
        test_email = f"test{int(time.time())}_{random.randint(1000,9999)}@gmail.com"
        HumanBehavior.human_type(email_input, test_email)
        print(f"填写email完成: {test_email}")
    except Exception as e:
        print(f"填写email失败: {e}")
        return False
    
    try:
        checkbox = driver.find_element(By.XPATH, "//input[@type='checkbox']")
        if checkbox.is_displayed() and not checkbox.is_selected():
            HumanBehavior.human_click(driver, checkbox)
            print("勾选复选框完成")
    except Exception as e:
        print(f"勾选复选框失败: {e}")
    
    return True


def click_continue(driver):
    """点击Continue按钮"""
    print("\n=== 点击Continue按钮 ===")
    
    continue_btn = None
    selectors = [
        "//button[@type='submit']",
        "//button[contains(., 'Continue')]",
        "//button[contains(., 'continue')]",
    ]
    
    for selector in selectors:
        try:
            btns = driver.find_elements(By.XPATH, selector)
            for btn in btns:
                if btn.is_displayed() and btn.is_enabled():
                    text = btn.text.strip().lower()
                    if 'continue' in text:
                        continue_btn = btn
                        print(f"找到Continue按钮: {selector}")
                        break
            if continue_btn:
                break
        except:
            continue
    
    if not continue_btn:
        print("❌ 未找到Continue按钮")
        return False
    
    print("点击Continue...")
    HumanBehavior.human_click(driver, continue_btn)
    return True


def fill_password_page(driver):
    """填写密码页面"""
    print("\n=== 填写密码页面 ===")
    
    test_password = f"Test{random.randint(1000,9999)}@abc"
    print(f"测试密码: {test_password}")
    
    try:
        password_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "password"))
        )
        HumanBehavior.human_type(password_input, test_password)
        print("填写密码完成")
    except Exception as e:
        print(f"填写密码失败: {e}")
        return False
    
    try:
        confirm_input = driver.find_element(By.NAME, "confirmPassword")
        HumanBehavior.human_type(confirm_input, test_password)
        print("填写密码确认完成")
    except Exception as e:
        print(f"填写密码确认失败: {e}")
        return False
    
    return True


def click_create_account(driver):
    """点击Create Account按钮"""
    print("\n=== 点击Create Account ===")
    
    selectors = [
        "//button[contains(., 'Create Account')]",
        "//button[contains(., 'create account')]",
        "//button[@type='submit']"
    ]
    
    for selector in selectors:
        try:
            btns = driver.find_elements(By.XPATH, selector)
            for btn in btns:
                if btn.is_displayed() and btn.is_enabled():
                    text = btn.text.strip().lower()
                    if 'create' in text and 'account' in text:
                        print(f"找到Create Account按钮")
                        HumanBehavior.human_click(driver, btn)
                        return True
        except:
            continue
    
    print("❌ 未找到Create Account按钮")
    return False


def test_correct_flow():
    """测试正确的注册流程"""
    print("=== 修正后的注册流程测试 ===")
    
    driver = None
    
    try:
        from stealth_config import create_stealth_driver
        driver = create_stealth_driver()
        
        # 步骤1: 打开页面
        print("\n步骤1: 打开页面")
        driver.get(REGISTER_URL)
        time.sleep(3)
        print(f"当前URL: {driver.current_url}")
        
        # 步骤2: 填写基本信息
        print("\n步骤2: 填写基本信息")
        if not fill_basic_info(driver):
            return False
        
        time.sleep(1)
        
        # 步骤3: 点击Continue（此时可能触发Cloudflare验证）
        print("\n步骤3: 点击Continue按钮")
        if not click_continue(driver):
            return False
        
        # 步骤4: 等待验证完成并跳转到密码页面
        print("\n步骤4: 等待Cloudflare验证")
        print("⚠️ 如果出现验证框，请手动完成验证...")
        
        # 等待验证完成
        start_wait = time.time()
        verified = False
        
        while time.time() - start_wait < 90:
            current_url = driver.current_url
            page_source = driver.page_source.lower()
            
            # 检查是否到达密码页面
            if "password" in current_url.lower() or "create password" in page_source:
                print("✅ 到达密码页面，验证通过！")
                verified = True
                break
            
            # 检查是否还有验证框
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            has_turnstile = False
            for iframe in iframes:
                try:
                    src = iframe.get_attribute('src') or ''
                    if 'turnstile' in src.lower() and iframe.is_displayed():
                        has_turnstile = True
                        print("  Turnstile验证框仍显示...")
                        break
                except:
                    pass
            
            if not has_turnstile:
                # 验证框消失了，检查是否跳转
                if "password" not in current_url.lower():
                    print(f"  验证框消失，URL: {current_url}")
            
            time.sleep(2)
        
        if not verified:
            print("⚠️ 等待超时，但尝试继续...")
        
        print(f"\n当前URL: {driver.current_url}")
        print(f"当前标题: {driver.title}")
        
        # 检查是否在密码页面
        if "password" not in driver.current_url.lower():
            print("❌ 未到达密码页面")
            
            # 保存截图
            try:
                driver.save_screenshot(r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free\debug_screenshot.png")
                print("截图已保存: debug_screenshot.png")
            except:
                pass
            
            return False
        
        # 步骤5: 填写密码
        print("\n步骤5: 填写密码")
        if not fill_password_page(driver):
            return False
        
        time.sleep(1)
        
        # 步骤6: 点击Create Account
        print("\n步骤6: 点击Create Account")
        if not click_create_account(driver):
            return False
        
        # 等待完成
        time.sleep(5)
        
        print(f"\n最终URL: {driver.current_url}")
        print(f"最终标题: {driver.title}")
        
        # 检查是否注册成功
        if "welcome" in driver.current_url.lower() or "success" in driver.title.lower():
            print("✅ 注册成功！")
            return True
        elif "verify" in driver.current_url.lower() or "email" in driver.current_url.lower():
            print("⚠️ 需要邮箱验证，请查收邮件")
            return True
        else:
            print("⚠️ 注册流程完成，但结果未知")
            return True
        
    except Exception as e:
        print(f"测试过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if driver:
            print("\n保持浏览器打开...")
            input("按Enter关闭...")
            driver.quit()


if __name__ == "__main__":
    test_correct_flow()
