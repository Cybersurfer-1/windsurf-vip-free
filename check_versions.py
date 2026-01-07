"""
检查Chrome和ChromeDriver版本
"""
import subprocess
import os

# 获取Chrome版本
chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.getcwd(), "chrome", "chrome.exe")
]

print("=== Chrome版本 ===")
for path in chrome_paths:
    if os.path.exists(path):
        print(f"找到Chrome: {path}")
        try:
            result = subprocess.run([path, '--version'], capture_output=True, text=True)
            print(f"版本: {result.stdout.strip()}")
        except Exception as e:
            print(f"获取版本失败: {e}")
        break

# 获取ChromeDriver版本
chromedriver_path = os.path.join(os.getcwd(), "chrome", "chromedriver.exe")
print("\n=== ChromeDriver版本 ===")
if os.path.exists(chromedriver_path):
    print(f"找到ChromeDriver: {chromedriver_path}")
    try:
        result = subprocess.run([chromedriver_path, '--version'], capture_output=True, text=True)
        print(f"版本: {result.stdout.strip()}")
    except Exception as e:
        print(f"获取版本失败: {e}")
else:
    print("ChromeDriver不存在")

# 尝试使用webdriver-manager检测版本
print("\n=== 尝试使用webdriver-manager ===")
try:
    from webdriver_manager.chrome import ChromeDriverManager
    from webdriver_manager.core.os_manager import ChromeType
    from selenium.webdriver.chrome.service import Service
    
    # 检测Chrome版本
    from webdriver_manager.core.os_manager import ChromeBinManager
    manager = ChromeBinManager()
    chrome_version = manager.chrome_version()
    print(f"webdriver-manager检测的Chrome版本: {chrome_version}")
except Exception as e:
    print(f"webdriver-manager检测失败: {e}")
