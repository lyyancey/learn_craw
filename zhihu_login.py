"""
知乎登录模块
提供手动登录和Cookie管理功能
"""

import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options


class ZhihuLogin:
    """知乎登录管理类"""

    def __init__(self, cookies_file='zhihu_cookies.json'):
        """
        初始化登录管理器

        Args:
            cookies_file: Cookie保存文件路径
        """
        self.cookies_file = cookies_file
        self.driver = None

    def setup_driver(self):
        """配置浏览器驱动"""
        chrome_options = Options()
        # chrome_options.add_argument('--headless')  # 无头模式，取消注释则不显示浏览器
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.maximize_window()
        print("✅ 浏览器已启动")

    def manual_login(self):
        """
        手动登录知乎（需要用户输入验证码）

        Returns:
            bool: 登录是否成功
        """
        print("=" * 50)
        print("步骤1: 开始手动登录知乎")
        print("=" * 50)

        if not self.driver:
            self.setup_driver()

        # 打开知乎登录页
        self.driver.get('https://www.zhihu.com/signin')
        time.sleep(2)

        print("\n请在浏览器中完成以下操作：")
        print("1. 选择登录方式（密码登录或短信验证码）")
        print("2. 输入手机号")
        print("3. 输入密码或验证码")
        print("4. 完成人机验证（如果有）")
        print("5. 点击登录按钮")
        print("\n登录成功后，请在这里按回车键继续...")

        # 等待用户手动登录
        input()

        # 验证登录状态
        return self._verify_login()

    def _verify_login(self):
        """
        验证登录状态（内部方法）

        Returns:
            bool: 是否登录成功
        """
        print("\n正在验证登录状态...")
        time.sleep(3)  # 给页面一些时间加载

        # 方法1: 检查当前URL是否已经离开登录页
        current_url = self.driver.current_url
        print(f"当前URL: {current_url}")

        if 'signin' not in current_url:
            print("\n✅ 登录成功！（已离开登录页面）")
            return True

        # 方法2: 尝试检查页面中是否存在登录后的元素
        try:
            # 尝试多个可能的选择器
            selectors = [
                (By.CLASS_NAME, "AppHeader-inner"),
                (By.CSS_SELECTOR, ".AppHeader"),
                (By.CSS_SELECTOR, "[aria-label='首页']"),
                (By.XPATH, "//button[contains(@class, 'AppHeader')]"),
            ]

            for by, selector in selectors:
                try:
                    element = self.driver.find_element(by, selector)
                    if element:
                        print(f"\n✅ 登录成功！（检测到登录后的页面元素）")
                        return True
                except:
                    continue
        except Exception as e:
            pass

        # 方法3: 检查Cookies中是否有登录标识
        cookies = self.driver.get_cookies()
        has_login_cookie = any(cookie['name'] in ['z_c0', 'tgw_l7_route'] for cookie in cookies)

        if has_login_cookie:
            print("\n✅ 登录成功！（检测到登录Cookie）")
            return True

        # 方法4: 手动确认
        print("\n❌ 未检测到登录状态，请确认：")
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
        保存登录后的Cookies到文件

        Returns:
            list: Cookie列表
        """
        print("\n" + "=" * 50)
        print("步骤2: 保存登录状态")
        print("=" * 50)

        if not self.driver:
            print("❌ 浏览器未启动，无法保存Cookies")
            return None

        # 获取Selenium的cookies
        selenium_cookies = self.driver.get_cookies()

        # 保存到文件
        with open(self.cookies_file, 'w', encoding='utf-8') as f:
            json.dump(selenium_cookies, f, ensure_ascii=False, indent=2)

        print(f"✅ Cookies已保存到 {self.cookies_file}")
        print(f"✅ 共保存 {len(selenium_cookies)} 个Cookie")

        return selenium_cookies

    def load_cookies(self):
        """
        从文件加载已保存的Cookies

        Returns:
            list: Cookie列表，如果文件不存在则返回None
        """
        try:
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)

            print(f"✅ 已从 {self.cookies_file} 加载 {len(cookies)} 个Cookie")
            return cookies
        except FileNotFoundError:
            print(f"⚠️  未找到Cookie文件: {self.cookies_file}")
            return None
        except json.JSONDecodeError:
            print(f"⚠️  Cookie文件格式错误: {self.cookies_file}")
            return None

    def get_cookies_dict(self):
        """
        获取Cookie字典格式（用于requests）

        Returns:
            dict: Cookie字典
        """
        cookies = self.load_cookies()
        if not cookies:
            return {}

        return {cookie['name']: cookie['value'] for cookie in cookies}

    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            print("✅ 浏览器已关闭")


def demo():
    """演示如何使用ZhihuLogin类"""
    print("""
    🎓 知乎登录模块使用示例
    ======================
    """)

    # 创建登录管理器
    login_manager = ZhihuLogin(cookies_file='zhihu_cookies.json')

    try:
        # 尝试加载已保存的cookies
        cookies = login_manager.load_cookies()

        if not cookies:
            # 如果没有保存的cookies，进行手动登录
            print("\n首次使用，需要手动登录...")
            login_manager.setup_driver()

            if login_manager.manual_login():
                # 登录成功，保存cookies
                cookies = login_manager.save_cookies()
                print("\n✅ 登录流程完成！")
            else:
                print("\n❌ 登录失败")
                return
        else:
            print("\n✅ 已加载保存的登录状态")

        # 显示cookies信息
        print("\n" + "=" * 50)
        print("Cookie信息：")
        print("=" * 50)
        cookie_dict = login_manager.get_cookies_dict()
        for name, value in cookie_dict.items():
            print(f"{name}: {value[:20]}..." if len(value) > 20 else f"{name}: {value}")

    finally:
        login_manager.close()


if __name__ == '__main__':
    demo()

