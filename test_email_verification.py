"""
测试完整的邮箱验证流程
"""
import sys
import time
import random

sys.path.insert(0, r"c:\Users\Tommy\Desktop\Strix\windsurf-vip-free")

from auto_register import RegistrationBot
from config import REGISTER_URL
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    print("=== 测试完整的邮箱验证流程 ===")
    
    # 测试参数
    test_email = f"windsurf{random.randint(1000, 9999)}@2925.com"
    test_password = "Test123456"
    
    print(f"\n测试邮箱: {test_email}")
    print(f"测试密码: {test_password}")
    
    input("\n按Enter开始测试...")
    
    # 创建注册机器人
    bot = RegistrationBot(headless=False)
    
    try:
        # 执行注册流程
        print("\n开始注册流程...")
        result = bot.register(test_email, test_password)
        
        if result is True:
            print("\n✅ 注册成功！")
            print(f"账号: {test_email}")
            print(f"密码: {test_password}")
        elif result == "EMAIL_EXISTS":
            print("\n⚠️ 邮箱已存在")
        else:
            print("\n❌ 注册失败")
        
    except Exception as e:
        print(f"\n❌ 测试过程出错: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n测试完成")
    input("按Enter退出...")

if __name__ == "__main__":
    main()
