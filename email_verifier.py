"""
邮箱验证码获取模块
使用Selenium自动化访问邮箱网页版获取验证码
"""
import time
import re
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from config import CHROME_EXECUTABLE, CHROME_DRIVER
import undetected_chromedriver as uc


class EmailVerifier:
    """邮箱验证码获取器"""
    
    def __init__(self, email, password):
        """
        初始化邮箱验证器
        
        Args:
            email: 邮箱地址
            password: 邮箱密码
        """
        self.email = email
        self.password = password
        self.driver = None
        self.wait = None
        self.logger = logging.getLogger(__name__)
    
    def setup_driver(self):
        """设置浏览器驱动"""
        try:
            self.logger.info("初始化邮箱验证浏览器...")
            
            options = uc.ChromeOptions()
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            
            self.driver = uc.Chrome(
                options=options,
                version_main=None,
                user_data_dir=None
            )
            
            self.wait = WebDriverWait(self.driver, 20)
            self.logger.info("邮箱验证浏览器初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"浏览器初始化失败: {e}")
            return False
    
    def login_2925_email(self):
        """
        登录2925邮箱
        
        Returns:
            bool: 登录是否成功
        """
        try:
            self.logger.info(f"开始登录2925邮箱: {self.email}")
            
            self.driver.get("https://mail.2925.com/")
            time.sleep(3)
            
            self.logger.info("等待邮箱登录页面加载...")
            
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    self.logger.info(f"尝试登录（第{attempt + 1}次）...")
                    
                    time.sleep(2)
                    
                    email_input = self.wait.until(
                        EC.presence_of_element_located((By.NAME, "email"))
                    )
                    email_input.clear()
                    self._human_type(email_input, self.email)
                    self.logger.info("邮箱输入完成")
                    
                    time.sleep(1)
                    
                    password_input = self.driver.find_element(By.NAME, "password")
                    password_input.clear()
                    self._human_type(password_input, self.password)
                    self.logger.info("密码输入完成")
                    
                    time.sleep(1)
                    
                    login_btn = self.driver.find_element(By.XPATH, "//button[contains(text(), '登录') or contains(text(), 'Login') or @type='submit']")
                    self._human_click(login_btn)
                    self.logger.info("点击登录按钮")
                    
                    time.sleep(5)
                    
                    current_url = self.driver.current_url
                    self.logger.info(f"登录后URL: {current_url}")
                    
                    if "mail.2925.com" in current_url and "login" not in current_url.lower():
                        self.logger.info("✅ 2925邮箱登录成功")
                        return True
                    else:
                        self.logger.warning(f"登录可能失败，当前URL: {current_url}")
                        if attempt < max_retries - 1:
                            time.sleep(3)
                            continue
                        
                        page_source = self.driver.page_source.lower()
                        if "inbox" in page_source or "收件箱" in page_source:
                            self.logger.info("✅ 2925邮箱登录成功（通过页面内容判断）")
                            return True
                        
                except Exception as e:
                    self.logger.error(f"登录尝试失败: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(3)
                        continue
            
            self.logger.error("2925邮箱登录失败")
            return False
            
        except Exception as e:
            self.logger.error(f"登录过程出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_verification_code(self, timeout=120, sender_filter=None):
        """
        获取验证码邮件
        
        Args:
            timeout: 等待超时时间（秒）
            sender_filter: 发件人过滤（可选）
        
        Returns:
            dict: 包含验证码和验证链接的字典，或None
        """
        try:
            self.logger.info("开始监听验证码邮件...")
            self.logger.info(f"等待超时: {timeout}秒")
            
            start_time = time.time()
            checked_emails = set()
            
            while time.time() - start_time < timeout:
                try:
                    self.logger.info("刷新收件箱...")
                    self.driver.refresh()
                    time.sleep(3)
                    
                    email_list = self._get_email_list()
                    
                    if not email_list:
                        self.logger.warning("未找到邮件列表")
                        time.sleep(5)
                        continue
                    
                    for email_item in email_list:
                        try:
                            email_id = email_item.get('id')
                            if email_id in checked_emails:
                                continue
                            
                            sender = email_item.get('sender', '')
                            subject = email_item.get('subject', '')
                            
                            self.logger.info(f"检查邮件: 发件人={sender}, 主题={subject}")
                            
                            if sender_filter and sender_filter.lower() not in sender.lower():
                                self.logger.info(f"跳过邮件（发件人不匹配）")
                                checked_emails.add(email_id)
                                continue
                            
                            verification_info = self._extract_verification_info(email_item)
                            
                            if verification_info:
                                self.logger.info("✅ 找到验证码邮件")
                                return verification_info
                            
                            checked_emails.add(email_id)
                            
                        except Exception as e:
                            self.logger.error(f"处理邮件项失败: {e}")
                            continue
                    
                    time.sleep(5)
                    
                except Exception as e:
                    self.logger.error(f"监听邮件失败: {e}")
                    time.sleep(5)
            
            self.logger.error(f"等待{timeout}秒后未找到验证码邮件")
            return None
            
        except Exception as e:
            self.logger.error(f"获取验证码失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _get_email_list(self):
        """获取邮件列表"""
        try:
            email_list = []
            
            time.sleep(2)
            
            email_items = self.driver.find_elements(By.CSS_SELECTOR, "[class*='email'], [class*='mail'], [class*='message'], tr[class*='mail'], div[class*='mail-item']")
            
            self.logger.info(f"找到 {len(email_items)} 个可能的邮件元素")
            
            for i, item in enumerate(email_items[:20]):
                try:
                    if not item.is_displayed():
                        continue
                    
                    email_id = f"email_{i}_{int(time.time())}"
                    
                    sender = ""
                    subject = ""
                    
                    try:
                        sender_elem = item.find_element(By.CSS_SELECTOR, "[class*='sender'], [class*='from'], td:nth-child(2)")
                        sender = sender_elem.text.strip()
                    except:
                        pass
                    
                    try:
                        subject_elem = item.find_element(By.CSS_SELECTOR, "[class*='subject'], [class*='title'], td:nth-child(3), a")
                        subject = subject_elem.text.strip()
                    except:
                        pass
                    
                    if sender or subject:
                        email_list.append({
                            'id': email_id,
                            'element': item,
                            'sender': sender,
                            'subject': subject
                        })
                        
                except Exception as e:
                    continue
            
            return email_list
            
        except Exception as e:
            self.logger.error(f"获取邮件列表失败: {e}")
            return []
    
    def _extract_verification_info(self, email_item):
        """从邮件中提取验证信息"""
        try:
            email_element = email_item['element']
            
            self.logger.info("点击邮件查看详情...")
            self._human_click(email_element)
            time.sleep(3)
            
            page_source = self.driver.page_source
            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            
            verification_code = None
            verification_link = None
            
            code_patterns = [
                r'\b\d{4,8}\b',
                r'verification code[:\s]*(\d{4,8})',
                r'验证码[:\s]*(\d{4,8})',
                r'code[:\s]*(\d{4,8})',
                r'pin[:\s]*(\d{4,8})'
            ]
            
            for pattern in code_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                if matches:
                    verification_code = matches[0]
                    self.logger.info(f"找到验证码: {verification_code}")
                    break
            
            link_patterns = [
                r'https?://[^\s<>"\']+(?:verify|confirm|activate|auth)[^\s<>"\']*',
                r'https?://windsurf\.com[^\s<>"\']*',
                r'href=["\']([^"\']+)["\']'
            ]
            
            for pattern in link_patterns:
                matches = re.findall(pattern, page_source, re.IGNORECASE)
                for match in matches:
                    if 'windsurf' in match.lower() or 'verify' in match.lower():
                        verification_link = match
                        self.logger.info(f"找到验证链接: {verification_link}")
                        break
                if verification_link:
                    break
            
            if verification_code or verification_link:
                result = {
                    'code': verification_code,
                    'link': verification_link,
                    'sender': email_item.get('sender', ''),
                    'subject': email_item.get('subject', '')
                }
                
                return result
            
            self.logger.info("邮件中未找到验证码或验证链接")
            
            try:
                back_btn = self.driver.find_element(By.XPATH, "//button[contains(text(), '返回') or contains(text(), 'Back') or contains(@class, 'back')]")
                self._human_click(back_btn)
                time.sleep(2)
            except:
                self.driver.back()
                time.sleep(2)
            
            return None
            
        except Exception as e:
            self.logger.error(f"提取验证信息失败: {e}")
            return None
    
    def _human_type(self, element, text):
        """模拟人类打字"""
        for char in text:
            element.send_keys(char)
            time.sleep(0.05 + 0.1 * (hash(char) % 3) / 3)
    
    def _human_click(self, element):
        """模拟人类点击"""
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.3)
            self.driver.execute_script("arguments[0].click();", element)
        except:
            element.click()
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("邮箱验证浏览器已关闭")
            except:
                pass


def get_verification_code(email, password, timeout=120, sender_filter=None):
    """
    获取邮箱验证码（便捷函数）
    
    Args:
        email: 邮箱地址
        password: 邮箱密码
        timeout: 等待超时时间（秒）
        sender_filter: 发件人过滤（可选）
    
    Returns:
        dict: 包含验证码和验证链接的字典，或None
    """
    verifier = EmailVerifier(email, password)
    
    try:
        if verifier.setup_driver():
            if verifier.login_2925_email():
                return verifier.get_verification_code(timeout, sender_filter)
        return None
    finally:
        verifier.close()
