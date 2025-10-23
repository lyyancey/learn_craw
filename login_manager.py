"""
知乎登录管理模块
==============
功能：
1. 使用Selenium自动化浏览器进行手动登录
2. 保存和加载Cookie以维持登录状态
3. 验证登录状态

作者：Learn Crawler
日期：2025-10-23
"""

import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options


class ZhihuLoginManager:
    """
    知乎登录管理类

    该类封装了知乎登录的所有操作，包括：
    - 启动浏览器
    - 手动登录（需要用户输入验证码）
    - 保存/加载Cookie
    - 验证登录状态
    """

    def __init__(self, cookies_file='zhihu_cookies.json'):
        """
        初始化登录管理器

        Args:
            cookies_file (str): Cookie保存文件的路径，默认为'zhihu_cookies.json'
        """
        self.cookies_file = cookies_file  # Cookie文件路径
        self.driver = None  # Selenium WebDriver实例，初始为None

    def setup_driver(self):
        """
        配置并启动Chrome浏览器

        配置项：
        - 禁用自动化控制特征（防止被网站检测）
        - 排除自动化开关
        - 最大化窗口
        """
        # 创建Chrome选项对象
        chrome_options = Options()

        # 禁用Blink特性中的自动化控制标识，使浏览器看起来像正常用户操作
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')

        # 排除启用自动化的开关，避免被检测为自动化程序
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])

        # 禁用"Chrome正受到自动测试软件的控制"提示
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # 如果需要无头模式（不显示浏览器窗口），取消下面这行的注释
        # chrome_options.add_argument('--headless')

        # 创建Chrome WebDriver实例
        self.driver = webdriver.Chrome(options=chrome_options)

        # 最大化浏览器窗口，便于用户操作
        self.driver.maximize_window()

        print("✅ 浏览器已启动")

    def manual_login(self):
        """
        执行手动登录流程

        由于知乎登录需要手机验证码，无法完全自动化，
        因此采用半自动化方式：程序打开登录页面，用户手动完成登录

        Returns:
            bool: 登录是否成功，True表示成功，False表示失败
        """
        print("=" * 50)
        print("步骤1: 开始手动登录知乎")
        print("=" * 50)

        # 如果浏览器未启动，先启动浏览器
        if not self.driver:
            self.setup_driver()

        # 访问知乎登录页面
        self.driver.get('https://www.zhihu.com/signin')

        # 等待页面加载完成
        time.sleep(2)

        # 打印提示信息，指导用户完成登录
        print("\n请在浏览器中完成以下操作：")
        print("1. 选择登录方式（密码登录或短信验证码）")
        print("2. 输入手机号")
        print("3. 输入密码或验证码")
        print("4. 完成人机验证（如果有）")
        print("5. 点击登录按钮")
        print("\n登录成功后，请在这里按回车键继续...")

        # 阻塞等待用户输入（用户登录完成后按回车）
        input()

        # 验证登录是否成功
        return self._verify_login()

    def _verify_login(self):
        """
        验证登录状态（内部方法，使用多种方式验证）

        验证策略：
        1. 检查URL是否离开登录页
        2. 检查页面是否有登录后才有的元素
        3. 检查Cookie中是否有登录凭证
        4. 让用户手动确认

        Returns:
            bool: 是否登录成功
        """
        print("\n正在验证登录状态...")

        # 等待页面完全加载
        time.sleep(3)

        # === 验证方法1: 检查当前URL是否已离开登录页 ===
        current_url = self.driver.current_url
        print(f"当前URL: {current_url}")

        # 如果URL中不包含'signin'，说明已经跳转到其他页面（很可能是首页）
        if 'signin' not in current_url:
            print("\n✅ 登录成功！（已离开登录页面）")
            return True

        # === 验证方法2: 检查页面中是否存在登录后的元素 ===
        try:
            # 定义多个可能的页面元素选择器（登录后才会出现的元素）
            selectors = [
                (By.CLASS_NAME, "AppHeader-inner"),  # 应用头部内部元素
                (By.CSS_SELECTOR, ".AppHeader"),  # 应用头部
                (By.CSS_SELECTOR, "[aria-label='首页']"),  # 首页链接
                (By.XPATH, "//button[contains(@class, 'AppHeader')]"),  # 头部按钮
            ]

            # 遍历所有选择器，尝试查找元素
            for by, selector in selectors:
                try:
                    element = self.driver.find_element(by, selector)
                    if element:
                        print(f"\n✅ 登录成功！（检测到登录后的页面元素）")
                        return True
                except:
                    # 如果找不到该元素，继续尝试下一个
                    continue
        except Exception as e:
            # 忽略所有异常，继续下一个验证方法
            pass

        # === 验证方法3: 检查Cookie中是否有登录标识 ===
        cookies = self.driver.get_cookies()

        # 检查是否存在知乎的登录Cookie（z_c0是知乎的主要登录凭证）
        has_login_cookie = any(cookie['name'] in ['z_c0', 'tgw_l7_route'] for cookie in cookies)

        if has_login_cookie:
            print("\n✅ 登录成功！（检测到登录Cookie）")
            return True

        # === 验证方法4: 让用户手动确认 ===
        # 如果前面的自动验证都失败了，让用户自己判断
        print("\n❌ 自动验证未检测到登录状态，请手动确认：")
        print("1. 是否看到知乎首页？")
        print("2. 是否能看到右上角的用户头像？")
        choice = input("\n如果已经登录成功，请输入 'y' 继续，否则输入 'n' 重试: ").strip().lower()

        if choice == 'y':
            print("\n✅ 手动确认登录成功！")
            return True
        else:
            print("\n❌ 登录失败，请重试")
            return False

    def save_cookies(self):
        """
        保存当前浏览器的Cookies到本地文件

        Cookie可以用于：
        1. 下次直接加载，无需重新登录
        2. 用于requests等库进行API请求

        Returns:
            list: Cookie列表，如果保存失败则返回None
        """
        print("\n" + "=" * 50)
        print("步骤2: 保存登录状态")
        print("=" * 50)

        # 检查浏览器是否已启动
        if not self.driver:
            print("❌ 浏览器未启动，无法保存Cookies")
            return None

        # 从Selenium WebDriver获取当前所有的Cookies
        selenium_cookies = self.driver.get_cookies()

        # 将Cookies保存到JSON文件
        with open(self.cookies_file, 'w', encoding='utf-8') as f:
            # ensure_ascii=False: 支持中文字符
            # indent=2: 格式化输出，便于阅读
            json.dump(selenium_cookies, f, ensure_ascii=False, indent=2)

        print(f"✅ Cookies已保存到 {self.cookies_file}")
        print(f"✅ 共保存 {len(selenium_cookies)} 个Cookie")

        return selenium_cookies

    def load_cookies(self):
        """
        从本地文件加载已保存的Cookies

        用途：
        - 加载后可以直接使用，无需重新登录
        - 适用于Selenium和requests库

        Returns:
            list: Cookie列表，如果文件不存在或格式错误则返回None
        """
        try:
            # 尝试打开并读取Cookie文件
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)

            print(f"✅ 已从 {self.cookies_file} 加载 {len(cookies)} 个Cookie")
            return cookies

        except FileNotFoundError:
            # Cookie文件不存在（可能是第一次使用）
            print(f"⚠️  未找到Cookie文件: {self.cookies_file}")
            return None

        except json.JSONDecodeError:
            # Cookie文件存在但格式不正确
            print(f"⚠️  Cookie文件格式错误: {self.cookies_file}")
            return None

    def get_cookies_dict(self):
        """
        获取Cookie的字典格式（用于requests库）

        Selenium的Cookie是列表格式，而requests.Session需要字典格式
        这个方法进行格式转换：[{name: 'a', value: '1'}] -> {'a': '1'}

        Returns:
            dict: Cookie字典，key为cookie名称，value为cookie值
        """
        # 加载Cookie列表
        cookies = self.load_cookies()
        if not cookies:
            return {}

        # 转换为字典格式：{name: value}
        return {cookie['name']: cookie['value'] for cookie in cookies}

    def close(self):
        """
        关闭浏览器并释放资源

        注意：调用此方法后，driver将被设置为None，
        如需再次使用需要重新调用setup_driver()
        """
        if self.driver:
            # 退出浏览器，关闭所有窗口
            self.driver.quit()

            # 将driver设置为None，表示已关闭
            self.driver = None

            print("✅ 浏览器已关闭")


# =============================================================================
# 演示代码：如何使用ZhihuLoginManager类
# =============================================================================

def demo():
    """演示如何使用ZhihuLoginManager类"""
    print("""
    🎓 知乎登录模块使用示例
    ======================
    """)

    # 创建登录管理器实例
    login_manager = ZhihuLoginManager(cookies_file='zhihu_cookies.json')

    try:
        # 尝试加载已保存的cookies
        cookies = login_manager.load_cookies()

        if cookies:
            print("\n已找到保存的Cookie，跳过登录")
        else:
            print("\n未找到Cookie，需要手动登录")

            # 执行手动登录
            if login_manager.manual_login():
                # 登录成功，保存cookies
                login_manager.save_cookies()
            else:
                print("登录失败！")
                return

        print("\n✅ 登录模块演示完成！")

    finally:
        # 确保浏览器被关闭
        input("\n按回车键关闭浏览器...")
        login_manager.close()


if __name__ == '__main__':
    # 运行演示
    demo()

