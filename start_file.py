"""
知乎爬虫实战教程 - Step by Step
目标：模拟登录知乎并爬取公开内容
"""

import time
import requests
from zhihu_login import ZhihuLogin


class ZhihuCrawler:
    """知乎爬虫类"""

    def __init__(self):
        """初始化爬虫"""
        self.cookies_file = 'zhihu_cookies.json'
        self.session = requests.Session()
        self.login_manager = ZhihuLogin(self.cookies_file)


    def login(self):
        """
        执行登录流程

        Returns:
            bool: 登录是否成功
        """
        # 使用登录管理器进行手动登录
        self.login_manager.setup_driver()
        if self.login_manager.manual_login():
            # 保存cookies
            cookies = self.login_manager.save_cookies()
            # 将cookies加载到session
            self._load_cookies_to_session(cookies)
            return True
        return False

    def _load_cookies_to_session(self, cookies):
        """
        将cookies加载到requests session

        Args:
            cookies: Cookie列表
        """
        if cookies:
            for cookie in cookies:
                self.session.cookies.set(cookie['name'], cookie['value'])
            print("✅ Session已配置完成")

    def load_saved_cookies(self):
        """
        加载已保存的Cookies

        Returns:
            bool: 是否成功加载
        """
        cookies = self.login_manager.load_cookies()
        if cookies:
            self._load_cookies_to_session(cookies)
            return True
        return False

    def test_login_status(self):
        """测试登录状态"""
        print("\n" + "=" * 50)
        print("步骤3: 测试登录状态")
        print("=" * 50)

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.zhihu.com/',
            'Origin': 'https://www.zhihu.com',
        }

        # 检查是否有z_c0 cookie（知乎的登录凭证）
        if 'z_c0' in self.session.cookies:
            headers['authorization'] = f'oauth {self.session.cookies.get("z_c0")}'
            print(f"✅ 找到登录凭证 (z_c0)")
        else:
            print(f"⚠️  未找到登录凭证 (z_c0)")

        try:
            response = self.session.get(
                'https://www.zhihu.com/api/v4/me',
                headers=headers,
                timeout=10
            )

            print(f"响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                if 'name' in data:
                    print(f"✅ 登录状态有效！用户名: {data['name']}")
                    if 'headline' in data:
                        print(f"个人简介: {data['headline']}")
                    return True

            print("❌ 登录状态已失效，需要重新登录")
            if response.status_code == 403:
                print("💡 提示：可能是反爬虫限制，建议重新登录")
            return False

        except Exception as e:
            print(f"❌ 测试登录状态时出错: {str(e)}")
            return False

    def get_question_info(self, question_id):
        """获取问题详情（示例）"""
        print("\n" + "=" * 50)
        print("步骤4: 爬取公开内容示例")
        print("=" * 50)

        url = f'https://www.zhihu.com/api/v4/questions/{question_id}'

        # 构造更完整的请求头，模拟真实浏览器
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': f'https://www.zhihu.com/question/{question_id}',
            'Origin': 'https://www.zhihu.com',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
        }

        # 添加 x-zse-93 和 x-zse-96 请求头（知乎的反爬验证）
        # 注意：这些值可能需要定期更新
        if 'z_c0' in self.session.cookies:
            headers['authorization'] = f'oauth {self.session.cookies.get("z_c0")}'

        print(f"正在请求: {url}")

        try:
            response = self.session.get(url, headers=headers, timeout=10)

            print(f"响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                print(f"\n✅ 获取成功！")
                print(f"问题标题: {data.get('title', 'N/A')}")
                print(f"问题ID: {data.get('id', 'N/A')}")
                print(f"关注数: {data.get('follower_count', 0)}")
                print(f"回答数: {data.get('answer_count', 0)}")
                print(f"浏览数: {data.get('visit_count', 0)}")
                return data
            elif response.status_code == 403:
                print(f"❌ 获取失败，状态码: 403 (禁止访问)")
                print("💡 可能的原因：")
                print("  1. 知乎的反爬虫机制检测到请求异常")
                print("  2. Cookies可能已失效")
                print("  3. 需要更新请求签名算法")
                print("\n尝试使用备用方案：直接访问网页版...")
                return self._get_question_info_fallback(question_id)
            else:
                print(f"❌ 获取失败，状态码: {response.status_code}")
                print(f"响应内容: {response.text[:200]}")
                return None
        except Exception as e:
            print(f"❌ 请求异常: {str(e)}")
            return None

    def _get_question_info_fallback(self, question_id):
        """备用方案：访问网页版获取基本信息"""
        url = f'https://www.zhihu.com/question/{question_id}'

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.zhihu.com/',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }

        try:
            response = self.session.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                print(f"\n✅ 备用方案成功访问网页版（状态码: {response.status_code}）")
                print(f"💡 提示：网页版返回HTML，需要解析页面获取数据")
                print(f"页面长度: {len(response.text)} 字符")

                # 简单提取标题（从HTML中）
                import re
                title_match = re.search(r'<title>(.*?)</title>', response.text)
                if title_match:
                    title = title_match.group(1).replace(' - 知乎', '')
                    print(f"问题标题: {title}")

                return {'url': url, 'html_length': len(response.text)}
            else:
                print(f"❌ 备用方案也失败了，状态码: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ 备用方案异常: {str(e)}")
            return None

    def get_question_info_by_selenium(self, question_id):
        """使用Selenium获取问题信息（最可靠的方法）"""
        print("\n" + "=" * 50)
        print("使用Selenium方式获取问题信息")
        print("=" * 50)

        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        # 确保driver已启动
        if not self.login_manager.driver:
            print("正在启动浏览器...")
            self.login_manager.setup_driver()

            # 加载cookies到selenium
            self.login_manager.driver.get('https://www.zhihu.com')
            time.sleep(2)

            # 将session的cookies加载到selenium
            cookies = self.login_manager.load_cookies()
            if cookies:
                for cookie in cookies:
                    try:
                        self.login_manager.driver.add_cookie(cookie)
                    except:
                        pass

        url = f'https://www.zhihu.com/question/{question_id}'
        print(f"正在访问: {url}")

        self.login_manager.driver.get(url)
        time.sleep(3)  # 等待页面加载

        try:
            # 提取问题标题
            title_element = WebDriverWait(self.login_manager.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1.QuestionHeader-title"))
            )
            title = title_element.text
            print(f"\n✅ 获取成功！")
            print(f"问题标题: {title}")

            # 提取其他信息
            try:
                # 关注数
                follow_btn = self.login_manager.driver.find_element(By.CSS_SELECTOR, "button.Button.FollowButton")
                follow_text = follow_btn.text
                print(f"关注状态: {follow_text}")
            except:
                pass

            try:
                # 回答数
                answer_count = self.login_manager.driver.find_element(By.CSS_SELECTOR, "h4.List-headerText")
                print(f"回答信息: {answer_count.text}")
            except:
                pass

            return {
                'title': title,
                'url': url,
                'question_id': question_id
            }

        except Exception as e:
            print(f"❌ 提取信息失败: {str(e)}")
            print("💡 页面可能需要更长的加载时间，或者选择器已更新")
            return None

    def close(self):
        """关闭浏览器"""
        self.login_manager.close()


def main():
    """主函数 - 完整流程演示"""
    print("""
    🎓 知乎爬虫实战教程
    ==================
    本教程将教你：
    1. 使用Selenium模拟登录知乎
    2. 保存和复用登录状态（Cookies）
    3. 使用API爬取公开内容
    
    ⚠️  注意事项：
    - 需要安装Chrome浏览器和ChromeDriver
    - 仅用于学习目的
    - 遵守知乎robots.txt规则
    - 控制请求频率，避免被封
    """)

    crawler = ZhihuCrawler()

    try:
        # 尝试加载已保存的cookies
        if crawler.load_saved_cookies():
            # 测试cookies是否有效
            if crawler.test_login_status():
                print("\n✅ 使用已保存的登录状态")
            else:
                # cookies失效，需要重新登录
                print("\n⚠️  需要重新登录")
                if not crawler.login():
                    print("登录失败，程序退出")
                    return
        else:
            # 没有保存的cookies，首次登录
            print("\n首次使用，需要登录")
            if not crawler.login():
                print("登录失败，程序退出")
                return

        # 测试爬取功能
        print("\n" + "=" * 50)
        print("开始测试爬取功能...")
        print("=" * 50)

        # 示例：获取一个知乎问题的信息
        question_id = '19550225'  # 示例问题ID

        # 方式1：尝试使用API（更快但可能被限制）
        print("\n方式1：尝试使用API获取...")
        result = crawler.get_question_info(question_id)

        # 如果API方式失败，使用Selenium方式
        if not result:
            print("\n方式2：使用Selenium方式获取...")
            result = crawler.get_question_info_by_selenium(question_id)

        if result:
            print("\n✅ 爬取成功！")
        else:
            print("\n⚠️  所有方式都失败了，可能需要检查网络或更新代码")

        print("\n✅ 教程完成！")
        print("\n💡 下一步你可以：")
        print("1. 修改 get_question_info 方法爬取其他内容")
        print("2. 添加爬取回答列表的功能")
        print("3. 添加爬取用户信息的功能")
        print("4. 实现批量爬取和数据存储")
        print("5. 使用BeautifulSoup解析HTML获取更多信息")

    finally:
        crawler.close()


if __name__ == '__main__':
    main()