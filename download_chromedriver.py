import os
import re
import subprocess
import requests
import zipfile
import shutil

def get_chrome_version():
    """获取Chrome浏览器版本"""
    # 常见的Chrome安装路径
    possible_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    
    for chrome_path in possible_paths:
        if os.path.exists(chrome_path):
            try:
                # 使用命令行获取Chrome版本，增加超时时间
                result = subprocess.run(
                    [chrome_path, '--version'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                version_str = result.stdout.strip()
                # 提取主版本号
                match = re.search(r'(\d+)\.(\d+)\.(\d+)\.(\d+)', version_str)
                if match:
                    major = match.group(1)
                    minor = match.group(2)
                    build = match.group(3)
                    patch = match.group(4)
                    print(f"检测到Chrome版本: {major}.{minor}.{build}.{patch}")
                    return f"{major}.{minor}.{build}.{patch}", f"{major}.{minor}.{build}"
            except subprocess.TimeoutExpired:
                print(f"Chrome版本检测超时，请手动输入版本")
                return None, None
            except Exception as e:
                print(f"无法获取Chrome版本: {e}")
    
    return None, None

def get_chromedriver_version_for_chrome(chrome_major_version):
    """根据Chrome主版本号获取对应的ChromeDriver版本"""
    # Chrome版本到ChromeDriver版本的映射
    version_map = {
        "143": "143.0.6035.90",
        "142": "142.0.6035.90",
        "141": "141.0.6035.90",
        "140": "140.0.6035.90",
        "139": "139.0.6035.90",
        "138": "138.0.6035.90",
        "137": "137.0.6035.90",
        "136": "136.0.6035.90",
        "135": "135.0.6035.90",
        "134": "134.0.6035.90",
        "133": "133.0.6035.90",
        "132": "132.0.6035.90",
        "131": "131.0.6035.90",
        "130": "130.0.6035.90",
        "129": "129.0.6035.90",
        "128": "128.0.6035.90",
        "127": "127.0.6035.90",
        "126": "126.0.6035.90",
        "125": "125.0.6035.90",
        "124": "124.0.6035.90",
        "123": "123.0.6035.90",
        "122": "122.0.6035.90",
        "121": "121.0.6035.90",
        "120": "120.0.6035.90",
        "119": "119.0.6035.90",
        "118": "118.0.6035.90",
        "117": "117.0.6035.90",
        "116": "116.0.6035.90",
        "115": "115.0.6035.90",
        "114": "114.0.6035.90",
        "113": "113.0.5672.63",
        "112": "112.0.5615.49",
        "111": "111.0.5563.64",
        "110": "110.0.5481.77",
        "109": "109.0.5414.74",
        "108": "108.0.5359.71",
        "107": "107.0.5304.62",
        "106": "106.0.5249.61",
        "105": "105.0.5195.52",
        "104": "104.0.5112.79",
        "103": "103.0.5060.53",
        "102": "102.0.5005.61",
        "101": "101.0.4951.41",
        "100": "100.0.4896.60",
    }
    
    return version_map.get(chrome_major_version)

def download_chromedriver(version):
    """下载指定版本的ChromeDriver"""
    print(f"\n正在下载ChromeDriver {version}...")
    
    # 尝试使用新的Chrome for Testing API
    new_url = f"https://storage.googleapis.com/chrome-for-testing-public/{version}/win64/chromedriver-win64.zip"
    print(f"尝试新API下载地址: {new_url}")
    
    try:
        response = requests.get(new_url, stream=True, timeout=60)
        response.raise_for_status()
        print(f"新API下载成功！")
        return save_and_extract_chromedriver(response)
    except Exception as e:
        print(f"新API下载失败: {e}")
        print("尝试使用淘宝镜像...")
    
    # 使用淘宝镜像作为备选
    version_url = f"https://registry.npmmirror.com/-/binary/chromedriver/{version}/chromedriver_win64.zip"
    print(f"淘宝镜像下载地址: {version_url}")
    
    try:
        response = requests.get(version_url, stream=True, timeout=60)
        response.raise_for_status()
        print(f"淘宝镜像下载成功！")
        return save_and_extract_chromedriver(response)
    except Exception as e:
        print(f"淘宝镜像下载失败: {e}")
        return False

def save_and_extract_chromedriver(response):
    """保存并解压ChromeDriver"""
    try:
        # 保存到临时文件
        temp_zip = "chromedriver_temp.zip"
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(temp_zip, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\r下载进度: {percent:.1f}%", end='')
        
        print("\n下载完成，正在解压...")
        
        # 创建chrome目录
        os.makedirs("chrome", exist_ok=True)
        
        # 解压文件
        with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
            zip_ref.extractall("chrome")
        
        # 查找解压后的chromedriver.exe
        for root, dirs, files in os.walk("chrome"):
            for file in files:
                if file == "chromedriver.exe":
                    src = os.path.join(root, file)
                    dst = "chrome/chromedriver.exe"
                    
                    if src != dst:
                        shutil.copy2(src, dst)
                        print(f"ChromeDriver已安装到: {dst}")
                    
                    # 清理临时文件
                    os.remove(temp_zip)
                    
                    # 删除解压的临时目录
                    for item in os.listdir("chrome"):
                        item_path = os.path.join("chrome", item)
                        if os.path.isdir(item_path) and (item.startswith("chromedriver-") or item.startswith("win64")):
                            try:
                                shutil.rmtree(item_path)
                            except:
                                pass
                    
                    return True
        
        print("解压后未找到chromedriver.exe")
        return False
        
    except Exception as e:
        print(f"\n解压失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("ChromeDriver自动下载工具")
    print("=" * 50)
    
    # 获取Chrome版本
    chrome_version, chrome_short_version = get_chrome_version()
    
    if not chrome_version:
        print("\n无法自动检测Chrome浏览器版本")
        print("请手动输入Chrome版本号（例如：143.0.7499.170）")
        user_input = input("Chrome版本号: ").strip()
        if user_input:
            match = re.search(r'(\d+)\.(\d+)\.(\d+)\.(\d+)', user_input)
            if match:
                chrome_version = user_input
                print(f"使用Chrome版本: {chrome_version}")
            else:
                print("✗ 版本号格式错误")
                input("\n按回车键退出...")
                exit(1)
        else:
            print("✗ 未输入版本号")
            input("\n按回车键退出...")
            exit(1)
    
    # 获取主版本号
    chrome_major = chrome_version.split('.')[0]
    print(f"Chrome主版本号: {chrome_major}")
    
    # 获取对应的ChromeDriver版本
    chromedriver_version = get_chromedriver_version_for_chrome(chrome_major)
    
    if not chromedriver_version:
        print(f"\n✗ 找不到与Chrome {chrome_major}版本对应的ChromeDriver")
        input("\n按回车键退出...")
        exit(1)
    
    print(f"对应的ChromeDriver版本: {chromedriver_version}")
    
    # 下载ChromeDriver
    if download_chromedriver(chromedriver_version):
        print("\n" + "=" * 50)
        print("✓ ChromeDriver下载成功！")
        print("=" * 50)
        print(f"\nChrome版本: {chrome_version}")
        print(f"ChromeDriver版本: {chromedriver_version}")
        print("\n现在可以运行以下命令启动程序:")
        print("  python main.py")
    else:
        print("\n" + "=" * 50)
        print("✗ ChromeDriver下载失败")
        print("=" * 50)
        print("\n请手动下载:")
        print(f"1. 访问: https://googlechromelabs.github.io/chrome-for-testing/")
        print(f"2. 查找版本 {chromedriver_version}")
        print(f"3. 下载 win64/chromedriver-win64.zip")
        print("4. 解压后，将 chromedriver.exe 放到 chrome 文件夹中")
    
    input("\n按回车键退出...")
