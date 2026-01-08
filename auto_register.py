"""
Automated registration module for the Windsurf account registration program
"""
import os
import time
import logging
import random
import json
import ddddocr
from PIL import Image
from io import BytesIO
import undetected_chromedriver as uc
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
from config import (
    REGISTER_URL,
    PROFILE_URL,
    CHROME_EXECUTABLE,
    CHROME_DRIVER,
    CHROME_USER_DATA_DIR,
    CHROME_TEMP_DIR,
    PAGE_LOAD_TIMEOUT,
    ELEMENT_WAIT_TIMEOUT,
    RETRY_INTERVAL,
    ONBOARDING_NAME_URL,
    ONBOARDING_ABOUT_URL,
    ONBOARDING_SOURCE_URL,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    CLOUDFLARE_TIMEOUT,
    CLOUDFLARE_RETRY_COUNT,
    CLOUDFLARE_CHECK_INTERVAL,
    OTP_SENDER_CONTAINS,
    OTP_SUBJECT_CONTAINS,
    BASE_URL,
    PROXY_SERVER,
    ALLOW_HEADLESS_TURNSTILE_WAIT,
    TURNSTILE_WAIT_TIMEOUT,
)
from utils import show_message, clean_all_chrome_data, check_chrome_versions
from email_verifier import EmailVerifier
from mailtm_client import MailTmClient
import ctypes
import cv2
import numpy as np
import base64

try:
    from turnstile_solver import Solver as TurnstileSolver
    HAS_TURNSTILE_SOLVER = True
except ImportError:
    HAS_TURNSTILE_SOLVER = False
    logging.warning("turnstile_solver 库未安装")

# 配置webdriver-manager使用国内镜像
os.environ['WDM_LOCAL'] = '1'
os.environ['WDM_SSL_VERIFY'] = '0'

class _SessionExportedBeforeSubmit(Exception):
    pass

