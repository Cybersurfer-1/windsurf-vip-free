"""
使用高级反检测配置测试Windsurf注册流程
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


def check_automation_detection(driver):
    """检查是否被检测为自动化"""
    print("\n=== 检查自动化检测 ===")
    
    detection_results = {}
    
    # 检查webdriver
    webdriver = driver.execute_script("return navigator.webdriver;")
    detection_results['webdriver'] = webdriver
    print(f"navigator.webdriver: {webdriver}")
    
    # 检查 CDP 检测
    cdp_detected = driver.execute_script("""
        var detected = false;
        
        // 检查自动化相关变量
        if (window.cdc_AsQ5 !== undefined) detected = true;
        if (window.cdc_asdqwe_foo !== undefined) detected = true;
        
        // 检查automation测试
        if (window.callSelenium !== undefined) detected = true;
        if (window.webdriver !== undefined) detected = true;
        
        return detected;
    """)
    detection_results['cdp_detection'] = cdp_detected
    print(f"CDP检测: {cdp_detected}")
    
    # 检查Chrome DevTools Protocol
    is_headless = driver.execute_script("return navigator.userAgent.includes('Headless');")
    detection_results['headless'] = is_headless
    print(f"Headless: {is_headless}")
    
    # 检查插件
    plugins = driver.execute_script("return navigator.plugins.length;")
    detection_results['plugins_count'] = plugins
    print(f"插件数量: {plugins}")
    
    return detection_results


def check_turnstile_status(driver):
    """检查Turnstile验证状态"""
    print("\n=== 检查Turnstile验证 ===")
    
    turnstile_info = {}
    
    # 检查是否存在Turnstile iframe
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
        print(f"      src={iframe['src'][:80]}...")
    
    # 检查是否已验证
    is_verified = driver.execute_script("""
        // 检查Turnstile令牌
        var tokenInputs = document.querySelectorAll('[name="cf-turnstile-response"]');
        if (tokenInputs.length > 0) {
            return tokenInputs[0].value.length > 0;
        }
        
        // 检查页面上的验证标记
        var challengeForm = document.querySelector('.challenge-form');
        if (challengeForm) {
            return false;
        }
        
        return true;
    """)
    
    turnstile_info['verified'] = is_verified
    print(f"验证状态: {'已验证' if is_verified else '未验证'}")
    
    return turnstile_info


def try_register_with_stealth():
    """使用反检测配置尝试注册"""
    print("=== 使用高级反检测配置测试注册 ===")
    
    driver = None
    
    try:
        # 创建反检测浏览器
        print("启动反检测浏览器...")
        from stealth_config import create_stealth_driver
        driver = create_stealth_driver()
        
        # 等待页面加载
        driver.get(REGISTER_URL)
        print(f"打开页面: {driver.current_url}")
        
        # 等待页面完全加载
        time.sleep(5)
        
        # 检查自动化检测
        detection = check_automation_detection(driver)
        
        if detection['webdriver'] is not False:
            print("⚠️ navigator.webdriver 未正确隐藏")
        else:
            print("✅ navigator.webdriver 已正确隐藏")
        
        # 检查Turnstile
        turnstile = check_turnstile_status(driver)
        
        if len(turnstile['iframes']) > 0 and not turnstile['verified']:
            print("\n检测到Turnstile验证，需要等待验证完成...")
            
            # 等待验证完成
            for i in range(30):
                time.sleep(2)
                turnstile = check_turnstile_status(driver)
                if turnstile['verified']:
                    print("✅ Turnstile验证已完成")
                    break
                print(f"等待验证... ({i+1}/30)")
            
            if not turnstile['verified']:
                print("⚠️ Turnstile验证未完成，继续尝试...")
        
        # 重新检查自动化检测
        print("\n验证后再次检查自动化检测...")
        detection = check_automation_detection(driver)
        
        # 查找并填写表单
        print("\n=== 填写注册表单 ===")
        
        # 查找firstName
        try:
            first_name_input = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.NAME, "firstName"))
            )
            print("找到firstName输入框")
            
            # 拟人化输入
            HumanBehavior.human_type(first_name_input, "Test")
            print("填写firstName完成")
        except Exception as e:
            print(f"填写firstName失败: {e}")
            return False
        
        # 查找lastName
        try:
            last_name_input = driver.find_element(By.NAME, "lastName")
            HumanBehavior.human_type(last_name_input, "User")
            print("填写lastName完成")
        except Exception as e:
            print(f"填写lastName失败: {e}")
            return False
        
        # 查找email
        try:
            email_input = driver.find_element(By.NAME, "email")
            test_email = f"test{int(time.time())}_{random.randint(1000,9999)}@gmail.com"
            HumanBehavior.human_type(email_input, test_email)
            print(f"填写email完成: {test_email}")
        except Exception as e:
            print(f"填写email失败: {e}")
            return False
        
        # 勾选复选框
        try:
            checkbox = driver.find_element(By.XPATH, "//input[@type='checkbox']")
            if checkbox.is_displayed() and not checkbox.is_selected():
                # 拟人化点击复选框
                HumanBehavior.human_click(driver, checkbox)
                print("勾选复选框完成")
        except Exception as e:
            print(f"勾选复选框失败: {e}")
        
        # 随机滚动页面
        HumanBehavior.human_scroll(driver, 'down')
        time.sleep(1)
        HumanBehavior.human_scroll(driver, 'up')
        time.sleep(1)
        
        # 查找并点击Continue
        print("\n=== 点击Continue按钮 ===")
        
        continue_btn = None
        selectors = [
            "//button[@type='submit']",
            "//button[contains(., 'Continue')]",
            "//button[contains(., 'continue')]",
            "//button[contains(., 'Continue')]",
            "//button[@data-testid='submit-button']"
        ]
        
        for selector in selectors:
            try:
                btns = driver.find_elements(By.XPATH, selector)
                for btn in btns:
                    if btn.is_displayed() and btn.is_enabled():
                        text = btn.text.strip()
                        if text and 'continue' in text.lower():
                            continue_btn = btn
                            print(f"找到Continue按钮: {selector}")
                            break
                if continue_btn:
                    break
            except:
                continue
        
        if not continue_btn:
            print("未找到Continue按钮")
            return False
        
        # 拟人化点击
        print("拟人化点击Continue...")
        HumanBehavior.human_click(driver, continue_btn)
        
        # 等待页面变化
        print("等待页面响应...")
        time.sleep(5)
        
        # 检查结果
        print(f"\n点击后URL: {driver.current_url}")
        print(f"点击后标题: {driver.title}")
        
        if "password" in driver.current_url.lower() or "/register" not in driver.current_url:
            print("✅ 成功跳转到下一步！")
            return True
        else:
            print("⚠️ 页面未跳转")
            
            # 检查是否有错误提示
            try:
                error_elements = driver.find_elements(By.XPATH, 
                    "//*[contains(@class, 'error') or contains(@class, 'Error') or contains(@class, 'invalid')]"
                )
                for elem in error_elements:
                    if elem.is_displayed():
                        print(f"错误提示: {elem.text}")
            except:
                pass
            
            return False
        
    except Exception as e:
        print(f"测试过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if driver:
            print("\n保持浏览器打开用于检查...")
            input("按Enter关闭...")
            driver.quit()


def test_automation_bypass():
    """测试自动化绕过效果"""
    print("=== 测试自动化检测绕过 ===")
    
    driver = None
    
    try:
        from stealth_config import create_stealth_driver
        driver = create_stealth_driver()
        
        # 打开测试页面
        driver.get(REGISTER_URL)
        time.sleep(3)
        
        # 检查检测结果
        detection = check_automation_detection(driver)
        
        # 多次检查确保一致性
        for i in range(3):
            time.sleep(1)
            webdriver = driver.execute_script("return navigator.webdriver;")
            if webdriver is not False:
                print(f"⚠️ 第{i+1}次检查: webdriver = {webdriver}")
        
        print("\n检测结果汇总:")
        for key, value in detection.items():
            status = "✅" if key == 'webdriver' and value is False else "⚠️" if key == 'webdriver' and value is not False else "ℹ️"
            print(f"  {status} {key}: {value}")
        
        return detection
        
    except Exception as e:
        print(f"测试失败: {e}")
        return None
    
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    # 先测试自动化检测绕过
    result = test_automation_bypass()
    
    if result:
        print("\n" + "="*50)
        if result.get('webdriver') is False:
            print("✅ 自动化检测已成功绕过！")
            print("继续完整注册流程测试...")
            
            # 运行完整注册测试
            try_register_with_stealth()
        else:
            print("⚠️ 自动化检测绕过失败")
            print("需要进一步调整反检测配置")
