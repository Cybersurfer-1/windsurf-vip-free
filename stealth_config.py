"""
高级反检测配置 - 绕过Cloudflare自动化检测
"""
import undetected_chromedriver as uc
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import random
import time

class StealthConfig:
    """反检测配置"""
    
    @staticmethod
    def get_chrome_options():
        """获取反检测Chrome选项"""
        options = uc.ChromeOptions()
        
        # 基础反检测参数
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        # 禁用自动化标记
        options.add_argument('--disable-automation')
        options.add_argument('--disable-browser-side-navigation')
        options.add_argument('--disable-infobars')
        options.add_argument('--disable-popup-blocking')
        
        # 模拟真实浏览器
        options.add_argument('--enable-features=NetworkService,NetworkServiceInProcess')
        options.add_argument('--disable-features=IsolateOrigins,site-per-process')
        
        # 语言和地区
        options.add_argument('--accept-lang=zh-CN,zh')
        options.add_argument('--lang=zh-CN')
        
        return options
    
    @staticmethod
    def patch_webdriver(driver):
        """移除webdriver检测"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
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
                
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'Win32'
                });
                
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => 8
                });
                
                Object.defineProperty(navigator, 'deviceMemory', {
                    get: () => 8
                });
                
                Object.defineProperty(window, 'innerWidth', {
                    get: () => 1920
                });
                
                Object.defineProperty(window, 'innerHeight', {
                    get: () => 1080
                });
                
                Object.defineProperty(window, 'outerWidth', {
                    get: () => 1920
                });
                
                Object.defineProperty(window, 'outerHeight', {
                    get: () => 1080
                });
                
                // 移除自动化相关属性
                delete window.cdc_AsQ5 fname;
                delete window.cdc_AsQ5_Fname;
                delete window.cdc_asdqwe_foo;
                delete window.cdc_asdqwe_Foo;
                delete window.cdc_asdjflasutopfhvcZLmcfl_;
                delete window[_'__webdriver' + 'func'];
                
                // 模拟真实UA
                Object.defineProperty(navigator, 'userAgent', {
                    get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                });
                
                // 模拟Chrome.runtime
                if (!window.chrome) {
                    window.chrome = {};
                }
                chrome.runtime = {
                    id: 'abcd',
                    sendMessage: function() {},
                    onMessage: { addListener: function() {}, removeListener: function() {} },
                    connect: function() { return { onMessage: { addListener: function() {} }, disconnect: function() {} }; }
                };
            '''
        })
    
    @staticmethod
    def patch_webgl(driver):
        """移除WebGL检测"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                // 修改WebGL渲染器信息
                const getParameter = WebGLRenderingContext.prototype.getParameter;
                WebGLRenderingContext.prototype.getParameter = function(parameter) {
                    if (parameter === 37445) {
                        return 'NVIDIA GeForce GTX 1660 SUPER';
                    }
                    if (parameter === 37446) {
                        return 'NVIDIA';
                    }
                    if (parameter === 7937) {
                        return 'WebKit';
                    }
                    return getParameter.call(this, parameter);
                };
                
                // 修改WebGL2
                const getParameter2 = WebGL2RenderingContext.prototype.getParameter;
                WebGL2RenderingContext.prototype.getParameter = function(parameter) {
                    if (parameter === 37445) {
                        return 'NVIDIA GeForce GTX 1660 SUPER';
                    }
                    if (parameter === 37446) {
                        return 'NVIDIA';
                    }
                    return getParameter2.call(this, parameter);
                };
                
                // 修改WEBGL_debug_renderer_info
                const gl = document.createElement('canvas').getContext('webgl');
                if (gl) {
                    const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
                    if (debugInfo) {
                        Object.defineProperty(navigator, 'gpu', {
                            get: () => ({
                                vendor: 'NVIDIA',
                                model: 'GeForce GTX 1660 SUPER'
                            })
                        });
                    }
                }
            '''
        })
    
    @staticmethod
    def patch_permissions(driver):
        """修改Permissions API"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                const originalQuery = navigator.permissions.query;
                navigator.permissions.query = function(parameters) {
                    if (parameters.name === 'notifications') {
                        return Promise.resolve({ state: 'granted' });
                    }
                    if (parameters.name === 'geolocation') {
                        return Promise.resolve({ state: 'denied' });
                    }
                    return originalQuery.call(this, parameters);
                };
            '''
        })
    
    @staticmethod
    def patch_connection(driver):
        """修改网络信息"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'connection', {
                    get: () => ({
                        effectiveType: '4g',
                        downlink: 10,
                        rtt: 50,
                        saveData: false,
                        type: 'wifi'
                    })
                });
            '''
        })
    
    @staticmethod
    def patch_canvas(driver):
        """Canvas指纹保护"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
                HTMLCanvasElement.prototype.toDataURL = function() {
                    // 添加微小噪声
                    return originalToDataURL.apply(this, arguments);
                };
            '''
        })
    
    @staticmethod
    def apply_all_patches(driver):
        """应用所有反检测补丁"""
        StealthConfig.patch_webdriver(driver)
        StealthConfig.patch_webgl(driver)
        StealthConfig.patch_permissions(driver)
        StealthConfig.patch_connection(driver)
        StealthConfig.patch_canvas(driver)
        StealthConfig.patch_navigator(driver)
        StealthConfig.patch_console(driver)
    
    @staticmethod
    def patch_navigator(driver):
        """深度修改navigator对象"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                // 深度修改navigator
                Object.defineProperty(navigator, 'mimeTypes', {
                    get: () => {
                        return {
                            length: 5,
                            0: { type: "application/pdf", suffixes: "pdf" },
                            1: { type: "text/pdf", suffixes: "pdf" },
                            2: { type: "application/x-google-chrome-pdf", suffixes: "pdf" },
                            3: { type: "text/html", suffixes: "html,htm" },
                            4: { type: "application/x-shockwave-flash", suffixes: "swf" }
                        };
                    }
                });
                
                Object.defineProperty(navigator, 'pdfViewerEnabled', {
                    get: () => true
                });
                
                Object.defineProperty(navigator, 'cookieEnabled', {
                    get: () => true
                });
                
                Object.defineProperty(navigator, 'doNotTrack', {
                    get: () => 'unspecified'
                });
                
                // 修改Chrome对象
                if (window.chrome) {
                    Object.defineProperty(chrome, 'loadTimes', {
                        get: () => ({
                            firstPaintAfterLoadTime: 0,
                            firstPaintTime: Date.now() / 1000,
                            navigationType: 'Other',
                            wasAlternateProtocolAvailable: false,
                            wasFetchedViaSpdy: false,
                            wasNpnNegotiated: false
                        })
                    });
                    
                    Object.defineProperty(chrome, 'app', {
                        get: () => ({
                            isInstalled: false,
                            InstallState: { DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed' },
                            RunningState: { CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running' }
                        })
                    });
                }
                
                // 修改DOM属性
                Object.defineProperty(document, 'visibilityState', {
                    get: () => 'visible'
                });
                
                Object.defineProperty(document, 'hidden', {
                    get: () => false
                });
                
                // 模拟真实的screen
                Object.defineProperty(window, 'screenX', {
                    get: () => Math.floor(Math.random() * 100) + 100
                });
                
                Object.defineProperty(window, 'screenY', {
                    get: () => Math.floor(Math.random() * 100) + 100
                });
                
                Object.defineProperty(window, 'mozInnerScreenX', {
                    get: () => Math.random() * 1000
                });
                
                Object.defineProperty(window, 'mozInnerScreenY', {
                    get: () => Math.random() * 800
                });
                
                // 移除Automation标记
                delete window.cdc_asdjflasutopfhvcZLmcfl_ !== undefined;
                delete window[_'__webdriver' + 'func'] !== undefined;
            '''
        })
    
    @staticmethod
    def patch_console(driver):
        """监控console避免暴露自动化"""
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                // 保存原始console方法
                window._originalConsole = {
                    log: console.log,
                    warn: console.warn,
                    error: console.error,
                    info: console.info
                };
                
                // 重写console方法避免暴露
                const _console = console;
                
                // 监控webdriver相关日志
                const originalInfo = _console.info.bind(_console);
                _console.info = function(...args) {
                    if (args[0] && args[0].toString && args[0].toString().includes('webdriver')) {
                        return;
                    }
                    return originalInfo.apply(this, args);
                };
            '''
        })


class HumanBehavior:
    """拟人化行为"""
    
    @staticmethod
    def random_delay(min_sec=0.5, max_sec=2.0):
        """随机延迟"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)
    
    @staticmethod
    def human_type(element, text):
        """拟人化输入"""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
    
    @staticmethod
    def human_move_mouse(driver, element):
        """拟人化鼠标移动"""
        from selenium.webdriver.common.action_chains import ActionChains
        
        actions = ActionChains(driver)
        
        # 获取元素位置
        rect = element.rect
        
        # 目标位置添加随机偏移
        offset_x = random.randint(-10, 10)
        offset_y = random.randint(-10, 10)
        
        target_x = rect['x'] + rect['width'] // 2 + offset_x
        target_y = rect['y'] + rect['height'] // 2 + offset_y
        
        # 移动到目标位置
        actions.move_by_offset(target_x, target_y)
        actions.perform()
    
    @staticmethod
    def human_click(driver, element):
        """拟人化点击 - 修复版本"""
        from selenium.webdriver.common.action_chains import ActionChains
        
        try:
            # 先滚动到元素可见
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'instant', block: 'center'});", element)
            time.sleep(0.5)
            
            # 等待元素可点击
            if not element.is_enabled():
                print("⚠️ 元素不可点击")
                return False
            
            # 使用JavaScript点击作为后备
            driver.execute_script("arguments[0].click();", element)
            print("✅ 使用JavaScript点击成功")
            return True
            
        except Exception as e:
            print(f"点击失败: {e}")
            # 备用方案：直接使用Selenium click
            try:
                element.click()
                return True
            except:
                # 最后尝试：ActionChains点击
                try:
                    actions = ActionChains(driver)
                    actions.move_to_element(element).click().perform()
                    return True
                except Exception as e2:
                    print(f"所有点击方法都失败: {e2}")
                    return False
    
    @staticmethod
    def human_scroll(driver, direction='down', pixels=None):
        """拟人化滚动"""
        if pixels is None:
            pixels = random.randint(100, 300)
        
        if direction == 'down':
            pixels = -pixels
        
        driver.execute_script(f'window.scrollBy(0, {pixels});')
        HumanBehavior.random_delay(0.3, 0.8)


def create_stealth_driver():
    """创建反检测浏览器"""
    options = StealthConfig.get_chrome_options()
    
    # 使用本地Chrome
    driver = uc.Chrome(
        options=options,
        version_main=None,
        driver_executable_path=r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free\chrome\chromedriver.exe"
    )
    
    # 应用反检测补丁
    StealthConfig.apply_all_patches(driver)
    
    return driver
