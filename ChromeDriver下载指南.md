# ChromeDriver下载指南

由于国内网络环境限制，自动下载可能失败。请按照以下步骤手动下载ChromeDriver：

## 方法一：使用国内镜像下载（推荐）

1. **访问淘宝镜像**
   - 打开浏览器访问：https://registry.npmmirror.com/-/binary/chromedriver/
   - 找到版本号以 **143** 开头的目录（如果没有，选择最新的版本）
   - 进入该目录
   - 下载 `chromedriver-win64.zip` 文件

2. **解压文件**
   - 解压下载的zip文件
   - 找到 `chromedriver.exe` 文件

3. **放置文件**
   - 将 `chromedriver.exe` 复制到项目的 `chrome` 文件夹中
   - 路径：`C:\Users\Tommy\Desktop\Strix\windsurf-vip-free\chrome\chromedriver.exe`

## 方法二：使用第三方下载站

1. **访问下载站**
   - 访问：https://chromedownloads.net/
   - 或：https://www.ghxi.com/chrome.html

2. **下载ChromeDriver**
   - 找到与你Chrome版本匹配的ChromeDriver
   - 你的Chrome版本：**143.0.7499.170**
   - 下载Windows 64位版本

3. **解压并放置**
   - 解压下载的文件
   - 将 `chromedriver.exe` 复制到 `chrome` 文件夹

## 方法三：使用Edge浏览器（替代方案）

如果ChromeDriver下载困难，可以修改代码使用Edge浏览器：

1. 安装Microsoft Edge浏览器（Windows自带）
2. 修改 `auto_register.py` 中的代码，将Chrome改为Edge

## 验证安装

完成下载后，运行以下命令验证：

```bash
cd c:\Users\Tommy\Desktop\Strix\windsurf-vip-free
dir chrome\chromedriver.exe
```

如果看到文件存在，说明安装成功！

## 运行程序

安装完成后，运行：

```bash
python main.py
```

## 常见问题

**Q: 找不到143版本的ChromeDriver怎么办？**
A: 可以使用最新版本的ChromeDriver，通常向下兼容

**Q: 下载后仍然报错？**
A: 检查ChromeDriver版本是否与Chrome浏览器版本匹配，在Chrome地址栏输入 `chrome://version/` 查看版本

**Q: 如何查看Chrome版本？**
A: 在Chrome浏览器地址栏输入 `chrome://version/` 即可查看
