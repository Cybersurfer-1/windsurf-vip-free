"""
Configuration module for the Windsurf account registration program
"""
import os
import logging
try:
    import tkinter as tk
    from tkinter import ttk
except Exception:
    tk = None
    ttk = None

try:
    import ttkbootstrap as ttk
    from ttkbootstrap.constants import *
except Exception:
    ttk = None

try:
    import ctypes
except Exception:
    ctypes = None

# GUI settings
WINDOW_TITLE = "Windsurf账号注册工具（无限使用pro用户功能）"
WINDOW_WIDTH = 990
WINDOW_HEIGHT = 1300
WINDOW_GEOMETRY = f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+100+100"  # 设置窗口位置在屏幕左上角

# Default values
DEFAULT_EMAIL_PREFIX = "windsurf"
DEFAULT_EMAIL_DOMAIN = "2925.com"
DEFAULT_PASSWORD = os.environ.get("WINDSURF_PASSWORD", "asdf1234")

# Email domains
EMAIL_DOMAINS = [
    "2925.com",
    "gmail.com"
]

# 项目根目录
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Chrome settings - 自动检测系统Chrome或使用便携版
def find_chrome_executable():
    """自动查找系统中的Chrome浏览器"""
    # Allow override for CI/Linux
    env_bin = (os.environ.get("WINDSURF_CHROME_BINARY") or os.environ.get("CHROME_BIN") or "").strip()
    if env_bin:
        return env_bin

    # Non-Windows: prefer common Chromium/Chrome locations
    if os.name != "nt":
        linux_candidates = [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
        ]
        for path in linux_candidates:
            if os.path.exists(path):
                return path
        return ""

    import winreg
    
    # 常见的Chrome安装路径
    possible_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(ROOT_DIR, "chrome", "chrome.exe"),
    ]
    
    # 尝试从注册表获取Chrome路径
    try:
        reg_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Update\Clients\{8A69D345-D564-463C-AFF1-A69D9E530F96}")
        chrome_path = winreg.QueryValueEx(reg_key, "pv")[0]
        chrome_path = chrome_path.split("-")[0]
        chrome_path = os.path.join(chrome_path, "chrome.exe")
        if os.path.exists(chrome_path):
            return chrome_path
    except:
        pass
    
    # 尝试常见的安装路径
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    return os.path.join(ROOT_DIR, "chrome", "chrome.exe")

CHROME_EXECUTABLE = find_chrome_executable()
CHROME_DRIVER = os.path.join(ROOT_DIR, "chrome", "chromedriver.exe")

# URLs
BASE_URL = "https://codeium.com"
REGISTER_URL = f"{BASE_URL}/windsurf/signup"
PROFILE_URL = f"{BASE_URL}/profile"
ONBOARDING_NAME_URL = f"{BASE_URL}/onboarding/name"
ONBOARDING_ABOUT_URL = f"{BASE_URL}/onboarding/about"
ONBOARDING_SOURCE_URL = f"{BASE_URL}/onboarding/source"

# Timeouts
PAGE_LOAD_TIMEOUT = 60
ELEMENT_WAIT_TIMEOUT = 20
RETRY_INTERVAL = 2

# Cloudflare/Turnstile settings
CLOUDFLARE_TIMEOUT = 120
CLOUDFLARE_RETRY_COUNT = 3
CLOUDFLARE_CHECK_INTERVAL = 5
ALLOW_HEADLESS_TURNSTILE_WAIT = True
TURNSTILE_WAIT_TIMEOUT = 90

# Email settings
OTP_SENDER_CONTAINS = "Codeium"
OTP_SUBJECT_CONTAINS = "verification"

# Proxy settings
PROXY_SERVER = ""  # e.g. "http://127.0.0.1:7890"

# Chrome user data directory
CHROME_USER_DATA_DIR = os.path.join(ROOT_DIR, "chrome", "userdata")
CHROME_TEMP_DIR = os.path.join(ROOT_DIR, "chrome", "temp")

# 确保目录存在
try:
    if CHROME_EXECUTABLE:
        os.makedirs(os.path.dirname(CHROME_EXECUTABLE), exist_ok=True)
except Exception:
    pass
os.makedirs(CHROME_USER_DATA_DIR, exist_ok=True)
os.makedirs(CHROME_TEMP_DIR, exist_ok=True)

# 检查必要文件
if CHROME_EXECUTABLE and (not os.path.exists(CHROME_EXECUTABLE)):
    logging.error(f"Chrome可执行文件不存在: {CHROME_EXECUTABLE}")
if not os.path.exists(CHROME_DRIVER):
    logging.error(f"ChromeDriver不存在: {CHROME_DRIVER}")

# URLs
BASE_URL = (os.environ.get("WINDSURF_BASE_URL") or "https://windsurf.com").rstrip("/")
REGISTER_URL = f"{BASE_URL}/account/register"
PROFILE_URL = f"{BASE_URL}/profile"
ONBOARDING_NAME_URL = f"{BASE_URL}/account/onboarding?page=name"
ONBOARDING_ABOUT_URL = f"{BASE_URL}/account/onboarding?page=about"
ONBOARDING_SOURCE_URL = f"{BASE_URL}/account/onboarding?page=source"

OTP_SENDER_CONTAINS = (os.environ.get("OTP_SENDER_CONTAINS") or "windsurf").strip()
OTP_SUBJECT_CONTAINS = (os.environ.get("OTP_SUBJECT_CONTAINS") or "Verify your Email with Windsurf").strip()

# Timeouts
PAGE_LOAD_TIMEOUT = 30  # 页面加载超时时间
ELEMENT_WAIT_TIMEOUT = 20  # 元素等待超时时间
RETRY_INTERVAL = 2  # 重试间隔时间

# Log settings
LOG_FILE = os.path.join(ROOT_DIR, 'output.log')  
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Cloudflare settings
CLOUDFLARE_TIMEOUT = 120
CLOUDFLARE_RETRY_COUNT = 3
CLOUDFLARE_CHECK_INTERVAL = 2

# Proxy settings
HTTP_PROXY = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
HTTPS_PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
PROXY_SERVER = os.environ.get("WINDSURF_PROXY")  # 专门为 Windsurf 设置的代理