class RegistrationBot:
    def __init__(self, headless=False):
        self.headless = headless
        self.driver = None
        self.wait = None
        self.mail_client = MailTmClient()
        self._skip_cleanup = False
        self._override_user_agent = (os.environ.get("WINDSURF_USER_AGENT") or "").strip() or None
        self.export_session_before_submit = (os.environ.get("EXPORT_SESSION_BEFORE_SUBMIT") or "").strip().lower() in [
            "1",
            "true",
            "yes",
        ]
        self.session_file = (os.environ.get("SESSION_FILE") or "").strip() or os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "artifacts",
            "session.json",
        )
        # 初始化 OCR 引擎
        try:
            self.ocr = ddddocr.DdddOcr(show_ad=False)
        except Exception as e:
            logging.error(f"OCR 初始化失败: {e}")
            self.ocr = None
        try:
            clean_all_chrome_data()  # 移除参数
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")

    def _dump_debug_artifacts(self, tag: str = "debug"):
        try:
            if not self.driver:
                return
            ts = time.strftime("%Y%m%d_%H%M%S")
            out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")
            os.makedirs(out_dir, exist_ok=True)

            safe_tag = "".join(ch for ch in (tag or "debug") if ch.isalnum() or ch in ["-", "_ "]).strip().replace(" ", "_")
            prefix = f"{ts}_{safe_tag}" if safe_tag else ts

            try:
                png_path = os.path.join(out_dir, f"{prefix}.png")
                self.driver.save_screenshot(png_path)
            except Exception as e:
                logging.warning(f"保存截图失败: {e}")

            try:
                html_path = os.path.join(out_dir, f"{prefix}.html")
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source or "")
            except Exception as e:
                logging.warning(f"保存HTML失败: {e}")

            try:
                meta_path = os.path.join(out_dir, f"{prefix}.txt")
                with open(meta_path, "w", encoding="utf-8") as f:
                    f.write(f"url={self.driver.current_url}\n")
                    f.write(f"title={self.driver.title}\n")
            except Exception:
                pass
        except Exception:
            pass

    def _get_web_storage(self):
        try:
            return self.driver.execute_script(
                """
                function dumpStorage(s) {
                    const out = {};
                    for (let i = 0; i < s.length; i++) {
                        const k = s.key(i);
                        out[k] = s.getItem(k);
                    }
                    return out;
                }
                return {
                    localStorage: dumpStorage(window.localStorage),
                    sessionStorage: dumpStorage(window.sessionStorage)
                };
                """
            )
        except Exception:
            return {"localStorage": {}, "sessionStorage": {}}

    def _set_web_storage(self, local_storage: dict, session_storage: dict):
        try:
            self.driver.execute_script(
                """
                function setStorage(s, obj) {
                    if (!obj) return;
                    for (const [k, v] of Object.entries(obj)) {
                        try { s.setItem(k, v); } catch (e) {}
                    }
                }
                setStorage(window.localStorage, arguments[0]);
                setStorage(window.sessionStorage, arguments[1]);
                """,
                local_storage or {},
                session_storage or {},
            )
        except Exception:
            pass

    def export_browser_session(self, file_path: str):
        if not self.driver:
            raise RuntimeError("driver not initialized")

        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)

        payload = {
            "url": self.driver.current_url,
            "cookies": self.driver.get_cookies(),
            "storage": self._get_web_storage(),
        }

        try:
            payload["user_agent"] = self.driver.execute_script("return navigator.userAgent")
        except Exception:
            payload["user_agent"] = None

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        logging.info(f"已导出浏览器会话: {file_path}")

    def import_browser_session(self, file_path: str, base_url: str = None):
        if not self.driver:
            raise RuntimeError("driver not initialized")

        with open(file_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        target_base = base_url or BASE_URL
        self.driver.get(target_base)
        time.sleep(2)

        cookies = payload.get("cookies") or []
        for c in cookies:
            try:
                cc = dict(c)
                for k in ["sameSite", "hostOnly", "session", "storeId"]:
                    if k in cc:
                        cc.pop(k, None)
                if "expiry" in cc and cc["expiry"] is not None:
                    try:
                        cc["expiry"] = int(cc["expiry"])
                    except Exception:
                        cc.pop("expiry", None)

                self.driver.add_cookie(cc)
            except Exception:
                continue

        storage = payload.get("storage") or {}
        self._set_web_storage(storage.get("localStorage") or {}, storage.get("sessionStorage") or {})

        target_url = payload.get("url") or target_base
        self.driver.get(target_url)
        time.sleep(3)

        logging.info(f"已导入浏览器会话并跳转: {target_url}")

    def replay_final_submit(self, session_file: str, base_url: str = None, timeout: int = 60) -> bool:
        try:
            # Try to reuse exported user-agent to reduce session invalidation.
            try:
                with open(session_file, "r", encoding="utf-8") as f:
                    payload = json.load(f)
                ua = (payload.get("user_agent") or "").strip()
                if ua:
                    self._override_user_agent = ua
            except Exception:
                pass

            if not self.setup_driver():
                return False

            self.import_browser_session(session_file, base_url=base_url)

            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    url = (self.driver.current_url or "").lower()
                    if "/profile" in url or "/download" in url:
                        return True
                except Exception:
                    pass

                try:
                    btn = self._find_continue_button()
                    if btn and btn.is_enabled():
                        try:
                            self.driver.execute_script("arguments[0].click();", btn)
                        except Exception:
                            try:
                                self.human_click(btn)
                            except Exception:
                                pass
                except Exception:
                    pass

                time.sleep(2)

            self._dump_debug_artifacts(tag="replay_timeout")
            return False
        except Exception as e:
            logging.error(f"replay_final_submit error: {e}")
            self._dump_debug_artifacts(tag="replay_exception")
            return False
        
    def setup_driver(self):
        """Setup Chrome driver with undetected-chromedriver and anti-detection measures"""
        try:
            # Clean all Chrome data
            clean_all_chrome_data()
            
            # Setup Chrome options for undetected-chromedriver
            options = uc.ChromeOptions()
            
            # 如果Chrome可执行文件存在，则指定路径
            if os.path.exists(CHROME_EXECUTABLE):
                options.binary_location = CHROME_EXECUTABLE
            
            # 如果ChromeDriver存在，使用本地驱动
            if os.path.exists(CHROME_DRIVER):
                logging.info(f"使用本地ChromeDriver: {CHROME_DRIVER}")
                service = Service(CHROME_DRIVER)
            else:
                service = None
            
            # 基础设置
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-popup-blocking')
            # 启用远程调试端口，以便其他工具或调试器可以连接浏览器
            options.add_argument('--remote-debugging-port=9222')
            if getattr(self, "_override_user_agent", None):
                options.add_argument(f"--user-agent={self._override_user_agent}")

            if self.headless:
                options.add_argument('--headless=new')
            
            # 拟人化设置 - 模拟真实用户行为
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-infobars')
            
            # 页面加载策略 - 使用normal策略确保页面完全加载
            options.page_load_strategy = 'normal'
            
            # 设置用户数据目录
            options.add_argument(f'--user-data-dir={CHROME_USER_DATA_DIR}')
            options.add_argument(f'--disk-cache-dir={CHROME_TEMP_DIR}')
            
            # 语言和地区设置
            options.add_argument('--lang=zh-CN')
            options.add_experimental_option('prefs', {
                'intl.accept_languages': 'zh-CN,zh,en-US,en',
                'credentials_enable_service': False,
                'profile.password_manager_enabled': False
            })
            
            # 设置窗口大小
            # 页面加载策略 - 不等待所有资源（解决渲染超时）
            options.page_load_strategy = 'none'
            # 使用undetected-chromedriver创建浏览器实例
            logging.info("正在初始化undetected-chromedriver...")
            
            # 如果本地存在ChromeDriver，则优先使用，避免下载失败
            driver_path = CHROME_DRIVER if os.path.exists(CHROME_DRIVER) else None
            if driver_path:
                logging.info(f"使用指定的ChromeDriver路径: {driver_path}")
            
            # Windows 本地环境可能需要固定主版本；CI/Linux 不应硬编码版本
            if os.name == "nt":
                try:
                    self.driver = uc.Chrome(
                        options=options,
                        version_main=143,
                        driver_executable_path=driver_path,
                        suppress_welcome_screen=True,
                    )
                except Exception as e:
                    logging.warning(f"使用指定版本启动失败，尝试自动检测版本: {e}")
                    self.driver = uc.Chrome(
                        options=options,
                        driver_executable_path=driver_path,
                        suppress_welcome_screen=True,
                    )
            else:
                self.driver = uc.Chrome(
                    options=options,
                    driver_executable_path=driver_path,
                    suppress_welcome_screen=True,
                )
            
            # 设置页面加载超时
            self.driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
            self.wait = WebDriverWait(self.driver, ELEMENT_WAIT_TIMEOUT)
            
            # 设置窗口位置
            try:
                if os.name == "nt":
                    screen_width = ctypes.windll.user32.GetSystemMetrics(0)
                    x_position = int(screen_width * 0.3)
                    self.driver.set_window_size(WINDOW_WIDTH, WINDOW_HEIGHT)
                    self.driver.set_window_position(x_position, 50)
                else:
                    self.driver.set_window_size(WINDOW_WIDTH, WINDOW_HEIGHT)
            except Exception:
                try:
                    self.driver.set_window_size(WINDOW_WIDTH, WINDOW_HEIGHT)
                except Exception:
                    pass
            
            # 移除webdriver特征
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                    
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['zh-CN', 'zh', 'en-US', 'en']
                    });
                    
                    window.chrome = {
                        runtime: {},
                        loadTimes: () => {}
                    };
                    
                    Object.defineProperty(navigator, 'permissions', {
                        get: () => ({
                            query: () => Promise.resolve({state: 'granted'})
                        })
                    });
                '''
            })
            
            logging.info("undetected-chromedriver初始化成功")
            return True
            
        except Exception as e:
            logging.error(f"设置Chrome驱动时出错: {e}")
            if hasattr(self, 'driver') and self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
            return False
            
    def cleanup(self):
        """Clean up resources"""
        try:
            if self.driver:
                logging.info("正在清理Chrome进程...")
                try:
                    # 关闭所有标签页
                    self.driver.quit()
                except Exception as e:
                    logging.error(f"关闭Chrome失败: {e}")
                finally:
                    self.driver = None
                    self.wait = None
                
            # 清理Chrome数据
            clean_all_chrome_data()
            logging.info("Chrome数据清理完成")
            
        except Exception as e:
            logging.error(f"Cleanup error: {e}")
            
    def human_delay(self, min_seconds=0.5, max_seconds=2.0):
        """随机延迟，模拟人类操作间隔"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        
    def human_type(self, element, text, typing_speed='normal'):
        """模拟人类打字，带有随机延迟"""
        try:
            def _safe_get_attr(el, attr):
                try:
                    return (el.get_attribute(attr) or "").strip()
                except Exception:
                    return ""

            target = {
                "name": _safe_get_attr(element, "name"),
                "id": _safe_get_attr(element, "id"),
                "placeholder": _safe_get_attr(element, "placeholder"),
                "aria_label": _safe_get_attr(element, "aria-label"),
                "data_testid": _safe_get_attr(element, "data-testid"),
            }
            try:
                target["tag"] = (element.tag_name or "").lower()
            except Exception:
                target["tag"] = ""

            def _is_stale_exc(e):
                try:
                    if isinstance(e, StaleElementReferenceException):
                        return True
                except Exception:
                    pass
                return "stale" in str(e).lower()

            def _pick_displayed(candidates):
                for c in candidates or []:
                    try:
                        if c and c.is_displayed():
                            return c
                    except Exception:
                        continue
                return None

            def _matches(el):
                try:
                    if not el:
                        return False
                    try:
                        tag = (el.tag_name or "").lower()
                    except Exception:
                        tag = ""

                    if target.get("tag") and tag and target.get("tag") != tag:
                        return False

                    checks = [
                        ("id", "id"),
                        ("name", "name"),
                        ("data_testid", "data-testid"),
                        ("aria_label", "aria-label"),
                        ("placeholder", "placeholder"),
                    ]
                    for key, attr in checks:
                        v = (target.get(key) or "").strip()
                        if not v:
                            continue
                        try:
                            if (el.get_attribute(attr) or "").strip() == v:
                                return True
                        except Exception:
                            continue
                except Exception:
                    return False
                return False

            def _refind_input_like():
                try:
                    try:
                        ae = self.driver.switch_to.active_element
                        if _matches(ae):
                            return ae
                    except Exception:
                        pass

                    if target.get("id"):
                        try:
                            c = self.driver.find_element(By.ID, target["id"])
                            if c:
                                return c
                        except Exception:
                            pass

                    if target.get("name"):
                        try:
                            c = _pick_displayed(self.driver.find_elements(By.NAME, target["name"]))
                            if c:
                                return c
                        except Exception:
                            pass

                    if target.get("data_testid"):
                        try:
                            css = f"[data-testid=\"{target['data_testid']}\"]"
                            c = _pick_displayed(self.driver.find_elements(By.CSS_SELECTOR, css))
                            if c:
                                return c
                        except Exception:
                            pass

                    if target.get("aria_label"):
                        try:
                            v = target["aria_label"]
                            c = _pick_displayed(
                                self.driver.find_elements(
                                    By.XPATH,
                                    f"//input[@aria-label={repr(v)}] | //textarea[@aria-label={repr(v)}]",
                                )
                            )
                            if c:
                                return c
                        except Exception:
                            pass

                    if target.get("placeholder"):
                        try:
                            v = target["placeholder"]
                            c = _pick_displayed(
                                self.driver.find_elements(
                                    By.XPATH,
                                    f"//input[@placeholder={repr(v)}] | //textarea[@placeholder={repr(v)}]",
                                )
                            )
                            if c:
                                return c
                        except Exception:
                            pass

                    try:
                        ae = self.driver.switch_to.active_element
                        if ae:
                            try:
                                tag = (ae.tag_name or "").lower()
                            except Exception:
                                tag = ""
                            if tag in ["input", "textarea"] and ae.is_displayed():
                                return ae
                    except Exception:
                        pass
                except Exception:
                    pass
                return None

            def _scroll_and_focus(el):
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
                except Exception:
                    pass
                try:
                    self.driver.execute_script("arguments[0].focus();", el)
                except Exception:
                    pass

            try:
                _scroll_and_focus(element)
                time.sleep(0.2)
            except Exception:
                pass

            cleared = False
            for _ in range(3):
                try:
                    element.clear()
                    cleared = True
                    break
                except Exception as e:
                    if _is_stale_exc(e):
                        refreshed = _refind_input_like()
                        if refreshed is not None:
                            element = refreshed
                            _scroll_and_focus(element)
                            time.sleep(0.1)
                            continue
                    break

            if not cleared:
                try:
                    self.driver.execute_script(
                        "arguments[0].value=''; arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
                        element,
                    )
                except Exception as e:
                    if _is_stale_exc(e):
                        refreshed = _refind_input_like()
                        if refreshed is not None:
                            element = refreshed
                            _scroll_and_focus(element)
                            self.driver.execute_script(
                                "arguments[0].value=''; arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
                                element,
                            )
                    else:
                        raise

            # 根据打字速度设置不同的延迟范围
            if typing_speed == 'fast':
                min_delay, max_delay = 0.05, 0.15
            elif typing_speed == 'slow':
                min_delay, max_delay = 0.2, 0.4
            else:  # normal
                min_delay, max_delay = 0.1, 0.25

            # 逐个字符输入，模拟真实打字
            for char in text:
                sent = False
                for _ in range(3):
                    try:
                        element.send_keys(char)
                        sent = True
                        break
                    except Exception as e:
                        if _is_stale_exc(e):
                            refreshed = _refind_input_like()
                            if refreshed is not None:
                                element = refreshed
                                _scroll_and_focus(element)
                                time.sleep(0.05)
                                continue
                        try:
                            logging.info("send_keys失败，尝试通过JS设置单个字符")
                            self.driver.execute_script(
                                "arguments[0].value = (arguments[0].value || '') + arguments[1]; arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
                                element,
                                char,
                            )
                            sent = True
                            break
                        except Exception as e2:
                            if _is_stale_exc(e2):
                                refreshed = _refind_input_like()
                                if refreshed is not None:
                                    element = refreshed
                                    _scroll_and_focus(element)
                                    time.sleep(0.05)
                                    continue
                            raise
                if not sent:
                    raise Exception("输入失败")

                time.sleep(random.uniform(min_delay, max_delay))

            # 偶尔添加停顿，模拟思考
            if random.random() < 0.3:
                time.sleep(random.uniform(0.3, 0.8))

        except Exception as e:
            if "stale" in str(e).lower():
                logging.warning(f"模拟打字时检测到陈旧元素: {e}")
            else:
                logging.error(f"模拟打字失败: {e}")
            raise e
            
    def human_click(self, element, offset_x=0, offset_y=0):
        """模拟人类点击，带有随机偏移"""
        try:
            # 获取元素位置
            try:
                location = element.location
                size = element.size
                
                if location['x'] == 0 and location['y'] == 0:
                    raise Exception("Element location is zero")
                    
                # 计算点击位置（中心点 + 随机偏移）
                x = location['x'] + size['width'] / 2 + offset_x
                y = location['y'] + size['height'] / 2 + offset_y
                
                # 使用JavaScript执行模拟鼠标点击
                self.driver.execute_script(
                    "var evt = new MouseEvent('click', {"
                    "bubbles: true, "
                    "cancelable: true, "
                    "view: window, "
                    "clientX: arguments[0], "
                    "clientY: arguments[1]"
                    "});"
                    "arguments[2].dispatchEvent(evt);",
                    x, y, element
                )
            except:
                # 如果无法获取位置，直接使用简单JS点击
                logging.info("无法获取元素精确位置，使用直接JS点击")
                self.driver.execute_script("arguments[0].click();", element)
            
            # 点击后的随机延迟
            self.human_delay(0.3, 0.8)
            
        except Exception as e:
            logging.warning(f"模拟点击失败: {e}")
            try:
                self.driver.execute_script("arguments[0].click();", element)
                self.human_delay(0.3, 0.8)
            except:
                pass
                
    def human_scroll(self, scroll_direction='down', scroll_amount=None):
        """模拟人类滚动，带有随机速度"""
        try:
            if scroll_amount is None:
                # 随机滚动距离
                scroll_amount = random.randint(200, 600)
                
            if scroll_direction == 'up':
                scroll_amount = -scroll_amount
                
            # 分段滚动，模拟人类滚动行为
            steps = random.randint(3, 6)
            step_amount = scroll_amount // steps
            
            for _ in range(steps):
                self.driver.execute_script(f"window.scrollBy(0, {step_amount});")
                time.sleep(random.uniform(0.1, 0.3))
                
            # 滚动后的随机延迟
            self.human_delay(0.5, 1.0)
            
        except Exception as e:
            logging.error(f"模拟滚动失败: {e}")
            
    def human_mouse_move(self, target_element):
        """模拟鼠标移动到目标元素"""
        try:
            # 获取目标元素位置
            location = target_element.location
            size = target_element.size
            
            # 计算目标位置
            target_x = location['x'] + size['width'] / 2
            target_y = location['y'] + size['height'] / 2
            
            # 获取当前鼠标位置
            current_x = self.driver.execute_script("return window.mouseX || 0;")
            current_y = self.driver.execute_script("return window.mouseY || 0;")
            
            # 计算移动距离
            distance_x = target_x - current_x
            distance_y = target_y - current_y
            
            # 分段移动，模拟人类鼠标移动
            steps = random.randint(5, 10)
            for i in range(1, steps + 1):
                progress = i / steps
                # 添加随机抖动
                jitter_x = random.uniform(-2, 2)
                jitter_y = random.uniform(-2, 2)
                
                new_x = current_x + distance_x * progress + jitter_x
                new_y = current_y + distance_y * progress + jitter_y
                
                self.driver.execute_script(f"""
                    window.mouseX = {new_x};
                    window.mouseY = {new_y};
                    var evt = new MouseEvent('mousemove', {{
                        bubbles: true,
                        cancelable: true,
                        view: window,
                        clientX: {new_x},
                        clientY: {new_y}
                    }});
                    document.dispatchEvent(evt);
                """)
                
                time.sleep(random.uniform(0.01, 0.03))
                
        except Exception as e:
            logging.warning(f"模拟鼠标移动失败: {e}")
            
    def human_wait_for_element(self, locator, timeout=10, poll_frequency=0.5):
        """模拟人类等待元素出现，带有随机检查间隔"""
        try:
            end_time = time.time() + timeout
            while time.time() < end_time:
                try:
                    element = self.driver.find_element(*locator)
                    if element.is_displayed():
                        # 找到元素后，随机延迟再返回
                        self.human_delay(0.3, 0.7)
                        return element
                except:
                    pass
                
                # 随机检查间隔
                time.sleep(random.uniform(poll_frequency * 0.8, poll_frequency * 1.2))
                
            return None
            
        except Exception as e:
            logging.error(f"等待元素失败: {e}")
            return None
    
    def _check_shadow_dom(self):
        """检查页面中是否存在Shadow DOM元素"""
        try:
            logging.info("正在检查Shadow DOM元素...")
            
            # 获取页面上所有包含shadowRoot的元素
            shadow_hosts = self.driver.execute_script("""
                function findShadowHosts(root) {
                    var hosts = [];
                    var tree = document.createTreeWalker(
                        root || document.body,
                        NodeFilter.SHOW_ELEMENT,
                        null,
                        false
                    );
                    
                    var node;
                    while (node = tree.nextNode()) {
                        if (node.shadowRoot) {
                            hosts.push({
                                tag: node.tagName,
                                class: node.className,
                                id: node.id
                            });
                            // 递归检查shadow DOM内部
                            var shadowResults = findShadowHosts(node.shadowRoot);
                            for (var i = 0; i < shadowResults.length; i++) {
                                hosts.push(shadowResults[i]);
                            }
                        }
                    }
                    return hosts;
                }
                return findShadowHosts();
            """)
            
            if shadow_hosts:
                logging.info(f"找到 {len(shadow_hosts)} 个Shadow DOM主机元素:")
                for i, host in enumerate(shadow_hosts):
                    logging.info(f"  ShadowHost[{i}]: tag={host['tag']}, class={host['class']}, id={host['id']}")
                return shadow_hosts
            else:
                logging.info("未发现Shadow DOM元素")
                return None
                
        except Exception as e:
            logging.error(f"检查Shadow DOM失败: {e}")
            return None
    
    def _click_shadow_dom_element(self):
        """点击Shadow DOM中的元素"""
        try:
            logging.info("正在尝试点击Shadow DOM中的元素...")
            
            # 查找Cloudflare相关的shadow host
            result = self.driver.execute_script("""
                function findClickableInShadow(root, depth) {
                    if (depth > 3) return [];
                    
                    var results = [];
                    var tree = document.createTreeWalker(
                        root || document.body,
                        NodeFilter.SHOW_ELEMENT,
                        null,
                        false
                    );
                    
                    var node;
                    while (node = tree.nextNode()) {
                        // 查找可能的验证交互元素
                        var text = (node.innerText || '').toLowerCase();
                        var role = node.getAttribute('role') || '';
                        var type = node.getAttribute('type') || '';
                        
                        if (node.shadowRoot) {
                            // 递归检查shadow DOM
                            var shadowResults = findClickableInShadow(node.shadowRoot, depth + 1);
                            for (var i = 0; i < shadowResults.length; i++) {
                                results.push({
                                    host: { tag: node.tagName, class: node.className },
                                    elements: shadowResults[i]
                                });
                            }
                        }
                        
                        // 查找可点击元素
                        if (text.indexOf('verify') >= 0 || text.indexOf('challenge') >= 0 || 
                            text.indexOf('checkbox') >= 0 || text.indexOf('i\\'m human') >= 0 ||
                            role === 'checkbox' || type === 'checkbox') {
                            results.push({
                                tag: node.tagName,
                                class: node.className,
                                id: node.id,
                                text: text.substring(0, 50),
                                depth: depth
                            });
                        }
                    }
                    return results;
                }
                return findClickableInShadow();
            """)
            
            if result:
                logging.info(f"找到 {len(result)} 个可能可点击的Shadow DOM元素")
                for item in result[:5]:  # 只打印前5个
                    logging.info(f"  可点击元素: {item}")
                
                # 尝试点击找到的元素
                for item in result:
                    if isinstance(item, dict) and 'tag' in item:
                        try:
                            selectors = []
                            if item.get('id'):
                                selectors.append(f"#{item['id']}")
                            if item.get('class'):
                                selectors.append(f".{item['class'].split(' ')[0]}")
                            
                            for selector in selectors:
                                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                                for el in elements:
                                    if el.is_displayed():
                                        self.driver.execute_script("arguments[0].click();", el)
                                        logging.info(f"点击Shadow DOM元素成功: {selector}")
                                        return True
                        except Exception as e:
                            logging.warning(f"点击Shadow DOM元素失败: {e}")
            
            return False
            
        except Exception as e:
            logging.error(f"点击Shadow DOM元素失败: {e}")
            return False
    
    def _analyze_page_structure(self):
        """深度分析页面结构，识别Cloudflare验证元素"""
        try:
            logging.info("正在深度分析页面结构...")
            
            # 获取页面完整HTML结构
            page_info = self.driver.execute_script("""
                return {
                    title: document.title,
                    url: window.location.href,
                    readyState: document.readyState,
                    body: {
                        children: document.body.children.length,
                        innerHTML_length: document.body.innerHTML.length
                    },
                    forms: document.forms.length,
                    inputs: document.querySelectorAll('input').length,
                    buttons: document.querySelectorAll('button').length,
                    iframes: document.querySelectorAll('iframe').length,
                    scripts: document.querySelectorAll('script').length
                };
            """)
            logging.info(f"页面基本信息: {page_info}")
            
            # 检查是否存在Cloudflare特定的元素
            cf_elements = self.driver.execute_script("""
                var elements = [];
                
                // 检查所有包含特定类的元素
                var selectors = [
                    '.cf-turnstile', '[data-sitekey]', '.turnstile',
                    '.cf-browser-verification', '#cf-wrapper',
                    '.captcha', '.g-recaptcha', '#recaptcha',
                    '[class*="challenge"]', '[class*="verify"]',
                    '[id*="challenge"]', '[id*="verify"]'
                ];
                
                for (var s = 0; s < selectors.length; s++) {
                    var selector = selectors[s];
                    try {
                        var els = document.querySelectorAll(selector);
                        for (var i = 0; i < els.length; i++) {
                            var el = els[i];
                            if (el.offsetParent !== null) {  // 只检查可见元素
                                elements.push({
                                    selector: selector,
                                    tag: el.tagName,
                                    class: el.className,
                                    id: el.id,
                                    visible: el.offsetParent !== null,
                                    text: (el.innerText || '').substring(0, 100)
                                });
                            }
                        }
                    } catch(e) {}
                }
                
                return elements;
            """)
            
            if cf_elements:
                logging.info(f"找到 {len(cf_elements)} 个Cloudflare相关元素:")
                for i, el in enumerate(cf_elements[:10]):
                    logging.info(f"  Element[{i}]: {el}")
            
            # 检查页面是否有正在加载的动画
            loading_animations = self.driver.find_elements(By.CSS_SELECTOR, 
                "[class*='loading'], [class*='spinner'], [class*='loader'], [class*='skeleton']")
            logging.info(f"找到 {len(loading_animations)} 个加载动画元素")
            
            # 检查是否存在JavaScript注入的验证逻辑
            js_check = self.driver.execute_script("""
                var checks = [];
                
                // 检查Turnstile是否已加载
                if (window.turnstile) {
                    checks.push('Turnstile JS API loaded');
                }
                
                // 检查reCAPTCHA
                if (window.grecaptcha) {
                    checks.push('reCAPTCHA JS API loaded');
                }
                
                // 检查Cloudflare
                if (window.cf) {
                    checks.push('Cloudflare JS API loaded');
                }
                
                // 检查是否有特定的cookie
                var cookies = document.cookie;
                checks.push('Cookies: ' + cookies.substring(0, 200));
                
                return checks;
            """)
            
            if js_check:
                logging.info(f"JavaScript检查结果: {js_check}")
            
            return cf_elements
            
        except Exception as e:
            logging.error(f"深度分析页面结构失败: {e}")
            return None
    
    def human_click_element(self, element):
        """拟人化点击任意元素"""
        try:
            # 确保元素在视口中
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center', inline: 'center'});", 
                element
            )
            time.sleep(random.uniform(0.3, 0.8))
            
            # 获取元素位置和大小
            location = element.location
            size = element.size
            
            # 计算点击位置（添加随机偏移）
            offset_x = random.uniform(-5, 5)
            offset_y = random.uniform(-5, 5)
            x = location['x'] + size['width'] / 2 + offset_x
            y = location['y'] + size['height'] / 2 + offset_y
            
            # 先移动鼠标到附近
            jitter_x = random.uniform(-20, 20)
            jitter_y = random.uniform(-20, 20)
            self.driver.execute_script(f"""
                var evt = new MouseEvent('mousemove', {{
                    bubbles: true,
                    cancelable: true,
                    view: window,
                    clientX: {x + jitter_x},
                    clientY: {y + jitter_y}
                }});
                document.dispatchEvent(evt);
            """)
            
            time.sleep(random.uniform(0.1, 0.3))
            
            # 执行点击
            self.driver.execute_script(f"""
                var evt = new MouseEvent('click', {{
                    bubbles: true,
                    cancelable: true,
                    view: window,
                    clientX: {x},
                    clientY: {y}
                }});
                arguments[0].dispatchEvent(evt);
            """, element)
            
            # 随机延迟
            self.human_delay(0.3, 0.8)
            
        except Exception as e:
            logging.error(f"拟人化点击失败: {e}")
            raise
            
    def __del__(self):
        """Destructor to ensure cleanup"""
        self.cleanup()
        
    def check_url_status(self):
        """Check current page status"""
        try:
            current_url = self.driver.current_url
            
            # 检查是否在个人资料页面
            if PROFILE_URL in current_url:
                logging.info("检测到已登录账号")
                # 找到并点击退出按钮
                try:
                    logout_button = self.wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "button.border-gray-800.text-gray-300"))
                    )
                    self.driver.execute_script("arguments[0].click();", logout_button)
                    logging.info("已点击退出按钮")
                    time.sleep(5)  # 等待5秒
                    return "EMAIL_EXISTS"  # 返回邮箱已存在状态，主程序会自动增加序号
                except Exception as e:
                    logging.error(f"点击退出按钮失败: {e}")
                    return False
            
            # 检查注册页面是否正常显示
            try:
                # 等待页面加载完成
                self.wait.until(
                    EC.presence_of_element_located((By.NAME, "email"))
                )
                logging.info("注册页面加载成功")
                return True
            except TimeoutException:
                # 页面加载出错
                if show_message(
                    "网络错误",
                    "网址无法打开，是否重试？",
                    type_="yesno"
                ):
                    logging.info("用户选择重试")
                    self.driver.refresh()
                    return self.check_url_status()
                logging.info("用户选择不重试，返回主界面")
                return False
            
        except Exception as e:
            logging.error(f"检查页面状态时出错: {e}")
            return False
            
    def handle_onboarding(self):
        """Handle onboarding pages after registration"""
        try:
            # 等待页面跳转到onboarding name页面
            logging.info("等待跳转到onboarding name页面...")
            self.wait.until(lambda driver: ONBOARDING_NAME_URL in driver.current_url)
            logging.info(f"已跳转到onboarding name页面: {self.driver.current_url}")
            
            logging.info("正在填写用户名信息...")
            
            # 生成随机姓名
            import random
            first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma"]
            last_names = ["Smith", "Johnson", "Brown", "Davis", "Wilson"]
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            
            # 填写姓名
            try:
                logging.info("正在填写First name...")
                first_name_input = self.wait.until(
                    EC.presence_of_element_located((By.NAME, "firstName"))
                )
                self.human_type(first_name_input, first_name)
                logging.info(f"First name填写完成: {first_name}")
            except Exception as e:
                logging.error(f"填写First name失败: {e}")
                raise
            
            try:
                logging.info("正在填写Last name...")
                last_name_input = self.wait.until(
                    EC.presence_of_element_located((By.NAME, "lastName"))
                )
                self.human_type(last_name_input, last_name)
                logging.info(f"Last name填写完成: {last_name}")
            except Exception as e:
                logging.error(f"填写Last name失败: {e}")
                raise
            
            # 点击Continue按钮
            try:
                logging.info("正在查找Continue按钮...")
                self.human_delay(0.5, 1.0)
                continue_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
                )
                self.human_click(continue_button, offset_x=random.uniform(-5, 5), offset_y=random.uniform(-5, 5))
                logging.info("已点击Continue按钮")
            except Exception as e:
                logging.error(f"点击Continue按钮失败: {e}")
                raise
            
            # 等待页面跳转到about页面
            logging.info("等待跳转到about页面...")
            self.wait.until(lambda driver: ONBOARDING_ABOUT_URL in driver.current_url)
            logging.info(f"已跳转到about页面: {self.driver.current_url}")
            
            # 点击Skip按钮 - 使用更精确的CSS选择器
            try:
                logging.info("正在查找Skip按钮...")
                time.sleep(1)  # 等待页面加载
                skip_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'].border-brand-light"))
                )
                logging.info("找到Skip按钮，尝试点击")
                self.driver.execute_script("arguments[0].click();", skip_button)
                logging.info("已点击Skip按钮")
            except Exception as e:
                logging.error(f"点击Skip按钮失败: {e}")
                raise
            
            # 等待页面跳转到source页面
            logging.info("等待跳转到source页面...")
            self.wait.until(lambda driver: ONBOARDING_SOURCE_URL in driver.current_url)
            logging.info(f"已跳转到source页面: {self.driver.current_url}")
            
            # 点击最后的Skip按钮
            try:
                logging.info("正在查找最后的Skip按钮...")
                time.sleep(1)
                final_skip_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'].border-brand-light"))
                )
                self.driver.execute_script("arguments[0].click();", final_skip_button)
                logging.info("已点击最后的Skip按钮")
            except Exception as e:
                logging.error(f"点击最后的Skip按钮失败: {e}")
                # 不抛出异常，继续尝试跳转到 profile
            
            # 跳转到 profile 页面
            try:
                logging.info("正在跳转到 profile 页面...")
                self.driver.get(PROFILE_URL)
                time.sleep(5)
                logging.info(f"当前页面: {self.driver.current_url}")
            except Exception as e:
                logging.error(f"跳转到 profile 页面失败: {e}")

            logging.info("已完成注册流程")
            return True
            
        except Exception as e:
            logging.error(f"Onboarding process error: {e}")
            self.cleanup()  # 出错时也进行清理
            return False
            
    def _find_element_in_shadow_dom(self, selector, attribute="name"):
        """在 Shadow DOM 中查找元素"""
        try:
            element = self.driver.execute_script(f"""
                function findElement(root) {{
                    const allElements = root.querySelectorAll('*');
                    for (const el of allElements) {{
                        if (el.getAttribute('{attribute}') === '{selector}') return el;
                        if (el.shadowRoot) {{
                            const found = findElement(el.shadowRoot);
                            if (found) return found;
                        }}
                    }}
                    return null;
                }}
                return findElement(document);
            """)
            return element
        except Exception as e:
            logging.error(f"在Shadow DOM中查找元素 {selector} 失败: {e}")
            return None

    def handle_password_page(self, password):
        """Handle password page"""
        try:
            logging.info("正在填写密码...")
            
            # 增加一点等待时间，确保页面加载
            time.sleep(2)
            
            # Password
            try:
                # 首先尝试常规查找
                password_input = None
                try:
                    password_input = self.wait.until(
                        EC.presence_of_element_located((By.NAME, "password"))
                    )
                except:
                    # 尝试 Shadow DOM 查找
                    logging.info("常规查找密码框失败，尝试 Shadow DOM 查找...")
                    password_input = self._find_element_in_shadow_dom("password")
                
                if password_input:
                    self.human_type(password_input, password)
                    logging.info("密码填写完成")
                else:
                    raise Exception("未找到密码输入框")
            except Exception as e:
                logging.error(f"填写密码失败: {e}")
                raise
            
            # Confirm password
            try:
                # 首先尝试常规查找
                confirm_input = None
                try:
                    confirm_input = self.wait.until(
                        EC.presence_of_element_located((By.NAME, "confirmPassword"))
                    )
                except:
                    # 尝试 Shadow DOM 查找
                    logging.info("常规查找确认密码框失败，尝试 Shadow DOM 查找...")
                    confirm_input = self._find_element_in_shadow_dom("confirmPassword")
                
                if confirm_input:
                    self.human_type(confirm_input, password)
                    logging.info("密码确认完成")
                else:
                    raise Exception("未找到确认密码输入框")
            except Exception as e:
                logging.error(f"确认密码失败: {e}")
                raise
            
            # Click Continue button
            try:
                logging.info("正在点击Continue按钮...")
                
                # 使用之前定义的增强版 Continue 查找逻辑
                continue_button = self._find_continue_button()
                
                if continue_button:
                    # 对于 Shadow DOM 中的按钮，直接尝试点击
                    try:
                        self.human_click(continue_button, offset_x=random.uniform(-5, 5), offset_y=random.uniform(-5, 5))
                    except:
                        logging.warning("human_click 失败，尝试 JS 点击")
                        self.driver.execute_script("arguments[0].click();", continue_button)
                    logging.info("Continue按钮点击完成")
                else:
                    logging.error("未找到Continue按钮")
                    raise Exception("未找到Continue按钮")
            except Exception as e:
                logging.error(f"点击Continue按钮失败: {e}")
                raise
            
            # 等待页面跳转或验证页面出现
            logging.info("等待页面跳转到验证页面...")
            time.sleep(3)
            
            # 检查页面状态
            max_wait = 15
            waited = 0
            while waited < max_wait:
                page_source = self.driver.page_source.lower()
                
                # 检查是否出现验证相关元素
                if "verify" in page_source or "challenge" in page_source or "turnstile" in page_source:
                    logging.info("检测到Cloudflare验证页面")
                    break
                
                # 检查密码字段是否消失（表示提交成功）
                try:
                    # 再次尝试在 Shadow DOM 中查找，确认是否还在
                    pwd_el = self._find_element_in_shadow_dom("password")
                    if not pwd_el:
                        logging.info("密码字段已消失，表单提交成功")
                        break
                except:
                    logging.info("密码字段检查异常，可能已成功提交")
                    break
                
                # 检查是否跳转到其他页面
                current_url = self.driver.current_url.lower()
                if "onboarding" in current_url or "email" in current_url:
                    logging.info(f"页面已跳转: {current_url}")
                    break
                
                time.sleep(1)
                waited += 1
            
            if waited >= max_wait:
                logging.warning("等待验证页面超时，但可能已成功提交")
            
            return True
            
        except Exception as e:
            logging.error(f"密码页面处理失败: {e}")
            return False
    
    def _find_continue_button(self):
        """查找Continue按钮，支持多种选择器和Shadow DOM"""
        try:
            logging.info("正在查找Continue按钮...")
            
            selectors = [
                "button[type='submit']",
                "button.bg-brand-dark",
                "button.bg-brand-light",
                "button.border-brand-dark",
                "button[data-testid='submit-button']",
                "button[data-testid='continue-button']",
                ".scaffold-form__submit-button",
                "button.amplify-button--primary",
                "button.amplify-button",
                "[type='submit']",
                "button",
                "a[role='button']",
                "input[type='submit']",
                "input[type='button']"
            ]
            
            # 1. 尝试常规选择器
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for el in elements:
                        try:
                            # 即使不可见也尝试获取文本，有些按钮在 Shadow DOM 中
                            text = (el.text or el.get_attribute("value") or "").strip().lower()
                            if any(word in text for word in ['continue', 'next', 'submit', 'verify', 'confirm', 'create account', '创建账号', '确认', '继续', '下一步', '提交']):
                                if el.is_displayed() and el.is_enabled():
                                    logging.info(f"通过选择器 '{selector}' 找到Continue按钮: {text}")
                                    return el
                        except:
                            continue
                except:
                    continue
            
            # 2. 尝试通过文本直接查找 (XPath)
            try:
                xpath_selectors = [
                    "//button[contains(translate(text(), 'CONTINUE', 'continue'), 'continue')]",
                    "//button[contains(translate(text(), 'NEXT', 'next'), 'next')]",
                    "//button[contains(translate(text(), 'SUBMIT', 'submit'), 'submit')]",
                    "//button[contains(translate(text(), 'CREATE ACCOUNT', 'create account'), 'create account')]",
                    "//*[contains(text(), 'Continue') or contains(text(), 'Next') or contains(text(), 'Submit') or contains(text(), '继续') or contains(text(), '下一步')]"
                ]
                for xpath in xpath_selectors:
                    elements = self.driver.find_elements(By.XPATH, xpath)
                    for el in elements:
                        if el.is_displayed() and el.is_enabled():
                            logging.info(f"通过XPath '{xpath}' 找到按钮")
                            return el
            except:
                pass

            # 3. 尝试 JavaScript 递归查找（包括 Shadow DOM）
            logging.warning("通过常规选择器未找到Continue按钮，尝试JavaScript递归查找（包括Shadow DOM）...")
            
            continue_button = self.driver.execute_script("""
                function findButton(root) {
                    // 1. 在当前层级查找所有可能的交互元素
                    const elements = root.querySelectorAll('button, [type="submit"], [type="button"], [role="button"], a.button, .btn');
                    for (const el of elements) {
                        const text = (el.innerText || el.value || el.textContent || "").toLowerCase().trim();
                        const id = (el.id || "").toLowerCase();
                        const className = (el.className || "").toLowerCase();
                        
                        // 匹配关键词
                        const keywords = ['continue', 'next', 'submit', 'verify', 'confirm', 'create account', 'create', 'sign up', '继续', '下一步', '提交', '确认', '创建'];
                        const isMatch = keywords.some(k => text.includes(k) || id.includes(k) || className.includes(k));
                        
                        if (isMatch) {
                            // 检查可见性，但放宽限制
                            const style = window.getComputedStyle(el);
                            if (style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0') {
                                // 如果是 "Create account" 按钮，即使暂时 disabled 也返回它，由外部逻辑处理等待
                                return el;
                            }
                        }
                    }
                    
                    // 2. 递归查找 Shadow DOM
                    const allElements = root.querySelectorAll('*');
                    for (const el of allElements) {
                        if (el.shadowRoot) {
                            const found = findButton(el.shadowRoot);
                            if (found) return found;
                        }
                    }
                    
                    // 3. 递归查找 iframe
                    const iframes = root.querySelectorAll('iframe');
                    for (const iframe of iframes) {
                        try {
                            const found = findButton(iframe.contentDocument);
                            if (found) return found;
                        } catch (e) {}
                    }
                    
                    return null;
                }
                return findButton(document);
            """)
            
            if continue_button:
                logging.info("通过JavaScript(Shadow DOM/Iframe)找到Continue按钮")
                return continue_button
            
            logging.error("未找到Continue按钮")
            return None

        except Exception as e:
            logging.error(f"查找Continue按钮失败: {e}")
            return None

    def _click_continue_after_verification(self, max_retries=3):
        """验证成功后点击Continue按钮 - 增强版"""
        try:
            for retry in range(max_retries):
                logging.info(f"第{retry + 1}次尝试点击Continue按钮...")
                
                # 等待页面稳定
                time.sleep(2)
                
                # 方法1：使用_find_continue_button
                continue_btn = self._find_continue_button()
                if continue_btn:
                    # 增加等待按钮变为 Enabled 的逻辑
                    is_enabled = False
                    for _ in range(5):
                        try:
                            if continue_btn.is_enabled():
                                is_enabled = True
                                break
                        except: pass
                        time.sleep(1)
                    
                    if is_enabled:
                        logging.info("通过_find_continue_button找到按钮并已可用，尝试点击...")
                        try:
                            self.human_click(continue_btn, offset_x=random.uniform(-5, 5), offset_y=random.uniform(-3, 3))
                            time.sleep(2)
                            
                            # 检查是否跳转
                            current_url = self.driver.current_url.lower()
                            if "password" in current_url or "onboarding" in current_url or "email" in current_url:
                                logging.info("✅ Continue按钮点击成功，页面已跳转")
                                return True
                        except Exception as click_err:
                            logging.warning(f"human_click失败: {click_err}")
                            try:
                                self.driver.execute_script("arguments[0].click();", continue_btn)
                                time.sleep(2)
                                return True
                            except:
                                pass
                    else:
                        logging.warning("找到按钮但持续处于不可用状态 (Disabled)")
                
                # 方法2：查找所有可见按钮
                all_buttons = self.driver.find_elements(By.TAG_NAME, "button")
                for btn in all_buttons:
                    try:
                        if btn.is_displayed() and btn.is_enabled():
                            text = btn.text.strip().lower()
                            if 'continue' in text:
                                logging.info(f"找到可见Continue按钮: {text[:30]}")
                                try:
                                    self.driver.execute_script("arguments[0].click();", btn)
                                    time.sleep(2)
                                    logging.info("JS点击Continue按钮成功")
                                    return True
                                except:
                                    pass
                    except:
                        continue
                
                # 方法3：查找form中的submit元素
                forms = self.driver.find_elements(By.TAG_NAME, "form")
                for form in forms:
                    try:
                        submit_btn = form.find_element(By.CSS_SELECTOR, "button[type='submit']")
                        if submit_btn and submit_btn.is_displayed() and submit_btn.is_enabled():
                            logging.info("找到form中的submit按钮，尝试点击...")
                            self.driver.execute_script("arguments[0].click();", submit_btn)
                            time.sleep(2)
                            return True
                    except:
                        continue
                
                # 方法4：查找任何可见的submit按钮
                submit_elements = self.driver.find_elements(By.CSS_SELECTOR, "[type='submit']")
                for elem in submit_elements:
                    try:
                        if elem.is_displayed() and elem.is_enabled():
                            tag = elem.tag_name.lower()
                            if tag == 'button' or tag == 'input':
                                text = elem.text or ""
                                if 'continue' in text.lower() or not text:
                                    logging.info(f"找到submit元素，尝试点击...")
                                    self.driver.execute_script("arguments[0].click();", elem)
                                    time.sleep(2)
                                    return True
                    except:
                        continue
                
                # 方法5：提交表单
                forms = self.driver.find_elements(By.TAG_NAME, "form")
                if forms:
                    logging.info("尝试直接提交表单...")
                    try:
                        self.driver.execute_script("arguments[0].submit();", forms[0])
                        time.sleep(3)
                        return True
                    except:
                        pass
                
                if retry < max_retries - 1:
                    logging.info("本次点击失败，等待2秒后重试...")
                    time.sleep(2)
            
            logging.warning("所有点击方法都失败了，但验证可能已通过")
            return False
            
        except Exception as e:
            logging.error(f"点击Continue按钮失败: {e}")
            return False

    def _check_form_validation_errors(self):
        """检查页面验证错误"""
        try:
            error_selectors = [
                "[data-error]",
                ".error",
                "[class*='error']",
                "[class*='invalid']",
                "[role='alert']"
            ]
            
            for selector in error_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for el in elements:
                        if el.is_displayed() and el.text.strip():
                            logging.warning(f"发现验证错误: {el.text.strip()[:100]}")
                            return True
                except:
                    pass
            
            return False
            
        except Exception as e:
            logging.error(f"检查验证错误失败: {e}")
            return False
    
    def _analyze_form_structure(self):
        """分析表单结构，返回表单和关键元素信息"""
        try:
            logging.info("正在分析表单结构...")
            
            form_info = self.driver.execute_script("""
                const forms = document.querySelectorAll('form');
                const results = [];
                
                for (const form of forms) {
                    const formData = {
                        id: form.id || form.name || 'unknown',
                        action: form.action || '',
                        method: form.method || '',
                        className: form.className || '',
                        inputCount: form.querySelectorAll('input').length,
                        buttonCount: form.querySelectorAll('button').length,
                        submitElements: [],
                        inputs: []
                    };
                    
                    const submitEls = form.querySelectorAll('[type="submit"], button[type="submit"]');
                    for (const el of submitEls) {
                        formData.submitElements.push({
                            tag: el.tagName,
                            type: el.type || '',
                            text: (el.textContent || '').trim().substring(0, 50),
                            disabled: el.disabled,
                            visible: el.offsetParent !== null
                        });
                    }
                    
                    const inputs = form.querySelectorAll('input');
                    for (const inp of inputs) {
                        formData.inputs.push({
                            name: inp.name || '',
                            type: inp.type || 'text',
                            id: inp.id || '',
                            required: !!inp.required,
                            value: (inp.value || '').substring(0, 50)
                        });
                    }
                    
                    results.push(formData);
                }
                
                return results;
            """)
            
            if form_info:
                logging.info(f"找到 {len(form_info)} 个表单:")
                for i, form in enumerate(form_info):
                    logging.info(f"  表单[{i}]: id={form['id']}, inputs={form['inputCount']}, buttons={form['buttonCount']}")
            
            return form_info
            
        except Exception as e:
            logging.error(f"分析表单结构失败: {e}")
            return None
    
    def _get_all_page_inputs(self):
        """获取页面上所有输入框"""
        try:
            all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
            
            input_info = []
            for inp in all_inputs:
                try:
                    parent_form = inp.find_element(By.XPATH, "./ancestor::form[1]")
                    in_form = True
                except:
                    in_form = False
                
                input_info.append({
                    'name': inp.get_attribute('name') or '',
                    'type': inp.get_attribute('type') or 'text',
                    'id': inp.get_attribute('id') or '',
                    'required': inp.get_attribute('required'),
                    'displayed': inp.is_displayed(),
                    'enabled': inp.is_enabled(),
                    'in_form': in_form
                })
            
            outside_form = [inp for inp in input_info if not inp['in_form'] and inp['name']]
            if outside_form:
                logging.info(f"发现 {len(outside_form)} 个表单外输入框:")
                for inp in outside_form:
                    logging.info(f"  - {inp['name']} ({inp['type']})")
            
            return input_info
            
        except Exception as e:
            logging.error(f"获取输入框信息失败: {e}")
            return []
    
    def _check_email_verification_required(self):
        """检查是否需要邮箱验证"""
        try:
            # 增加 Session 活性检查
            try:
                _ = self.driver.current_url
            except Exception:
                logging.error("检测到浏览器 Session 已失效，停止检查邮箱验证")
                return False

            logging.info("检查是否需要邮箱验证...")
            
            page_source = self.driver.page_source.lower()
            
            verification_keywords = [
                "verify your email",
                "email verification",
                "check your email",
                "verification code",
                "验证邮箱",
                "邮箱验证",
                "验证码"
            ]
            
            for keyword in verification_keywords:
                if keyword in page_source:
                    logging.info(f"发现验证关键词: {keyword}")
                    return True
            
            verification_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text'][placeholder*='code'], input[type='text'][placeholder*='Code'], input[name*='code'], input[name*='verify']")
            if len(verification_inputs) > 0:
                logging.info(f"发现验证码输入框: {len(verification_inputs)}个")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"检查邮箱验证需求失败: {e}")
            return False
    
    def _get_email_verification_code(self, email, password):
        """获取邮箱验证码"""
        try:
            logging.info(f"开始获取邮箱验证码: {email}")
            
            # 检查是否为 mail.tm 域名
            is_mailtm = False
            try:
                # 优先检查当前 account 状态
                if self.mail_client.account and self.mail_client.account.address == email:
                    is_mailtm = True
                else:
                    # 通过域名检查
                    mailtm_domains = self.mail_client.get_domains()
                    is_mailtm = any(email.endswith(f"@{domain}") for domain in mailtm_domains)
            except Exception as e:
                logging.warning(f"检查 mail.tm 域名失败: {e}")
                # 如果失败，根据常见的 mail.tm 模式兜底检查
                if any(x in email for x in ["mail.tm", "mail.be", "mail.org"]):
                    is_mailtm = True
            
            if is_mailtm:
                logging.info("检测到 mail.tm 邮箱，使用 MailTmClient 获取验证码")
                # 确保已登录
                if not self.mail_client.account or self.mail_client.account.address != email:
                    logging.info(f"正在登录 mail.tm 账号: {email}")
                    if not self.mail_client.login(email, password):
                        logging.error("mail.tm 登录失败")
                        return None
                
                # 增加重试逻辑
                max_retries = 3
                for attempt in range(max_retries):
                    logging.info(f"正在等待验证码 (尝试 {attempt + 1}/{max_retries})...")
                    sender_filter = OTP_SENDER_CONTAINS or None
                    subject_filter = OTP_SUBJECT_CONTAINS or None
                    code = self.mail_client.wait_for_6digit_code(
                        timeout_seconds=60,
                        sender_contains=sender_filter,
                        subject_contains=subject_filter,
                    )
                    if code:
                        logging.info(f"成功提取验证码: {code}")
                        return {'code': code}
                    logging.warning(f"未能在本次尝试中获取验证码")
                
                logging.error("在所有尝试中均未获取到验证码")
                return None
            else:
                logging.info("使用默认 EmailVerifier 获取验证码")
                verifier = EmailVerifier(email, password)
                
                if not verifier.setup_driver():
                    logging.error("邮箱验证器初始化失败")
                    return None
                
                if not verifier.login_2925_email():
                    logging.error("登录2925邮箱失败")
                    verifier.close()
                    return None
                
                verification_info = verifier.get_verification_code(timeout=120, sender_filter="windsurf")
                
                verifier.close()
                return verification_info
            
        except Exception as e:
            logging.error(f"获取邮箱验证码失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _handle_email_verification(self, verification_info):
        """处理邮箱验证"""
        try:
            logging.info("开始处理邮箱验证...")
            
            code_str = verification_info.get('code')
            verification_link = verification_info.get('link')
            
            if verification_link:
                logging.info(f"使用验证链接: {verification_link}")
                self.driver.get(verification_link)
                time.sleep(5)
                return True
            
            if code_str:
                logging.info(f"使用验证码: {code_str}")
                
                # 1. 尝试查找 6 个独立的输入框 (Windsurf 站点的典型结构)
                inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[maxlength='1']")
                
                if len(inputs) >= 6:
                    logging.info(f"检测到 {len(inputs)} 个独立输入框，开始按顺序填写验证码...")
                    for i in range(min(len(inputs), len(code_str))):
                        try:
                            # 确保元素可见并可交互
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", inputs[i])
                            self.human_type(inputs[i], code_str[i])
                            time.sleep(random.uniform(0.1, 0.3)) # 模拟人类打字间隔
                        except Exception as e:
                            logging.warning(f"填写第 {i+1} 个验证码框失败: {e}")
                            # 尝试使用 JS 强制填写
                            self.driver.execute_script(f"arguments[0].value = '{code_str[i]}';", inputs[i])
                            # 触发 input 事件以通知前端框架
                            self.driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", inputs[i])
                
                    logging.info("验证码(多框)输入完成")
                else:
                    # 2. 尝试常规方式定位单个验证码输入框
                    logging.info("未检测到 6 个独立输入框，尝试查找单个验证码输入框...")
                    code_input = None
                    try:
                        code_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='text'][placeholder*='code'], input[type='text'][placeholder*='Code'], input[name*='code'], input[name*='verify']")
                        if code_inputs:
                            code_input = code_inputs[0]
                    except:
                        pass
                    
                    if not code_input:
                        # 尝试在 Shadow DOM 中查找
                        logging.info("常规查找验证码框失败，尝试 Shadow DOM 查找...")
                        code_input = self._find_element_in_shadow_dom("code") or \
                                     self._find_element_in_shadow_dom("verificationCode") or \
                                     self._find_element_in_shadow_dom("otp")
                    
                    if code_input:
                        self.human_type(code_input, code_str)
                        logging.info("验证码(单框)输入完成")
                    else:
                        logging.error("无法定位验证码输入框")
                        return False

                # 3. 查找并点击验证按钮
                # 在某些情况下，输入完 6 位码后会自动提交，但保险起见还是尝试点击按钮
                self.human_delay(1.5, 2.5)

                # 3.1 优先等待自动提交/跳转（避免额外点击触发前端重渲染回到基本信息步骤）
                pre_submit_url = self.driver.current_url
                auto_wait_deadline = time.time() + 8
                while time.time() < auto_wait_deadline:
                    cur = (self.driver.current_url or "").lower().rstrip("/")
                    if cur and cur != (pre_submit_url or "").lower().rstrip("/"):
                        logging.info(f"检测到验证码输入后自动跳转: {cur}")
                        return True
                    if "/account/download" in cur or cur.endswith("/download") or "/profile" in cur or "onboarding" in cur:
                        logging.info(f"检测到验证码输入后已到达目标页面: {cur}")
                        return True
                    time.sleep(0.5)

                # 等待提交按钮变为可点击
                verify_button = None
                wait_deadline = time.time() + 20
                while time.time() < wait_deadline:
                    try:
                        verify_button = self.driver.execute_script("""
                            function isVisible(el) {
                                if (!el) return false;
                                const style = window.getComputedStyle(el);
                                if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
                                if (el.offsetParent === null) return false;
                                const r = el.getBoundingClientRect();
                                return r.width > 2 && r.height > 2;
                            }

                            function textOf(el) {
                                return ((el && (el.innerText || el.value || el.textContent)) || '').toLowerCase().trim();
                            }

                            function findOtpAnchor(root) {
                                try {
                                    const inputs = root.querySelectorAll('input[maxlength="1"], input[name*="code"], input[name*="otp"], input[placeholder*="code"], input[placeholder*="Code"]');
                                    for (const i of inputs) {
                                        if (isVisible(i)) return i;
                                    }
                                } catch (e) {}

                                const all = root.querySelectorAll('*');
                                for (const el of all) {
                                    if (el.shadowRoot) {
                                        const found = findOtpAnchor(el.shadowRoot);
                                        if (found) return found;
                                    }
                                }

                                return null;
                            }

                            function findBestActionButton(root, anchorCenter) {
                                let best = null;
                                let bestScore = 1e18;

                                const candidates = root.querySelectorAll('button, input[type="submit"], [role="button"], a[role="button"]');
                                for (const el of candidates) {
                                    if (!isVisible(el)) continue;
                                    const t = textOf(el);
                                    if (!t) continue;

                                    if (t.includes('create account') || t.includes('sign up') || t.includes('register')) continue;
                                    const ok = (t.includes('continue') || t.includes('verify') || t.includes('submit') || t.includes('confirm'));
                                    if (!ok) continue;

                                    const r = el.getBoundingClientRect();
                                    const cx = r.left + r.width / 2;
                                    const cy = r.top + r.height / 2;
                                    const dx = cx - anchorCenter.x;
                                    const dy = cy - anchorCenter.y;
                                    const dist2 = dx * dx + dy * dy;

                                    if (dist2 < bestScore) {
                                        bestScore = dist2;
                                        best = el;
                                    }
                                }

                                const all = root.querySelectorAll('*');
                                for (const el of all) {
                                    if (el.shadowRoot) {
                                        const candidate = findBestActionButton(el.shadowRoot, anchorCenter);
                                        if (candidate) {
                                            const t = textOf(candidate);
                                            const r = candidate.getBoundingClientRect();
                                            const cx = r.left + r.width / 2;
                                            const cy = r.top + r.height / 2;
                                            const dx = cx - anchorCenter.x;
                                            const dy = cy - anchorCenter.y;
                                            const dist2 = dx * dx + dy * dy;
                                            if (t && dist2 < bestScore) {
                                                bestScore = dist2;
                                                best = candidate;
                                            }
                                        }
                                    }
                                }

                                return best;
                            }

                            const anchor = findOtpAnchor(document);
                            if (!anchor) return null;
                            const ar = anchor.getBoundingClientRect();
                            const center = { x: ar.left + ar.width / 2, y: ar.top + ar.height / 2 };
                            return findBestActionButton(document, center);
                        """)

                        if verify_button:
                            try:
                                btn_text = (verify_button.text or verify_button.get_attribute("innerText") or "").strip().lower()
                            except Exception:
                                btn_text = ""

                            if btn_text and ("create account" in btn_text or "sign up" in btn_text or "register" in btn_text):
                                verify_button = None
                            else:
                                try:
                                    if verify_button.is_enabled():
                                        break
                                except Exception:
                                    break
                    except Exception:
                        verify_button = None
                    time.sleep(0.5)

                # 记录点击前的 URL，用于后续判断跳转
                pre_click_url = self.driver.current_url
                
                if verify_button and verify_button.is_enabled():
                    logging.info("找到验证按钮，准备点击...")
                    if self.export_session_before_submit:
                        self._skip_cleanup = True
                        self.export_browser_session(self.session_file)
                        raise _SessionExportedBeforeSubmit(self.session_file)
                    
                    self._last_final_submit_ts = time.time()
                    
                    try:
                        self.human_click(verify_button)
                    except Exception:
                        try:
                            self.driver.execute_script("arguments[0].click();", verify_button)
                        except Exception:
                            return False
                    logging.info("已点击验证按钮")
                    
                    # 增加：等待 URL 变化或页面更新，防止立即返回状态机导致误判
                    logging.info("等待验证请求处理及页面跳转...")
                    jump_deadline = time.time() + 10
                    while time.time() < jump_deadline:
                        current_url = self.driver.current_url
                        if current_url != pre_click_url:
                            logging.info(f"检测到 URL 变化: {current_url}")
                            break
                        try:
                            fn_inputs = [e for e in self.driver.find_elements(By.NAME, "firstName") if e.is_displayed()]
                            ln_inputs = [e for e in self.driver.find_elements(By.NAME, "lastName") if e.is_displayed()]
                            email_inputs = [e for e in self.driver.find_elements(By.NAME, "email") if e.is_displayed()]
                            if fn_inputs and ln_inputs and email_inputs:
                                logging.info("等待中：页面显示为基本信息步骤（URL 未变），可能是前端中间态/重渲染，继续等待...")
                        except Exception:
                            pass
                        time.sleep(1)
                else:
                    logging.warning("未找到可点击的验证按钮，可能验证码输入后未触发按钮启用")
                    # 如果没找到按钮但 URL 已经变了，也算成功
                    if self.driver.current_url != pre_click_url:
                         return True
                    return False
                
                time.sleep(2)
                return True
            
            logging.error("未找到验证码或验证链接")
            return False
            
        except _SessionExportedBeforeSubmit as e:
            logging.info(f"已在最终提交前导出会话：{e}")
            return "SESSION_EXPORTED"
        except Exception as e:
            logging.error(f"处理邮箱验证失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _check_password_page(self):
        """检测是否在密码页面（通过页面元素检测）"""
        try:
            logging.info("检查是否在密码页面...")
            
            # 检查页面中是否存在密码相关元素
            all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
            password_fields = [inp for inp in all_inputs if inp.get_attribute('name') == 'password']
            confirm_fields = [inp for inp in all_inputs if inp.get_attribute('name') == 'confirmPassword']
            
            # 检查是否存在create password相关文本
            page_source = self.driver.page_source.lower()
            has_password_text = 'create password' in page_source or 'confirm password' in page_source
            
            # 检查是否存在密码输入框
            has_password_input = len(password_fields) > 0
            has_confirm_input = len(confirm_fields) > 0
            
            # 检查是否存在表单
            forms = self.driver.find_elements(By.TAG_NAME, "form")
            
            logging.info(f"密码字段数量: {len(password_fields)}, 确认字段数量: {len(confirm_fields)}")
            logging.info(f"页面包含密码文本: {has_password_text}")
            logging.info(f"表单数量: {len(forms)}")
            
            # 如果存在密码字段或密码相关文本，认为是密码页面
            if has_password_input or has_confirm_input or has_password_text:
                logging.info("检测到密码页面元素")
                return True
            
            # 检查是否存在continue按钮（密码页面的）
            continue_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Continue')]")
            logging.info(f"Continue按钮数量: {len(continue_buttons)}")
            
            if len(continue_buttons) > 0 and (has_password_input or has_confirm_input):
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"检查密码页面失败: {e}")
            return False
    
    def _submit_form_directly(self):
        """直接提交表单（当按钮点击无效时）"""
        try:
            logging.info("尝试直接提交表单...")
            
            forms = self.driver.find_elements(By.TAG_NAME, "form")
            if not forms:
                logging.error("未找到表单")
                return False
            
            form = forms[0]
            
            url_before = self.driver.current_url
            logging.info(f"提交前URL: {url_before}")
            
            self.driver.execute_script("""
                var form = arguments[0];
                var event = new Event('submit', { bubbles: true, cancelable: true });
                form.dispatchEvent(event);
                if (!event.defaultPrevented) {
                    form.submit();
                }
            """, form)
            
            self.human_delay(1, 2)
            
            url_after = self.driver.current_url
            if url_after != url_before:
                logging.info("表单提交成功，URL已变化")
                return True
            
            logging.warning("表单提交后URL未变化")
            return False
            
        except Exception as e:
            logging.error(f"直接提交表单失败: {e}")
            return False
    
    def _click_continue_with_retry(self, max_retries=3):
        """带重试的Continue按钮点击"""
        for attempt in range(max_retries):
            try:
                logging.info(f"尝试点击Continue按钮 (第{attempt + 1}次)")
                
                continue_button = self._find_continue_button()
                
                if not continue_button:
                    logging.warning(f"第{attempt + 1}次尝试：未找到Continue按钮")
                    self.human_delay(1, 2)
                    continue
                
                # 对于从Shadow DOM返回的元素，is_displayed()可能不准确，
                # 如果是通过JS找到的，我们通常认为它是可见的
                try:
                    is_visible = continue_button.is_displayed()
                except:
                    is_visible = True
                    
                if not is_visible:
                    logging.warning(f"第{attempt + 1}次尝试：按钮不可见，尝试强制点击")
                
                logging.info("准备点击Continue按钮...")
                
                url_before = self.driver.current_url
                
                try:
                    self.human_click(continue_button, offset_x=random.uniform(-3, 3), offset_y=random.uniform(-3, 3))
                except:
                    self.driver.execute_script("arguments[0].click();", continue_button)
                
                self.human_delay(0.5, 1.0)
                
                url_after = self.driver.current_url
                
                if url_after != url_before:
                    logging.info("Continue按钮点击成功，页面已跳转")
                    return True
                else:
                    # URL没变化，但检查是否到达密码页面（通过元素检测）
                    if self._check_password_page():
                        logging.info("Continue按钮点击成功，已到达密码页面！")
                        return True
                    else:
                        # 不在密码页面了，说明可能已经跳转到了下一个阶段
                        # 检查页面是否还有密码相关元素，如果没有说明可能成功了
                        page_source = self.driver.page_source.lower()
                        if "password" not in page_source and "create password" not in page_source:
                            logging.info("密码页面元素已消失，可能已成功提交")
                            return True
                    
                    logging.warning(f"第{attempt + 1}次尝试：点击后URL未变化")
                    
                    if self._check_form_validation_errors():
                        logging.warning("检测到表单验证错误")
                        return False
                    
                    self.human_delay(1, 2)
                    
            except Exception as e:
                logging.error(f"第{attempt + 1}次点击失败: {e}")
                self.human_delay(1, 2)
        
        logging.error(f"连续{max_retries}次点击Continue按钮失败，尝试直接提交表单...")
        
        if self._submit_form_directly():
            return True
        
        return False
    
    def _detect_turnstile_in_shadow_dom(self):
        """深度检测Shadow DOM中的Turnstile验证元素"""
        try:
            logging.info("正在深度检测Shadow DOM中的Turnstile元素...")
            
            turnstile_info = self.driver.execute_script("""
                function findTurnstileInShadow(root, depth, results) {
                    if (depth > 5) return results;
                    if (!results) results = [];
                    
                    var tree = document.createTreeWalker(
                        root || document.body,
                        NodeFilter.SHOW_ELEMENT,
                        null,
                        false
                    );
                    
                    var node;
                    while (node = tree.nextNode()) {
                        var outerHTML = node.outerHTML || '';
                        var className = String(node.className || '');
                        var id = String(node.id || '');
                        var dataAttr = '';
                        
                        for (var i = 0; i < node.attributes.length; i++) {
                            var attr = node.attributes[i];
                            if (attr.name.indexOf('data-') === 0 || 
                                attr.name.indexOf('turnstile') >= 0 ||
                                attr.name.indexOf('cf-') >= 0) {
                                dataAttr += attr.name + '=' + attr.value + ';';
                            }
                        }
                        
                        // NOTE: Avoid overly-broad matching like `outerHTML.includes('challenge')`.
                        // Many normal pages contain the word 'challenge' in scripts/URLs which causes false positives.
                        var isTurnstileRelated = (
                            outerHTML.indexOf('cf-turnstile') >= 0 ||
                            outerHTML.indexOf('turnstile') >= 0 ||
                            className.indexOf('turnstile') >= 0 ||
                            id.indexOf('turnstile') >= 0 ||
                            dataAttr.indexOf('sitekey') >= 0 ||
                            dataAttr.indexOf('turnstile') >= 0
                        );
                        
                        if (isTurnstileRelated && node.offsetParent !== null) {
                            var rect = node.getBoundingClientRect();
                            if (rect.width > 10 && rect.height > 10) {
                                results.push({
                                    tag: node.tagName,
                                    class: className,
                                    id: id,
                                    dataAttrs: dataAttr,
                                    text: (node.innerText || '').substring(0, 100),
                                    rect: { width: rect.width, height: rect.height },
                                    depth: depth,
                                    hasShadowRoot: !!node.shadowRoot
                                });
                            }
                        }
                        
                        if (node.shadowRoot) {
                            findTurnstileInShadow(node.shadowRoot, depth + 1, results);
                        }
                    }
                    return results;
                }
                
                var results = findTurnstileInShadow();
                return {
                    count: results.length,
                    elements: results
                };
            """)
            
            if turnstile_info and turnstile_info.get('count', 0) > 0:
                logging.info(f"在Shadow DOM中找到 {turnstile_info['count']} 个Turnstile相关元素:")
                for i, el in enumerate(turnstile_info.get('elements', [])[:10]):
                    logging.info(f"  Turnstile元素[{i}]: tag={el['tag']}, class={el['class']}, depth={el['depth']}")
                return turnstile_info
            else:
                logging.info("未在Shadow DOM中找到Turnstile元素")
                return None
                
        except Exception as e:
            logging.error(f"检测Shadow DOM Turnstile失败: {e}")
            return None
    
    def _click_turnstile_in_shadow_dom(self, turnstile_info):
        """点击Shadow DOM中的Turnstile验证复选框"""
        try:
            if not turnstile_info or not turnstile_info.get('elements'):
                logging.warning("没有Turnstile信息可点击")
                return False
                
            elements = turnstile_info.get('elements', [])
            logging.info(f"在Shadow DOM中找到 {len(elements)} 个Turnstile相关元素")
            
            checkbox_clicked = False
            
            for i, el in enumerate(elements):
                try:
                    tag = el.get('tag', '').upper()
                    cls = el.get('class', '').lower()
                    
                    if tag == 'LABEL' and ('checkbox' in cls or 'turnstile' in cls or 'cf-' in cls or 'i\'m' in cls or 'human' in cls or 'verify' in cls):
                        selectors = []
                        if el.get('id'):
                            selectors.append(f"#{el.get('id')}")
                        if el.get('class'):
                            for c in el.get('class', '').split():
                                if c and len(c) > 2:
                                    selectors.append(f".{c}")
                        
                        for selector in selectors:
                            try:
                                found_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                                for element in found_elements:
                                    if element.is_displayed():
                                        logging.info(f"点击Label元素 {selector} (验证复选框)")
                                        self.human_click(element, offset_x=random.uniform(-5, 5), offset_y=random.uniform(-3, 3))
                                        checkbox_clicked = True
                                        time.sleep(2)
                                        return True
                            except:
                                continue
                    
                    if tag == 'INPUT' and el.get('type', '').lower() == 'checkbox':
                        selectors = []
                        if el.get('id'):
                            selectors.append(f"#{el.get('id')}")
                        if el.get('name'):
                            selectors.append(f"[name='{el.get('name')}']")
                        
                        for selector in selectors:
                            try:
                                found_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                                for element in found_elements:
                                    if element.is_displayed() and not element.is_selected():
                                        logging.info(f"点击Input Checkbox {selector}")
                                        self.human_click(element, offset_x=random.uniform(-5, 5), offset_y=random.uniform(-3, 3))
                                        checkbox_clicked = True
                                        time.sleep(2)
                                        return True
                            except:
                                continue
                                
                except Exception as e:
                    logging.warning(f"处理Turnstile元素[{i}]失败: {e}")
                    continue
            
            if not checkbox_clicked:
                logging.info("未找到验证复选框，尝试查找iframe内的checkbox...")
                return self._click_turnstile_checkbox_in_iframes()
                
            return checkbox_clicked
            
        except Exception as e:
            logging.error(f"点击Shadow DOM Turnstile失败: {e}")
            return False
    
    def _click_turnstile_checkbox_in_iframes(self):
        """在所有iframe中查找并点击Turnstile复选框"""
        try:
            logging.info("在页面iframe中查找Turnstile复选框...")
            
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            logging.info(f"找到 {len(iframes)} 个iframe")
            
            for i, iframe in enumerate(iframes):
                try:
                    if not iframe.is_displayed():
                        continue
                    
                    src = iframe.get_attribute('src') or ''
                    title = iframe.get_attribute('title') or ''
                    
                    if 'turnstile' in (src + title).lower() or 'challenge' in (src + title).lower():
                        logging.info(f"切换到iframe[{i}]: {title[:50]}")
                        self.driver.switch_to.frame(iframe)
                        time.sleep(1)
                        
                        labels = self.driver.find_elements(By.TAG_NAME, "label")
                        for label in labels:
                            try:
                                if not label.is_displayed():
                                    continue
                                text = label.text.lower()
                                if "i'm" in text or "verify" in text or "human" in text or "challenge" in text:
                                    logging.info(f"找到验证label: {text[:30]}")
                                    self.driver.execute_script("arguments[0].click();", label)
                                    self.driver.switch_to.default_content()
                                    return True
                            except:
                                continue
                        
                        checkboxes = self.driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
                        for cb in checkboxes:
                            try:
                                if cb.is_displayed() and not cb.is_selected():
                                    logging.info("找到并点击checkbox")
                                    self.driver.execute_script("arguments[0].click();", cb)
                                    self.driver.switch_to.default_content()
                                    return True
                            except:
                                continue
                        
                        self.driver.switch_to.default_content()
                except Exception as e:
                    try:
                        self.driver.switch_to.default_content()
                    except:
                        pass
                    continue
            
            return False
            
        except Exception as e:
            logging.error(f"查找iframe复选框失败: {e}")
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            return False
    
    def _detect_and_click_turnstile(self):
        """综合检测并点击Turnstile验证"""
        try:
            logging.info("开始综合检测Turnstile验证...")
            
            time.sleep(3)
            
            turnstile_iframes = self.driver.find_elements(By.CSS_SELECTOR, 
                "iframe[title*='turnstile' i], iframe[title*='challenge' i], iframe[title*='widget' i], iframe[src*='turnstile']")
            
            logging.info(f"检测到 {len(turnstile_iframes)} 个Turnstile相关iframe")
            
            if not turnstile_iframes:
                logging.info("未找到Turnstile iframe，检查JavaScript状态...")
                
                js_result = self.driver.execute_script("""
                    var results = {
                        turnstileLoaded: false,
                        turnstileWidgets: [],
                        turnstileElements: [],
                        captchaChallenge: false,
                        error: null
                    };
                    
                    if (typeof Turnstile !== 'undefined') {
                        results.turnstileLoaded = true;
                    }
                    
                    if (typeof Turnstile !== 'undefined' && Turnstile.widgets) {
                        for (var id in Turnstile.widgets) {
                            results.turnstileWidgets.push({
                                id: id,
                                status: Turnstile.widgets[id] ? Turnstile.widgets[id].status : 'unknown'
                            });
                        }
                    }
                    
                    var turnstileDivs = document.querySelectorAll('[class*="turnstile"]');
                    turnstileDivs.forEach(function(el) {
                        results.turnstileElements.push({
                            tag: el.tagName,
                            className: el.className,
                            visible: el.offsetParent !== null,
                            hasIframe: el.querySelector('iframe') !== null
                        });
                    });
                    
                    var challenge = document.querySelector('.captcha-challenge, [class*="challenge"]');
                    results.captchaChallenge = challenge !== null && challenge.offsetParent !== null;
                    
                    return results;
                """)
                
                if js_result:
                    logging.info(f"Turnstile JS加载: {js_result.get('turnstileLoaded', False)}")
                    logging.info(f"Turnstile widgets: {js_result.get('turnstileWidgets', [])}")
                    logging.info(f"Turnstile elements: {len(js_result.get('turnstileElements', []))}")
                    logging.info(f"CAPTCHA挑战: {js_result.get('captchaChallenge', False)}")
                    
                    # 检查隐藏输入框
                    try:
                        resp_input = self.driver.find_element(By.CSS_SELECTOR, 'input[name="cf-turnstile-response"]')
                        if resp_input:
                            val = resp_input.get_attribute("value")
                            logging.info(f"Turnstile 响应输入框存在，当前值长度: {len(val) if val else 0}")
                            # Do not treat as solved unless token is sufficiently long
                            if val and len(val) >= 80:
                                logging.info("检测到 Turnstile token 已存在")
                                return True
                    except:
                        pass
                    
                    if js_result.get('turnstileWidgets'):
                        for widget in js_result['turnstileWidgets']:
                            logging.info(f"  Widget[{widget.get('id', '?')}]: {widget.get('status', 'unknown')}")
                    
                    if js_result.get('turnstileElements'):
                        for elem in js_result['turnstileElements'][:5]:
                            logging.info(f"  Element: {elem.get('tag', '?')} visible={elem.get('visible', False)}")
            
            # 增强型 iframe 检测：如果上面的常规 selector 没找到，尝试通过 src 查找
            if not turnstile_iframes:
                turnstile_iframes = self.driver.find_elements(By.XPATH, "//iframe[contains(@src, 'challenges.cloudflare.com')]")
                if turnstile_iframes:
                    logging.info(f"通过 XPATH 找到 {len(turnstile_iframes)} 个 Cloudflare iframe")

            for i, iframe in enumerate(turnstile_iframes):
                try:
                    title = iframe.get_attribute("title") or ""
                    src = iframe.get_attribute("src") or ""
                    
                    logging.info(f"iframe[{i}]: title={title[:50]}, src={src[:50]}")
                    
                    # 尝试切换并点击
                    try:
                        self.driver.switch_to.frame(iframe)
                        logging.info(f"已切换到 iframe[{i}]")
                        
                        time.sleep(random.uniform(1, 2))
                        
                        # 尝试多种点击目标
                        click_selectors = [
                            "label[for*='turnstile']", "label[class*='turnstile']", 
                            "label[aria-label*='turnstile']", "#challenge-stage",
                            "input[type='checkbox']", ".ctp-checkbox-label"
                        ]
                        
                        clicked = False
                        for sel in click_selectors:
                            try:
                                target = self.driver.find_element(By.CSS_SELECTOR, sel)
                                if target.is_displayed():
                                    logging.info(f"找到点击目标: {sel}，尝试点击...")
                                    self.driver.execute_script("arguments[0].click();", target)
                                    clicked = True
                                    logging.info(f"点击 {sel} 成功")
                                    break
                            except:
                                continue
                        
                        # 如果在 iframe 内部没点到，回到主文档尝试直接点击 iframe 容器
                        self.driver.switch_to.default_content()
                        
                        if not clicked:
                            logging.info(f"iframe[{i}] 内部未找到可点击元素，尝试在主页面点击 iframe 中心点...")
                            try:
                                actions = ActionChains(self.driver)
                                actions.move_to_element(iframe).click().perform()
                                logging.info(f"主页面点击 iframe[{i}] 成功")
                                clicked = True
                            except Exception as click_err:
                                logging.warning(f"主页面点击 iframe 失败: {click_err}")
                        
                        if clicked:
                            return True
                            
                    except Exception as e:
                        logging.warning(f"处理 iframe[{i}] 时出错: {e}")
                        self.driver.switch_to.default_content()
                        continue
                except Exception as outer_e:
                    logging.error(f"遍历 iframe[{i}] 时出错: {outer_e}")
                    continue
            
            return False
            
        except Exception as e:
            logging.error(f"综合检测Turnstile失败: {e}")
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            return False
    
    def _is_turnstile_verifying(self):
        """检测Turnstile验证复选框是否仍在验证中"""
        try:
            turnstile_iframes = self.driver.find_elements(By.CSS_SELECTOR, 
                "iframe[title*='turnstile' i], iframe[title*='challenge' i]")
            
            for iframe in turnstile_iframes:
                try:
                    self.driver.switch_to.frame(iframe)
                    
                    verifying_indicators = self.driver.find_elements(By.CSS_SELECTOR,
                        ".challenge-viewing, .turnstile-spinner, [class*='loading' i], "
                        "[class*='spinner' i], [class*='verifying' i], .cf-turnstile"
                    )
                    
                    if verifying_indicators:
                        self.driver.switch_to.default_content()
                        return True
                    
                    body_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
                    if "verifying" in body_text or "checking" in body_text or "loading" in body_text:
                        self.driver.switch_to.default_content()
                        return True
                        
                    self.driver.switch_to.default_content()
                except:
                    self.driver.switch_to.default_content()
            
            page_source = self.driver.page_source.lower()
            if "cf-challenge-widget" in page_source or "turnstile-loading" in page_source:
                return True
                
            return False
            
        except Exception as e:
            logging.error(f"检测验证状态失败: {e}")
            return False
    
    def _wait_for_verification_complete(self, timeout=60):
        """等待Cloudflare验证完成 - 增强版"""
        try:
            logging.info(f"等待验证完成（最多{timeout}秒）...")
            
            start_time = time.time()
            last_status = None
            no_change_count = 0
            
            while time.time() - start_time < timeout:
                elapsed = int(time.time() - start_time)
                page_source = self.driver.page_source.lower()
                
                try:
                    self.driver.switch_to.default_content()
                except:
                    pass
                
                continue_btn = None
                try:
                    continue_btns = self.driver.find_elements(By.XPATH, 
                        "//button[contains(text(), 'Continue') or contains(text(), 'continue')]")
                    for btn in continue_btns:
                        if btn.is_displayed() and btn.is_enabled():
                            continue_btn = btn
                            break
                except:
                    pass
                
                back_btn = None
                try:
                    back_btns = self.driver.find_elements(By.XPATH, 
                        "//button[contains(text(), 'Back') or contains(text(), 'back')]")
                    for btn in back_btns:
                        if btn.is_displayed():
                            back_btn = btn
                            break
                except:
                    pass
                
                if continue_btn and continue_btn.is_displayed():
                    if back_btn and back_btn.is_displayed():
                        logging.info(f"同时检测到Continue和Back按钮（已用时{elapsed}秒）- 验证成功")
                        return True
                    elif "password" not in page_source and "create" not in page_source:
                        logging.info(f"检测到Continue按钮且不在密码页面（已用时{elapsed}秒）- 验证成功")
                        return True
                
                loading_indicators = page_source.count('loading') + page_source.count('verifying') + page_source.count('checking')
                turnstile_elements = len(self.driver.find_elements(By.CSS_SELECTOR, 
                    ".cf-turnstile, [class*='turnstile'], iframe[title*='Turnstile'], [class*='challenge']"))
                
                if turnstile_elements > 0 or loading_indicators > 2:
                    if elapsed > 5 and elapsed % 10 == 0:
                        logging.info(f"验证进行中...（已用时{elapsed}秒，元素数:{turnstile_elements}）")
                    time.sleep(1)
                    continue
                
                if continue_btn:
                    logging.info(f"检测到Continue按钮（已用时{elapsed}秒）- 验证成功")
                    return True
                
                if elapsed > 10:
                    try:
                        body = self.driver.find_element(By.TAG_NAME, "body")
                        body_text = body.text.lower()
                        if "success" in body_text or "verified" in body_text:
                            logging.info(f"检测到成功消息（已用时{elapsed}秒）- 验证成功")
                            return True
                        if "something went wrong" in body_text or "error" in body_text:
                            logging.info(f"检测到错误消息（已用时{elapsed}秒）- 验证可能失败")
                            return False
                    except:
                        pass
                
                if elapsed > 15:
                    try:
                        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        turnstile_iframes = [f for f in iframes if 
                            f.is_displayed() and 'turnstile' in (f.get_attribute('src') or '' + f.get_attribute('title') or '').lower()]
                        
                        if len(turnstile_iframes) == 0:
                            logging.info(f"Turnstile iframe已消失（已用时{elapsed}秒）")
                            
                            if continue_btn:
                                logging.info(f"验证元素消失且检测到Continue按钮 - 验证成功")
                                return True
                            
                            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
                            if "email" in page_text or "onboarding" in page_text or "welcome" in page_text:
                                logging.info(f"页面已跳转至下一步 - 验证成功")
                                return True
                    except Exception as e:
                        pass
                
                if elapsed > 30:
                    logging.info(f"等待时间较长（已用时{elapsed}秒），检查是否有其他问题...")
                    try:
                        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        visible_iframes = [f for f in iframes if f.is_displayed()]
                        logging.info(f"可见iframe数量: {len(visible_iframes)}")
                        
                        for f in visible_iframes[:3]:
                            try:
                                title = f.get_attribute('title') or ''
                                src = f.get_attribute('src') or ''
                                logging.info(f"  iframe: title={title[:30]}, src={src[:50]}")
                            except:
                                pass
                    except:
                        pass
                
                time.sleep(1)
            
            logging.warning(f"等待验证超时（{timeout}秒）")
            
            try:
                continue_btn = self.driver.find_element(By.XPATH, 
                    "//button[contains(text(), 'Continue') or contains(text(), 'continue')]")
                if continue_btn and continue_btn.is_displayed() and continue_btn.is_enabled():
                    logging.info("超时但检测到Continue按钮，视为验证成功")
                    return True
            except:
                pass
            
            return None
            
        except Exception as e:
            logging.error(f"等待验证失败: {e}")
            return None

    def _get_turnstile_response_value(self):
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, "input[name='cf-turnstile-response']")
            return el.get_attribute("value") or ""
        except Exception:
            return ""

    def _has_embedded_turnstile(self) -> bool:
        try:
            if self.driver.find_elements(By.CSS_SELECTOR, "input[name='cf-turnstile-response']"):
                return True
            if self.driver.find_elements(By.CSS_SELECTOR, "script[src*='challenges.cloudflare.com/turnstile']"):
                return True
            return False
        except Exception:
            return False

    def _is_turnstile_solved(self) -> bool:
        token = self._get_turnstile_response_value()
        # token usually is a long string; length threshold avoids transient/partial values
        return len(token) >= 80

    def _wait_for_embedded_turnstile(self, timeout=None) -> bool:
        if timeout is None:
            timeout = TURNSTILE_WAIT_TIMEOUT

        try:
            if not self._has_embedded_turnstile():
                return True

            if self._is_turnstile_solved():
                return True

            if self.headless:
                if not ALLOW_HEADLESS_TURNSTILE_WAIT:
                    raise RuntimeError(
                        "检测到嵌入式 Turnstile，但当前是 headless/CI 模式无法人工完成。"
                        "如需在 CI 全自动运行，请在授权测试站点启用自动放行（测试 sitekey/白名单/免验证），"
                        "并设置环境变量 ALLOW_HEADLESS_TURNSTILE_WAIT=true。"
                    )

                logging.info(f"headless 模式：等待 Turnstile 自动生成 token（timeout={timeout}s）")
                start = time.time()
                while time.time() - start < timeout:
                    if not self._has_embedded_turnstile():
                        return True
                    if self._is_turnstile_solved():
                        logging.info("检测到 Turnstile token 已生成")
                        return True
                    time.sleep(CLOUDFLARE_CHECK_INTERVAL)

                self._dump_debug_artifacts(tag="turnstile_timeout")
                return False

            show_message(
                "需要人工完成验证",
                "检测到页面存在 Turnstile（cf-turnstile-response）。请在打开的浏览器窗口中完成验证，完成后程序会自动继续。",
                type_="info",
            )

            start = time.time()
            while time.time() - start < timeout:
                if not self._has_embedded_turnstile():
                    return True
                if self._is_turnstile_solved():
                    logging.info("检测到 Turnstile token 已生成")
                    return True
                time.sleep(CLOUDFLARE_CHECK_INTERVAL)

            logging.warning(f"等待 Turnstile token 超时（{timeout}秒）")
            return False
        except Exception as e:
            logging.error(f"等待 Turnstile token 失败: {e}")
            return False

    def _wait_for_post_turnstile_progress(self, start_url: str, timeout=None) -> bool:
        if timeout is None:
            timeout = CLOUDFLARE_TIMEOUT

        try:
            start = time.time()
            prompted = False
            last_click_ts = 0.0
            while time.time() - start < timeout:
                current_url = (self.driver.current_url or "")
                lower_url = current_url.lower()

                if current_url != start_url and any(x in lower_url for x in ["verify", "otp", "onboarding", "password"]):
                    return True

                try:
                    if self._check_email_verification_required():
                        return True
                except Exception:
                    pass

                try:
                    if self.handle_onboarding_check_only():
                        return True
                except Exception:
                    pass

                try:
                    candidates = self.driver.find_elements(By.TAG_NAME, "button")
                    action_btn = None
                    for b in candidates:
                        try:
                            if not b.is_displayed():
                                continue
                            txt = (b.text or b.get_attribute("innerText") or "").strip().lower()
                            if not txt:
                                continue
                            is_create_account = ("create" in txt and "account" in txt)
                            if any(k in txt for k in ["continue", "next", "submit", "verify", "confirm"]) or is_create_account:
                                action_btn = b
                                break
                        except Exception:
                            continue

                    if action_btn:
                        is_test_site = "windsurf.com" in ((self.driver.current_url or "").lower())
                        if is_test_site:
                            if (action_btn.is_enabled() or (time.time() - start > 6)) and (time.time() - last_click_ts > 3):
                                last_click_ts = time.time()
                                try:
                                    self.driver.execute_script("arguments[0].click();", action_btn)
                                except Exception:
                                    try:
                                        self.human_click(action_btn)
                                    except Exception:
                                        pass
                        elif not prompted and not self.headless:
                            prompted = True
                            show_message(
                                "需要点击继续",
                                "Turnstile 已通过，但页面尚未继续。请点击页面上的 Continue/Submit 按钮以进入下一步（验证码/引导页）。",
                                type_="info",
                            )
                except Exception:
                    pass

                time.sleep(CLOUDFLARE_CHECK_INTERVAL)

            return False
        except Exception:
            return False

    def _get_cookie_value(self, name: str):
        """Get cookie value by name; returns None if not found."""
        try:
            for c in self.driver.get_cookies():
                if c.get("name") == name:
                    return c.get("value")
            return None
        except Exception:
            return None

    def _log_page_diagnostics(self):
        """记录页面诊断信息，用于状态机判断"""
        try:
            url = self.driver.current_url
            title = self.driver.title
            
            # 按钮特征
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            btn_info = []
            for b in buttons:
                try:
                    text = b.text.strip() or b.get_attribute("innerText") or b.get_attribute("value")
                    is_enabled = b.is_enabled()
                    is_visible = b.is_displayed()
                    if text and is_visible:
                        btn_info.append(f"[{text}](enabled:{is_enabled})")
                except:
                    continue
            
            # 输入框特征
            inputs = self.driver.find_elements(By.TAG_NAME, "input")
            input_info = []
            for i in inputs:
                try:
                    name = i.get_attribute("name")
                    type_attr = i.get_attribute("type")
                    placeholder = i.get_attribute("placeholder")
                    is_visible = i.is_displayed()
                    if is_visible:
                        input_info.append(f"[{name or type_attr or 'no-name'}](placeholder:{placeholder})")
                except:
                    continue
            
            # 文本特征
            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            keywords = ["verification", "code", "otp", "onboarding", "name", "password", "welcome"]
            found_keywords = [k for k in keywords if k in page_text]

            logging.info(f"--- 页面诊断报告 ---")
            logging.info(f"URL: {url}")
            logging.info(f"Title: {title}")
            logging.info(f"可见按钮: {', '.join(btn_info[:10])}")
            logging.info(f"可见输入框: {', '.join(input_info[:10])}")
            logging.info(f"匹配关键词: {', '.join(found_keywords)}")
            logging.info(f"-------------------")
            
            return {
                "url": url,
                "buttons": btn_info,
                "inputs": input_info,
                "keywords": found_keywords
            }
        except Exception as e:
            logging.error(f"执行页面诊断失败: {e}")
            return {}

    def _is_cloudflare_challenge_page(self) -> bool:
        """Detect whether current page is a Cloudflare challenge/waiting page.

        This is used to avoid false-positive 'verified' states.
        """
        try:
            url = (self.driver.current_url or "").lower()
            title = (self.driver.title or "").lower()
            src = (self.driver.page_source or "").lower()

            # Strong indicators
            if "/cdn-cgi/" in url:
                return True
            if "challenge-platform" in src or "cf-challenge" in src:
                return True

            # Common Cloudflare waiting titles/text
            title_markers = [
                "just a moment",
                "attention required",
                "checking your browser",
                "cloudflare",
            ]
            if any(m in title for m in title_markers):
                return True

            body_markers = [
                "checking your browser",
                "ddos protection",
                "cf-browser-verification",
            ]
            if any(m in src for m in body_markers):
                return True

            return False
        except Exception:
            return False

    def _wait_for_cloudflare_clearance(self, timeout: int = None) -> bool:
        """Wait until Cloudflare challenge is cleared.

        No bypass: if challenge requires user interaction, we prompt the user to complete it
        in the opened browser window and then we wait for clearance.
        """
        if timeout is None:
            timeout = CLOUDFLARE_TIMEOUT

        try:
            if not self._is_cloudflare_challenge_page():
                return True

            if self.headless:
                if not ALLOW_HEADLESS_TURNSTILE_WAIT:
                    raise RuntimeError(
                        "检测到 Cloudflare/Turnstile 需要人工验证，但当前是 headless/CI 模式无法手动完成。"
                        "如需在 CI 全自动运行，请在授权测试站点启用自动放行（测试 sitekey/白名单/免验证），"
                        "并设置环境变量 ALLOW_HEADLESS_TURNSTILE_WAIT=true。"
                    )

                logging.info(f"headless 模式：等待 Cloudflare 自动放行（timeout={timeout}s）")
                start = time.time()
                while time.time() - start < timeout:
                    cf_clearance = self._get_cookie_value("cf_clearance")
                    if cf_clearance:
                        logging.info("检测到 cf_clearance cookie，Cloudflare 可能已放行")
                    if not self._is_cloudflare_challenge_page():
                        logging.info("Cloudflare 挑战页面已消失")
                        return True
                    if self._is_turnstile_solved():
                        logging.info("检测到 Turnstile token 已生成（可能已放行）")
                        return True
                    time.sleep(CLOUDFLARE_CHECK_INTERVAL)

                self._dump_debug_artifacts(tag="cloudflare_timeout")
                return False

            warned = False
            start = time.time()
            while time.time() - start < timeout:
                try:
                    self.driver.switch_to.default_content()
                except Exception:
                    pass

                if not warned:
                    warned = True
                    show_message(
                        "需要人工完成验证",
                        "检测到 Cloudflare 验证页面。请在打开的浏览器窗口中手动完成验证（如勾选/验证码/等待），完成后程序会自动继续。",
                        type_="info",
                    )

                cf_clearance = self._get_cookie_value("cf_clearance")
                if cf_clearance:
                    logging.info("检测到 cf_clearance cookie，Cloudflare 可能已放行")

                if not self._is_cloudflare_challenge_page():
                    logging.info("Cloudflare 挑战页面已消失")
                    return True

                time.sleep(CLOUDFLARE_CHECK_INTERVAL)

            logging.warning(f"等待 Cloudflare 放行超时（{timeout}秒）")
            return False
        except Exception as e:
            logging.error(f"等待 Cloudflare 放行失败: {e}")
            return False
    
    def _is_cloudflare_present(self) -> bool:
        """更稳定的 Cloudflare 检测"""
        try:
            # OTP/邮箱验证码页面优先：避免把验证码页残留的 turnstile/script 误判成 Cloudflare 验证页
            try:
                if self._check_email_verification_required():
                    return False
            except Exception:
                pass

            # 多重检测策略：避免 OTP/普通页面仅因为加载了 turnstile 脚本而误判。
            strong_signals = []
            weak_signals = []

            # 1) 强信号：challenge / browser verification
            try:
                if self.driver.find_elements(By.CSS_SELECTOR, ".cf-browser-verification, #cf-wrapper"):
                    strong_signals.append("cf-browser-verification")
            except Exception:
                pass

            # 2) 强信号：Turnstile 容器 / sitekey / response input
            try:
                if self.driver.find_elements(By.CSS_SELECTOR, ".cf-turnstile, [data-sitekey], .turnstile"):
                    strong_signals.append("turnstile-container")
            except Exception:
                pass

            try:
                resp_inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[name='cf-turnstile-response']")
                if resp_inputs:
                    val = resp_inputs[0].get_attribute("value") or ""
                    # 无论是否有值，存在该 input 就说明页面嵌入了 Turnstile 验证流程
                    strong_signals.append(f"cf-turnstile-response(len={len(val)})")
            except Exception:
                pass

            # 3) 强信号：iframe 指向 challenges.cloudflare.com 或 cloudflare
            try:
                if self.driver.find_elements(By.CSS_SELECTOR, "iframe[src*='challenges.cloudflare.com'], iframe[src*='cloudflare'], iframe[title*='Turnstile']"):
                    strong_signals.append("turnstile-iframe")
            except Exception:
                pass

            # 4) 弱信号：仅脚本/全局对象存在（OTP 页面也可能残留）
            try:
                js_apis = self.driver.execute_script("""
                    return {
                        turnstile: typeof window.turnstile !== 'undefined',
                        recaptcha: typeof window.grecaptcha !== 'undefined',
                        cloudflare: typeof window.cf !== 'undefined'
                    };
                """)
                if js_apis:
                    if js_apis.get("turnstile"):
                        weak_signals.append("window.turnstile")
                    if js_apis.get("recaptcha"):
                        weak_signals.append("window.grecaptcha")
                    if js_apis.get("cloudflare"):
                        weak_signals.append("window.cf")
            except Exception:
                pass

            try:
                if self.driver.find_elements(By.CSS_SELECTOR, "script[src*='challenges.cloudflare.com/turnstile']"):
                    weak_signals.append("turnstile-script")
            except Exception:
                pass
            
            # 5) Shadow DOM：只有在已有强信号时才做补充记录，避免误判
            try:
                shadow_check = self.driver.execute_script("""
                    function hasShadowWithTurnstile(root) {
                        if (!root) return false;
                        if (root.shadowRoot) {
                            if (root.shadowRoot.querySelector('.cf-turnstile, .turnstile, iframe')) return true;
                            if (hasShadowWithTurnstile(root.shadowRoot)) return true;
                        }
                        for (const child of root.children) {
                            if (hasShadowWithTurnstile(child)) return true;
                        }
                        return false;
                    }
                    return hasShadowWithTurnstile(document.body);
                """)
                if shadow_check:
                    weak_signals.append("shadow_dom")
            except:
                pass

            if strong_signals:
                logging.info(f"Cloudflare 检测结果(强): {', '.join(strong_signals)}")
                if weak_signals:
                    logging.info(f"Cloudflare 检测结果(弱): {', '.join(weak_signals)}")
                return True

            # 仅弱信号不认为需要处理（避免 OTP 页面误判）
            if weak_signals:
                logging.info(f"Cloudflare 弱信号(忽略): {', '.join(weak_signals)}")
            return False
            
        except Exception as e:
            logging.error(f"Cloudflare 检测过程中出错: {e}")
            return False

    def _wait_for_cloudflare_resolution(self, timeout=None) -> bool:
        """改进的等待机制"""
        if timeout is None:
            timeout = CLOUDFLARE_TIMEOUT
            
        logging.info(f"等待 Cloudflare 解决，超时时间: {timeout} 秒")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # 1. 检查是否还在验证页面
                if not self._is_cloudflare_present():
                    logging.info("Cloudflare 验证已通过 (未检测到验证元素)")
                    return True
                
                # 2. 检查是否已跳转到下一步
                current_url = self.driver.current_url.lower()
                if any(x in current_url for x in ["password", "verify", "onboarding"]):
                    logging.info(f"页面已跳转，验证可能已通过: {current_url}")
                    return True
                
                # 3. 检查是否有明显的成功标志 (例如某些验证码 iframe 消失)
                time.sleep(CLOUDFLARE_CHECK_INTERVAL)
                
            except Exception as e:
                logging.error(f"等待 Cloudflare 解决时出错: {e}")
                return False
        
        logging.warning(f"等待 Cloudflare 解决超时: {timeout} 秒")
        return False

    def _handle_cloudflare_with_fallback(self) -> bool:
        """统一的 Cloudflare 处理入口"""
        try:
            logging.info("进入统一 Cloudflare 处理流程...")
            
            # 1. 首先尝试标准处理逻辑
            if self.handle_cloudflare_verification():
                # 二次确认：是否真的通过了？
                is_challenge = self._is_cloudflare_challenge_page()
                
                # 检查响应值 (对于嵌入式验证码)
                has_response = self._is_turnstile_solved()
                
                if not is_challenge or has_response:
                    logging.info("标准 Cloudflare 处理成功且通过二次确认")
                    return True
                else:
                    logging.warning("标准处理报告成功，但页面仍处于挑战状态且无响应值，启动增强重试")
            
            # 2. 如果标准处理失败，尝试增强重试处理
            logging.info("标准处理未明确成功，尝试增强重试处理...")
            
            # 等待页面稳定
            time.sleep(3)
            
            # 3. 尝试多次检测并点击
            for attempt in range(CLOUDFLARE_RETRY_COUNT):
                logging.info(f"增强重试第 {attempt + 1}/{CLOUDFLARE_RETRY_COUNT} 次尝试...")
                
                if self._detect_and_click_turnstile():
                    logging.info(f"第 {attempt + 1} 次点击尝试成功，等待解决...")
                    if self._wait_for_cloudflare_resolution(timeout=30):
                        return True
                
                time.sleep(CLOUDFLARE_CHECK_INTERVAL)
            
            # 4. 兜底方案：再次检查 URL 是否已跳转
            current_url = self.driver.current_url.lower()
            if any(x in current_url for x in ["password", "verify", "onboarding"]):
                logging.info(f"虽然验证流程未明确完成，但页面已处于目标状态: {current_url}")
                return True
                
            logging.warning("所有 Cloudflare 处理方法尝试完毕，未能确认成功")
            return False
            
        except Exception as e:
            logging.error(f"Cloudflare 统一处理异常: {e}")
            return False

    def _find_back_button(self):
        """查找返回按钮"""
        try:
            candidates = self.driver.find_elements(By.TAG_NAME, "button")
            for b in candidates:
                try:
                    if not b.is_displayed():
                        continue
                    txt = (b.text or b.get_attribute("innerText") or "").strip().lower()
                    if "back" in txt or "返回" in txt:
                        return b
                except:
                    continue
            return None
        except:
            return None

    def _find_turnstile_with_opencv(self):
        """使用 OpenCV 在截图中定位 Turnstile 验证码复选框，并标注检测区域"""
        try:
            logging.info("正在使用 OpenCV 定位验证码...")
            # 获取当前页面截图
            screenshot = self.driver.get_screenshot_as_png()
            nparr = np.frombuffer(screenshot, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # 创建调试用的副本
            debug_img = img.copy()
            
            # 1. 寻找 Cloudflare 橙色 (#F38020)
            # 在 BGR 空间中，橙色大约是 (32, 128, 243)
            # 定义橙色的范围
            lower_orange = np.array([0, 100, 200])
            upper_orange = np.array([50, 160, 255])
            
            mask = cv2.inRange(img, lower_orange, upper_orange)
            
            # 2. 寻找轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                logging.info("OpenCV 未发现 Cloudflare 特色橙色区域")
                return None
                
            # 3. 分析最大的橙色区域（通常是 logo）
            for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:3]:
                x, y, w, h = cv2.boundingRect(cnt)
                
                # Turnstile 的 logo 宽度通常在 20-40 像素之间
                if 10 < w < 100 and 10 < h < 100:
                    logging.info(f"发现疑似 Cloudflare Logo 区域: x={x}, y={y}, w={w}, h={h}")
                    
                    # 在调试图中绘制检测到的 Logo 框（绿色）
                    cv2.rectangle(debug_img, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    cv2.putText(debug_img, "Logo", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    
                    # --- 视觉文字/状态识别逻辑 (V3 OCR 增强版) ---
                    # 定义探测区 - 适当扩大 y 轴范围，确保文字完整
                    probe_x1 = max(0, x - int(w * 10))
                    probe_x2 = x - 5
                    probe_y1 = max(0, y - 25)
                    probe_y2 = min(img.shape[0], y + h + 25)
                    
                    probe_roi = img[probe_y1:probe_y2, probe_x1:probe_x2]
                    
                    # 使用 OCR 识别文字
                    ocr_text = ""
                    if self.ocr and probe_roi.size > 0:
                        try:
                            # --- OCR 图像预处理优化 V3 (局部放大 + 锐化) ---
                            # 1. 局部放大 3 倍，增加像素细节
                            h_roi, w_roi = probe_roi.shape[:2]
                            probe_roi_large = cv2.resize(probe_roi, (w_roi * 3, h_roi * 3), interpolation=cv2.INTER_CUBIC)
                            
                            # 2. 转为灰度图
                            roi_gray = cv2.cvtColor(probe_roi_large, cv2.COLOR_BGR2GRAY)
                            
                            # 3. 对比度增强 (CLAHE)
                            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                            roi_enhanced = clahe.apply(roi_gray)
                            
                            # 4. 二值化
                            _, roi_thresh = cv2.threshold(roi_enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                            
                            # 转换处理后的图像为 PIL 图像进行识别
                            roi_pil = Image.fromarray(roi_thresh)
                            
                            # 转换为字节流
                            with BytesIO() as bio:
                                roi_pil.save(bio, format="PNG")
                                ocr_text = self.ocr.classification(bio.getvalue())
                            logging.info(f"🔍 OCR (放大3倍) 识别结果: '{ocr_text}'")
                        except Exception as e:
                            logging.error(f"OCR 识别出错: {e}")

                    status = "unknown"
                    
                    # 1. 优先使用 OCR 判定状态
                    # 针对识别偏差（如“口确您是熟”、“确您是”、“认您是”等）进行增强匹配
                    ready_keywords = ["确认", "真人", "点击", "是", "确", "真", "人", "熟", "口", "认"]
                    success_keywords = ["成功", "Success", "对勾", "V", "成", "功"]
                    failed_keywords = ["失败", "Failed", "失效", "!", "X", "失", "败"]
                    
                    if any(word in ocr_text for word in success_keywords):
                        status = "success"
                        logging.info("✅ OCR 识别到“成功”，判定为验证成功！")
                    elif any(word in ocr_text for word in failed_keywords):
                        status = "failed"
                        logging.info(f"❌ OCR 识别到“失败/失效”，判定为验证失败！")
                    elif sum(1 for word in ready_keywords if word in ocr_text) >= 2: # 匹配到2个以上关键字
                        status = "ready"
                        logging.info(f"🚀 OCR 识别到疑似待点击文字 '{ocr_text}'，判定为可点击状态")
                    elif any(word in ocr_text for word in ["verify", "human"]):
                        status = "unknown" # 英文引导不处理，继续等待
                        logging.info("⏳ OCR 识别到英文引导文字，忽略并继续等待中文...")
                    
                    # 2. 如果 OCR 未能识别，则回退到像素/轮廓检查
                    if status == "unknown":
                        # 检查“失败！”（红色特征）
                        lower_red = np.array([0, 0, 150])
                        upper_red = np.array([80, 80, 255])
                        red_mask = cv2.inRange(probe_roi, lower_red, upper_red)
                        if cv2.countNonZero(red_mask) > 40:
                            status = "failed"
                            logging.info("❌ 像素检测到红色失败标志")
                        
                        # 检查“成功!”（绿色特征）
                        elif status == "unknown":
                            lower_green = np.array([40, 150, 40])
                            upper_green = np.array([100, 255, 100])
                            green_mask = cv2.inRange(probe_roi, lower_green, upper_green)
                            # 提高阈值至 60，避开加载圈的少量绿色
                            if cv2.countNonZero(green_mask) > 60:
                                status = "success"
                                logging.info("✅ 像素检测到绿色成功对勾")
                        
                        # 检查复选框轮廓 (待点击状态)
                        if status == "unknown":
                            gray_roi = cv2.cvtColor(probe_roi, cv2.COLOR_BGR2GRAY)
                            edges = cv2.Canny(gray_roi, 50, 150)
                            probe_contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                            for p_cnt in probe_contours:
                                p_x, p_y, p_w, p_h = cv2.boundingRect(p_cnt)
                                aspect_ratio = float(p_w) / p_h
                                if 0.8 < aspect_ratio < 1.2 and 20 < p_w < 50:
                                    status = "ready"
                                    logging.info("🔍 轮廓检测到复选框，判定为待验证状态")
                                    # 标注复选框（仅在 debug_img 上）
                                    cv2.rectangle(debug_img, (probe_x1 + p_x, probe_y1 + p_y), 
                                                  (probe_x1 + p_x + p_w, probe_y1 + p_y + p_h), (255, 0, 0), 2)
                                    break
                    
                    # 在调试图中展示状态
                    cv2.rectangle(debug_img, (probe_x1, probe_y1), (probe_x2, probe_y2), (255, 255, 0), 1)
                    cv2.putText(debug_img, f"Status: {status}", (probe_x1, probe_y1 - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

                    # 坐标维持在 8.5 系数，用户反馈该位置准确
                    click_x = x - int(w * 8.5) 
                    click_y = y + h // 2 + 12
                    
                    if click_x < 0: # 如果 Logo 在左侧
                         click_x = x + int(w * 1.5)
                    
                    # --- 标注位置优化：将 Click 标注移动到探测区域下方，避开文字 ---
                    # 绘制预测的点击位置（红点）
                    cv2.circle(debug_img, (click_x, click_y), 5, (0, 0, 255), -1)
                    
                    # 将坐标文字放到探测区域 probe_y2 的下方 20 像素处
                    label_y = probe_y2 + 20
                    cv2.putText(debug_img, f"Click Pos: ({click_x},{click_y})", (probe_x1, label_y), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                    cv2.line(debug_img, (click_x, click_y), (probe_x1, label_y), (0, 0, 255), 1, cv2.LINE_AA)
                    
                    # 保存调试截图
                    ts = int(time.time())
                    debug_path = f"debug_cf_opencv_{ts}.png"
                    cv2.imwrite(debug_path, debug_img)
                    logging.info(f"✅ OpenCV 检测完成，调试标注图已保存: {debug_path}")
                    
                    return (click_x, click_y, status)
            
            # 4. 如果没找到橙色，尝试寻找 iframe 矩形
            # 虽然 user 想要 OpenCV，但结合 DOM 坐标会更准
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            for iframe in iframes:
                src = iframe.get_attribute("src") or ""
                if "cloudflare" in src or "turnstile" in src:
                    location = iframe.location
                    size = iframe.size
                    # 截图中的坐标可能需要缩放（取决于设备像素比）
                    # 但我们直接用 Selenium 的坐标点击最稳
                    logging.info(f"发现 Cloudflare iframe: {location}, {size}")
                    # 复选框通常在 iframe 的左侧 1/10 处，垂直居中
                    return (location['x'] + 30, location['y'] + size['height'] // 2)

            return None
        except Exception as e:
            logging.error(f"OpenCV 定位出错: {e}")
            return None

    def handle_cloudflare_verification(self, timeout=None):
        """处理 Cloudflare 验证流程 - 基于用户提供的完整 HTML 结构重构"""
        logging.info("--- 收到 Cloudflare 验证请求，首先强制等待 15s 确保加载完成 ---")
        time.sleep(15)
        
        logging.info("--- 开始处理 Cloudflare 验证 (视觉+DOM 混合模式) ---")
        
        if timeout is None:
            timeout = CLOUDFLARE_TIMEOUT

        # 增加 Session 活性检查
        try:
            _ = self.driver.current_url
        except Exception as e:
            logging.error(f"检测到浏览器 Session 已失效: {e}")
            return False

        # --- 视觉前置检查 ---
        # 强制等待后，先看一眼视觉状态
        cv_res = self._find_turnstile_with_opencv()
        if cv_res:
            _, _, status = cv_res
            if status == "success":
                logging.info("视觉确认已通过，直接进入下一步")
                return self._click_continue_if_solved()
            if status == "failed":
                logging.warning("视觉确认已失败，立即触发刷新重试")
                self._try_back_and_refresh()
                return self.handle_cloudflare_verification() # 递归重试
        
        # 1. 深度扫描所有 Iframe
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        target_iframe = None
        
        logging.info(f"检测到页面共有 {len(iframes)} 个 iframe，开始逐一匹配...")
        
        for i, iframe in enumerate(iframes):
            try:
                # 方案 A: 通过 src 识别
                src = (iframe.get_attribute("src") or "").lower()
                if "cloudflare" in src or "challenges" in src:
                    target_iframe = iframe
                    logging.info(f"通过 src 匹配到潜在 iframe [{i}]: {src[:50]}...")
                    break
                
                # 方案 B: 切换进去探测内部特征
                self.driver.switch_to.frame(iframe)
                if self.driver.find_elements(By.ID, "content") or self.driver.find_elements(By.CLASS_NAME, "cb-lb"):
                    target_iframe = iframe
                    logging.info(f"通过内部元素匹配到目标 iframe [{i}]")
                    self.driver.switch_to.default_content()
                    break
                self.driver.switch_to.default_content()
            except Exception:
                try: self.driver.switch_to.default_content()
                except: pass
                continue

        if not target_iframe:
            logging.warning("未通过 DOM 特征找到 Cloudflare 验证框，尝试降级至 OpenCV")
            return self._handle_cloudflare_fallback_opencv()

        # 2. 进入目标 Iframe 执行精准点击
        try:
            self.driver.switch_to.frame(target_iframe)
            
            # 检查是否已成功 (根据文件 1 中的 id="success")
            success_el = self.driver.find_elements(By.ID, "success")
            if success_el and (success_el[0].is_displayed() or "grid" in success_el[0].get_attribute("style")):
                logging.info("✅ 状态检测：验证已自动通过")
                self.driver.switch_to.default_content()
                return self._click_continue_if_solved()

            # 定位复选框 (文件 1 显示它在 .cb-lb 内部)
            checkbox_selectors = [
                (By.CSS_SELECTOR, "input[type='checkbox']"),
                (By.CLASS_NAME, "cb-lb"),
                (By.ID, "content"),
                (By.CSS_SELECTOR, ".cb-i")
            ]
            
            clicked = False
            for by, selector in checkbox_selectors:
                try:
                    el = self.driver.find_element(by, selector)
                    if el:
                        logging.info(f"找到验证元素: {selector}，执行点击...")
                        # 优先使用 ActionChains 模拟真实点击
                        actions = ActionChains(self.driver)
                        actions.move_to_element(el).click().perform()
                        clicked = True
                        break
                except:
                    continue
            
            if not clicked:
                logging.warning("未能定位到具体的复选框元素，尝试点击 iframe 中心...")
                actions = ActionChains(self.driver)
                actions.move_by_offset(30, 30).click().perform() # Turnstile 复选框通常在左上角附近

            time.sleep(3)
            # 再次检查结果
            success_el = self.driver.find_elements(By.ID, "success")
            if success_el and "grid" in success_el[0].get_attribute("style"):
                logging.info("✅ 点击后 DOM 确认验证成功")
                self.driver.switch_to.default_content()
                return self._click_continue_if_solved()

            self.driver.switch_to.default_content()
        except Exception as e:
            logging.error(f"Iframe 内部操作失败: {e}")
            try: self.driver.switch_to.default_content()
            except: pass

        return self._handle_cloudflare_fallback_opencv()

    def _handle_cloudflare_fallback_opencv(self):
        """降级方案：增强的视觉状态感知验证 V2"""
        logging.info("--- 启动 OpenCV 增强视觉验证方案 V2 ---")
        
        # 循环检测状态，最多尝试 10 次，增加重试频率
        for attempt in range(10):
            res = self._find_turnstile_with_opencv()
            if not res:
                logging.info(f"OpenCV 未发现验证组件，重试中 ({attempt+1}/10)...")
                time.sleep(2)
                continue
                
            click_x, click_y, status = res
            
            if status == "success":
                logging.info("✅ 视觉检测到已成功，尝试点击 Continue 跳转...")
                return self._click_continue_if_solved()
            
            if status == "failed":
                logging.warning("❌ 视觉检测到验证失败，触发刷新重试逻辑...")
                self._try_back_and_refresh()
                time.sleep(5) # 等待刷新加载
                continue

            if status == "ready":
                logging.info(f"🚀 识别到“确认您是真人”文字，执行物理点击: ({click_x}, {click_y})")
                try:
                    # 使用 ActionChains 执行物理点击，这种方式穿透力最强
                    actions = ActionChains(self.driver)
                    # 移动到左上角 (0,0) 然后偏移到目标点
                    # 注意：Selenium 的坐标通常不需要考虑缩放，但 ActionChains 是最稳的
                    actions.move_by_offset(click_x, click_y).click().perform()
                    # 点击完记得移回来，避免干扰
                    actions.move_by_offset(-click_x, -click_y).perform()
                    logging.info("👆 已发送 ActionChains 点击指令")
                except Exception as click_err:
                    logging.error(f"ActionChains 点击失败，尝试回退到 JS 点击: {click_err}")
                    self.driver.execute_script(f"""
                        var el = document.elementFromPoint({click_x}, {click_y}) || document.body;
                        var evt = new MouseEvent('click', {{ bubbles: true, cancelable: true, clientX: {click_x}, clientY: {click_y} }});
                        el.dispatchEvent(evt);
                    """)
                
                # 点击后等待验证结果
                time.sleep(5)
                # 再次检查是否成功
                if self._is_turnstile_solved():
                    return self._click_continue_if_solved()
            else:
                logging.info("⏳ 验证组件尚未准备好或正在加载中，继续等待...")
                time.sleep(2)
        
        # 最后尝试后退刷新
        self._try_back_and_refresh()
        return self._is_turnstile_solved()

    def _try_back_and_refresh(self):
        """后退并刷新验证状态"""
        try:
            logging.warning("⚠️ 尝试 '后退-重试' 刷新验证态...")
            back_btn = self._find_back_button()
            if back_btn:
                self.driver.execute_script("arguments[0].click();", back_btn)
                time.sleep(3)
                continue_btn = self._find_continue_button()
                if continue_btn:
                    self.driver.execute_script("arguments[0].click();", continue_btn)
                    time.sleep(5)
        except: pass

    def _click_continue_if_solved(self):
        """如果验证已通过，尝试点击 Continue 按钮"""
        logging.info("正在尝试点击 Continue 按钮以进入下一页...")
        
        # 增加等待逻辑，确保按钮加载并变为可用状态
        continue_btn = None
        for _ in range(10): # 最多等待 5 秒
            continue_btn = self._find_continue_button()
            try:
                if continue_btn and continue_btn.is_enabled():
                    break
            except: pass
            time.sleep(0.5)

        if continue_btn:
            try:
                logging.info("找到按钮，执行点击")
                self.driver.execute_script("arguments[0].click();", continue_btn)
                time.sleep(3)
                return True
            except Exception as e:
                logging.warning(f"点击按钮失败: {e}，尝试模拟点击")
                try:
                    self.human_click(continue_btn)
                    return True
                except:
                    pass
        else:
            logging.warning("未找到可用的 Continue/Create 按钮，可能页面已自动跳转")
        return True

    def _handle_cloudflare_with_fallback(self, timeout=None):
        """逻辑兜底：处理 Cloudflare 挑战页面"""
        try:
            if timeout is None:
                timeout = CLOUDFLARE_TIMEOUT
                
            logging.info("等待页面加载稳定...")
            time.sleep(2)

            max_retries = CLOUDFLARE_RETRY_COUNT
            retry_count = 0
            
            while retry_count < max_retries:
                retry_count += 1
                logging.info(f"第{retry_count}次验证尝试...")
                
                # 检查是否已通过验证并跳转
                current_url = self.driver.current_url.lower()
                if any(x in current_url for x in ["password", "verify", "otp", "onboarding"]):
                    logging.info("检测到页面已成功跳转，验证可能已通过")
                    return True

                turnstile_clicked = self._detect_and_click_turnstile()
                
                if turnstile_clicked:
                    logging.info("Turnstile点击成功，等待验证...")
                    time.sleep(random.uniform(3, 5))
                    
                    verify_result = self._wait_for_verification_complete(timeout=20)
                    
                    if verify_result is True:
                        logging.info("验证成功，尝试点击Continue按钮...")
                        time.sleep(2)
                        
                        if self._click_continue_after_verification(max_retries=2):
                            logging.info("✅ 验证后Continue按钮点击成功")
                            return True
                        else:
                            if not self._is_cloudflare_challenge_page():
                                return True
                            logging.warning("Continue 点击后仍在挑战页，继续等待/重试")
                            if self._wait_for_cloudflare_clearance(timeout=30):
                                return True
                            continue
                    elif verify_result is False:
                        logging.info("验证失败，尝试重新验证")
                        time.sleep(2)
                        continue
                else:
                    if not self._is_cloudflare_challenge_page():
                        return True
                    logging.info("未能自动定位可点击元素，尝试等待 Cloudflare 放行（可人工完成）...")
                    if self._wait_for_cloudflare_clearance(timeout=60):
                        return True
                    continue
                
                time.sleep(2)

            # Final fallback: wait longer for manual completion
            if self._wait_for_cloudflare_clearance(timeout=timeout):
                return True

            return False
            
        except Exception as e:
            logging.error(f"处理Cloudflare验证异常: {e}")
            return False

    def register(self, email=None, password=None):
        """Perform registration process"""
        try:
            # Step 0: Handle automatic email creation if needed
            if not email:
                logging.info("未提供邮箱，正在创建 mail.tm 临时邮箱...")
                try:
                    account = self.mail_client.create_account()
                    email = account.address
                    # 优先使用 DEFAULT_PASSWORD (环境变量)，如果未设置再使用 mail.tm 的随机密码
                    from config import DEFAULT_PASSWORD
                    if DEFAULT_PASSWORD and DEFAULT_PASSWORD != "asdf1234":
                        password = DEFAULT_PASSWORD
                    else:
                        password = password or account.password
                    logging.info(f"成功创建 mail.tm 邮箱: {email}")
                except Exception as e:
                    logging.error(f"创建 mail.tm 邮箱失败: {e}")
                    show_message("错误", "创建临时邮箱失败，请检查网络", type_="error")
                    return False
        
            # 兜底：如果上面流程都没拿到密码，强制使用配置值
            if not password:
                from config import DEFAULT_PASSWORD
                password = DEFAULT_PASSWORD
                
            logging.info(f"本次注册将使用的最终密码: {password}")

            # Setup driver
            if not self.setup_driver():
                show_message("错误", "Chrome浏览器启动失败", type_="error")
                return False
            
            # Open registration page
            logging.info("正在打开注册页面...")
            self.driver.get(REGISTER_URL)
            
            # Check page status
            status = self.check_url_status()
            if status == "EMAIL_EXISTS":
                return "EMAIL_EXISTS"
            elif not status:
                return False
            
            # Fill registration form - Step 1: First name, Last name, Email, Privacy, Continue
            logging.info("正在填写注册信息（第一步）...")
            
            # First name
            try:
                logging.info("正在填写First name...")
                import random
                first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma"]
                first_name = random.choice(first_names)
                
                # 增加重试机制处理陈旧元素
                for attempt in range(3):
                    try:
                        first_name_input = self.wait.until(
                            EC.presence_of_element_located((By.NAME, "firstName"))
                        )
                        self.human_type(first_name_input, first_name)
                        logging.info(f"First name填写完成: {first_name}")
                        break
                    except Exception as e:
                        if "stale" in str(e).lower() and attempt < 2:
                            logging.warning(f"填写First name时检测到陈旧元素，重试 ({attempt + 1}/3)...")
                            time.sleep(1)
                            continue
                        raise
            except Exception as e:
                logging.error(f"填写First name失败: {e}")
                raise
            
            # Last name
            try:
                logging.info("正在填写Last name...")
                last_names = ["Smith", "Johnson", "Brown", "Davis", "Wilson"]
                last_name = random.choice(last_names)
                
                # 增加重试机制
                for attempt in range(3):
                    try:
                        last_name_input = self.wait.until(
                            EC.presence_of_element_located((By.NAME, "lastName"))
                        )
                        self.human_type(last_name_input, last_name)
                        logging.info(f"Last name填写完成: {last_name}")
                        break
                    except Exception as e:
                        if "stale" in str(e).lower() and attempt < 2:
                            logging.warning(f"填写Last name时检测到陈旧元素，重试 ({attempt + 1}/3)...")
                            time.sleep(1)
                            continue
                        raise
            except Exception as e:
                logging.error(f"填写Last name失败: {e}")
                raise
            
            # Email
            try:
                logging.info("正在填写邮箱...")
                email_input = self.wait.until(
                    EC.presence_of_element_located((By.NAME, "email"))
                )
                try:
                    self.human_type(email_input, email)
                except Exception as e:
                    if "stale" in str(e).lower():
                        logging.warning("检测到陈旧元素引用，尝试重新定位邮箱输入框...")
                        email_input = self.wait.until(
                            EC.presence_of_element_located((By.NAME, "email"))
                        )
                        self.human_type(email_input, email)
                    else:
                        raise
                logging.info(f"邮箱填写完成: {email}")
            except Exception as e:
                logging.error(f"填写邮箱失败: {e}")
                raise
            
            # Accept privacy policy
            try:
                logging.info("正在勾选隐私协议...")
                privacy_checkbox = None
                
                # 快速定位：通过文本内容定位复选框
                try:
                    privacy_checkbox = self.driver.find_element(By.XPATH, "//input[contains(@type, 'checkbox')]")
                    logging.info("找到复选框")
                except:
                    logging.warning("未找到复选框")
                
                if privacy_checkbox:
                    if not privacy_checkbox.is_selected():
                        self.human_click(privacy_checkbox, offset_x=random.uniform(-3, 3), offset_y=random.uniform(-3, 3))
                        logging.info("隐私协议已勾选")
                    else:
                        logging.info("隐私协议已勾选，跳过")
                else:
                    logging.warning("未找到隐私协议复选框，尝试继续...")
            except Exception as e:
                logging.error(f"勾选隐私协议失败: {e}")
                logging.warning("尝试继续注册流程...")
            
            # 点击Continue按钮 - 使用重试机制
            logging.info("正在点击Continue按钮...")
            self.human_delay(0.5, 1.0)
            
            # 使用重试机制点击Continue按钮
            if not self._click_continue_with_retry(max_retries=3):
                logging.error("点击Continue按钮失败")
                raise Exception("点击Continue按钮失败")
            
            self.human_delay(2, 3)

            # --- 线性执行前期流程，不再在此时进行“状态检查” ---
            
            # 1. 处理密码设置页
            logging.info("正在等待并处理密码设置...")
            password_deadline = time.time() + 30
            while time.time() < password_deadline:
                if self._check_password_page():
                    logging.info("检测到密码设置页面，开始填写...")
                    if self.handle_password_page(password):
                        logging.info("密码设置成功")
                        time.sleep(2)
                        break
                time.sleep(2)

            # 2. 处理可能出现的 Cloudflare
            if self._is_cloudflare_challenge_page() or self._is_cloudflare_present():
                logging.info("检测到 Cloudflare，正在处理...")
                time.sleep(5) # 给一点缓冲
                self.handle_cloudflare_verification()
                time.sleep(2)

            # 3. 处理邮件验证码
            logging.info("正在等待并处理邮件验证...")
            otp_deadline = time.time() + 60
            otp_submitted = False
            while time.time() < otp_deadline:
                if self._check_email_verification_required():
                    logging.info("检测到邮箱验证页面，获取验证码...")
                    verification_info = self._get_email_verification_code(email, password)
                    if verification_info:
                        if self._handle_email_verification(verification_info):
                            logging.info("验证码已提交")
                            otp_submitted = True
                            break
                    else:
                        logging.error("无法获取验证码")
                        return False
                time.sleep(2)

            if not otp_submitted:
                logging.error("邮件验证流程未触发或处理失败")
                return False

            # --- 核心改动：只有在验证码点击提交后，才进入状态判定循环 ---
            logging.info("验证码提交完成，开始判定最终注册结果...")
            
            max_result_checks = 20
            for i in range(1, max_result_checks + 1):
                logging.info(f"正在判定注册结果 ({i}/{max_result_checks})...")
                diag = self._log_page_diagnostics()
                current_url = diag.get("url", "").lower()

                # 判定 A: 成功跳转 (Profile/Download/Onboarding)
                base_norm = f"{BASE_URL.lower().rstrip('/')}"
                expected_download_account = base_norm + "/account/download"
                expected_download_root = base_norm + "/download"
                normalized_url = (current_url or "").rstrip("/")
                is_success_url = (
                    ("/profile" in current_url)
                    or ("onboarding" in current_url)
                    or ("/account/download" in current_url)
                    or (normalized_url == expected_download_account)
                    or (normalized_url == expected_download_root)
                )
                has_onboarding = any(kw in diag.get("keywords", []) for kw in ["onboarding", "setup", "welcome"])
                
                if is_success_url or (has_onboarding and "/register" not in current_url):
                    logging.info("=" * 50)
                    logging.info(f"注册判定成功！当前位置: {current_url}")
                    if "onboarding" in current_url or has_onboarding:
                        self.handle_onboarding()
                    logging.info(f"账号: {email} | 密码: {password}")
                    logging.info("=" * 50)
                    show_message("注册成功", f"账号：{email}\n密码：{password}", type_="info")
                    return True

                # 判定 B: 仍停留在注册页但出现了错误
                error_msg = self._find_element_by_text("error", "div")
                if error_msg and error_msg.is_displayed():
                    logging.error(f"判定失败：检测到页面错误: {error_msg.text}")
                    return False

                # 判定 C: 补点击机制 (防止按钮点击没反应)
                if "/register" in current_url and i > 5:
                    last_submit_ts = float(getattr(self, "_last_final_submit_ts", 0.0) or 0.0)
                    if last_submit_ts and (time.time() - last_submit_ts) < 60:
                        logging.info("判定中：距离最终提交未满60秒，跳过补点击以避免重复提交（等待后端处理）")
                    else:
                        try:
                            fn_inputs = [e for e in self.driver.find_elements(By.NAME, "firstName") if e.is_displayed()]
                            ln_inputs = [e for e in self.driver.find_elements(By.NAME, "lastName") if e.is_displayed()]
                            email_inputs = [e for e in self.driver.find_elements(By.NAME, "email") if e.is_displayed()]
                            is_basic_info_step = bool(fn_inputs and ln_inputs and email_inputs)
                        except Exception:
                            is_basic_info_step = False

                        if is_basic_info_step:
                            create_acc_btn = self._find_element_by_text("Create account", "button")
                            if create_acc_btn and create_acc_btn.is_enabled():
                                logging.info("判定中：检测到仍处于基本信息页且 'Create account' 可点击，执行补点击...")
                                self.human_click(create_acc_btn)

                time.sleep(3) # 判定间隔
            
            logging.error(f"最终判定超时，最后 URL: {self.driver.current_url}")
            raise RuntimeError(f"注册判定超时。最后 URL: {self.driver.current_url}")
                
        except Exception as e:
            logging.error(f"Registration process error: {e}")
            self._dump_debug_artifacts("exception")
            show_message("错误", f"注册过程出现错误：{str(e)}", type_="error")
            return False
            
        finally:
            if not getattr(self, "_skip_cleanup", False):
                self.cleanup()
