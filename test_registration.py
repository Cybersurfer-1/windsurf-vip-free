import logging
import sys
import os

# 配置日志输出到控制台
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# 模拟 utils.show_message 避免弹窗阻塞
import utils
def mock_show_message(title, message, type_="info"):
    logging.info(f"【弹窗模拟】{title}: {message} ({type_})")

utils.show_message = mock_show_message

from auto_register import RegistrationBot

def run_test():
    logging.info("开始自动化注册流程测试...")
    
    # 初始化机器人，不使用无头模式以便观察
    bot = RegistrationBot(headless=False)
    
    try:
        # 运行注册逻辑
        # 不传 email 和 password，触发自动创建 mail.tm 账号逻辑
        success = bot.register()
        
        if success is True:
            logging.info("测试完成：注册流程成功结束并已跳转。")
            # 成功后可以根据需要决定是否关闭
            # bot.driver.quit() 
        elif success == "EMAIL_EXISTS":
            logging.info("测试完成：邮箱已存在。")
        else:
            logging.error("测试完成：注册流程失败。")
            _keep_browser_open()
            
    except Exception as e:
        logging.error(f"测试过程中出现未捕获的异常: {e}")
        import traceback
        traceback.print_exc()
        _keep_browser_open()
    finally:
        logging.info("测试脚本执行完毕。")

def _keep_browser_open():
    """保持浏览器开启，防止脚本退出"""
    logging.info("=" * 50)
    logging.info("由于未达到预期目标页面，浏览器将保持开启状态供检查。")
    logging.info("按 Ctrl+C 或在终端输入 exit 结束脚本...")
    logging.info("=" * 50)
    try:
        while True:
            import time
            time.sleep(10)
    except KeyboardInterrupt:
        logging.info("用户终止，脚本退出。")

if __name__ == "__main__":
    run_test()
