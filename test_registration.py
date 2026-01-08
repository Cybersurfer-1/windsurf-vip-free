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
    
    # CI 环境默认无头，避免阻塞
    is_ci = (os.environ.get("CI") or "").strip().lower() in ["1", "true", "yes"]
    headless_env = (os.environ.get("HEADLESS") or "").strip().lower()
    headless = True if is_ci else (headless_env in ["1", "true", "yes"])

    mode = (os.environ.get("MODE") or "full").strip().lower()
    session_file = (os.environ.get("SESSION_FILE") or "").strip() or os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "artifacts",
        "session.json",
    )

    if mode == "replay":
        bot = RegistrationBot(headless=headless)
        success = bot.replay_final_submit(session_file=session_file)
        if success is True:
            logging.info("测试完成：replay 最终提交成功。")
            return
        logging.error("测试完成：replay 最终提交失败。")
        if not headless:
            _keep_browser_open()
        raise RuntimeError("replay 最终提交失败")

    if mode in ["export", "export_before_submit", "export-session"]:
        os.environ["EXPORT_SESSION_BEFORE_SUBMIT"] = "true"
        os.environ["SESSION_FILE"] = session_file

    bot = RegistrationBot(headless=headless)
    
    try:
        # 运行注册逻辑
        # 不传 email 和 password，触发自动创建 mail.tm 账号逻辑
        success = bot.register()

        if success == "SESSION_EXPORTED":
            logging.info(f"测试完成：已导出会话文件: {session_file}")
            return
        
        if success is True:
            logging.info("测试完成：注册流程成功结束并已跳转。")
            # 成功后可以根据需要决定是否关闭
            # bot.driver.quit() 
        elif success == "EMAIL_EXISTS":
            logging.info("测试完成：邮箱已存在。")
        else:
            logging.error("测试完成：注册流程失败。")
            if not headless:
                _keep_browser_open()
            else:
                raise RuntimeError("注册流程失败")
            
    except Exception as e:
        logging.error(f"测试过程中出现未捕获的异常: {e}")
        import traceback
        traceback.print_exc()
        if not headless:
            _keep_browser_open()
        else:
            raise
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
    try:
        run_test()
    except Exception:
        # CI/headless: 返回非 0 让 GitHub Actions 标记失败
        sys.exit(1)
