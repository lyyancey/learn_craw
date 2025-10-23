"""
知乎爬虫核心模块
==============
功能：
1. 使用Selenium爬取知乎问题和回答
2. 自动滚动加载更多内容
3. 提取问题详情、回答列表、图片URL等
4. 下载图片到本地

作者：Learn Crawler
日期：2025-10-23
"""

import time
import os
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from login_manager import ZhihuLoginManager


class ZhihuCrawler:
    """
    知乎爬虫类

    基于Selenium的知乎内容爬虫，支持：
    - 获取问题详细信息
    - 获取回答列表（自动滚动加载）
    - 提取图片URL
    - 下载图片到本地
    """

    def __init__(self, cookies_file='zhihu_cookies.json'):
        """
        初始化爬虫

        Args:
            cookies_file (str): Cookie文件路径
        """
        # 创建登录管理器实例
        self.login_manager = ZhihuLoginManager(cookies_file)

        # driver属性，方便快速访问
        self.driver = None

    def start(self):
        """
        启动浏览器并加载登录状态

        流程：
        1. 启动浏览器
        2. 访问知乎首页
        3. 加载保存的Cookie
        4. 刷新页面使Cookie生效
        """
        print("正在启动浏览器...")

        # 启动浏览器
        self.login_manager.setup_driver()
        self.driver = self.login_manager.driver

        # 先访问知乎首页（必须先访问网站才能设置Cookie）
        self.driver.get('https://www.zhihu.com')
        time.sleep(2)

        # 加载保存的Cookie
        cookies = self.login_manager.load_cookies()
        if cookies:
            # 将Cookie添加到浏览器
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    # 某些Cookie可能因为域名、路径等原因添加失败，忽略即可
                    pass

            # 刷新页面使Cookie生效
            self.driver.refresh()
            time.sleep(2)
            print("✅ 登录状态已加载")
        else:
            print("⚠️  未找到登录Cookie，需要先登录")

    def get_question_detail(self, question_id):
        """
        获取问题详细信息

        Args:
            question_id (str): 知乎问题ID

        Returns:
            dict: 问题信息字典，包含标题、描述、话题、回答数等
                  如果获取失败则返回None
        """
        # 构造问题URL
        url = f'https://www.zhihu.com/question/{question_id}'
        print(f"\n正在访问: {url}")

        # 访问问题页面
        self.driver.get(url)

        # 等待页面加载（知乎是动态渲染页面）
        time.sleep(3)

        try:
            # 等待关键元素加载完成（最多等待10秒）
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "QuestionPage"))
            )

            # 获取页面的HTML源代码
            page_source = self.driver.page_source

            # 使用BeautifulSoup解析HTML
            soup = BeautifulSoup(page_source, 'html.parser')

            # 创建字典存储问题信息
            question_info = {}

            # === 提取问题标题 ===
            title_elem = soup.select_one('h1.QuestionHeader-title')
            if title_elem:
                question_info['title'] = title_elem.get_text(strip=True)
                print(f"✅ 问题标题: {question_info['title']}")

            # === 提取问题描述 ===
            detail_elem = soup.select_one('div.QuestionRichText span[itemprop="text"]')
            if detail_elem:
                question_info['detail'] = detail_elem.get_text(strip=True)
                # 如果描述太长，只显示前50个字符
                preview = question_info['detail'][:50] + '...' if len(question_info['detail']) > 50 else question_info['detail']
                print(f"✅ 问题描述: {preview}")

            # === 提取关注人数等元数据 ===
            meta_items = soup.select('div.QuestionHeader-side button')
            for item in meta_items:
                text = item.get_text(strip=True)
                if '关注' in text:
                    question_info['followers'] = text
                    print(f"✅ 关注数: {text}")

            # === 提取回答数 ===
            answer_count = None

            # 方法1：从回答列表标题获取
            answer_count_elem = soup.select_one('h4.List-headerText span')
            if answer_count_elem:
                answer_count = answer_count_elem.get_text(strip=True)

            # 方法2：从问题头部获取
            if not answer_count:
                answer_meta = soup.select_one('div.QuestionHeader-footer-main button')
                if answer_meta and '个回答' in answer_meta.get_text():
                    answer_count = answer_meta.get_text(strip=True)

            # 方法3：查找包含"个回答"的任意元素
            if not answer_count:
                all_text_elems = soup.find_all(text=lambda x: x and '个回答' in str(x))
                for elem in all_text_elems:
                    text = str(elem).strip()
                    if text and '个回答' in text:
                        answer_count = text
                        break

            # 如果找到回答数，提取纯数字
            if answer_count:
                question_info['answer_count'] = answer_count
                # 使用正则表达式提取数字
                import re
                numbers = re.findall(r'\d+', answer_count)
                if numbers:
                    question_info['answer_count_number'] = int(numbers[0])
                    print(f"✅ 回答数: {answer_count} (数字: {question_info['answer_count_number']})")
                else:
                    print(f"✅ 回答数: {answer_count}")
            else:
                print("⚠️  未能获取回答数")

            # === 提取话题标签 ===
            topics = soup.select('div.QuestionHeader-topics a.TopicLink')
            if topics:
                question_info['topics'] = [topic.get_text(strip=True) for topic in topics]
                print(f"✅ 话题标签: {', '.join(question_info['topics'])}")

            # 保存URL和ID
            question_info['url'] = url
            question_info['question_id'] = question_id

            return question_info

        except Exception as e:
            print(f"❌ 提取问题信息失败: {str(e)}")
            return None

    def get_answers(self, question_id, max_count=None):
        """
        获取问题的回答列表（自动滚动加载更多）

        Args:
            question_id (str): 问题ID
            max_count (int): 最多获取多少个回答，None表示获取所有回答

        Returns:
            list: 回答列表，每个回答是一个字典
        """
        # 构造问题页面URL
        url = f'https://www.zhihu.com/question/{question_id}'

        # 打印提示信息
        if max_count:
            print(f"\n正在获取回答列表（最多{max_count}个）...")
        else:
            print(f"\n正在获取所有回答列表...")

        # 访问问题页面
        self.driver.get(url)

        # 等待页面加载
        time.sleep(3)

        # 存储所有回答
        answers = []

        try:
            # === 步骤1：获取总回答数 ===
            initial_page = self.driver.page_source
            initial_soup = BeautifulSoup(initial_page, 'html.parser')

            # 尝试多种方式获取总回答数
            total_answer_count = None

            # 方法1：从回答列表标题获取
            answer_count_elem = initial_soup.select_one('h4.List-headerText span')
            if answer_count_elem:
                total_answer_count = answer_count_elem.get_text(strip=True)

            # 方法2：从问题底部获取
            if not total_answer_count:
                answer_meta = initial_soup.select_one('div.QuestionHeader-footer-main button')
                if answer_meta and '个回答' in answer_meta.get_text():
                    total_answer_count = answer_meta.get_text(strip=True)

            # 提取纯数字
            if total_answer_count:
                import re
                numbers = re.findall(r'\d+', total_answer_count)
                if numbers:
                    total_count_number = int(numbers[0])
                    print(f"📊 该问题总共有 {total_count_number} 个回答")

            # === 步骤2：滚动页面加载更多回答 ===
            print("正在滚动页面加载更多回答...")

            # 记录上一次找到的回答数量
            previous_count = 0

            # 记录连续多少次滚动没有新内容
            no_change_count = 0

            # 最大滚动次数（防止无限循环）
            max_scroll_times = 50

            # 当前滚动次数
            scroll_count = 0

            # 循环滚动，直到没有新内容或达到最大次数
            while scroll_count < max_scroll_times:
                # 滚动到页面底部
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

                # 等待新内容加载
                time.sleep(2)

                # 获取当前页面中回答元素的数量
                current_page = self.driver.page_source
                current_soup = BeautifulSoup(current_page, 'html.parser')
                current_count = len(current_soup.select('div.List-item'))

                # 打印当前进度
                print(f"  滚动第 {scroll_count + 1} 次，已加载 {current_count} 个回答")

                # 判断是否有新内容加载
                if current_count > previous_count:
                    # 有新内容，重置计数器
                    no_change_count = 0
                    previous_count = current_count

                    # 如果设置了最大数量限制，并且已经达到，就停止滚动
                    if max_count and current_count >= max_count:
                        print(f"  已达到设定的最大数量 {max_count}，停止加载")
                        break
                else:
                    # 没有新内容加载
                    no_change_count += 1

                    # 如果连续3次滚动都没有新内容，说明已经到底了
                    if no_change_count >= 3:
                        print(f"  已加载所有可用回答（共 {current_count} 个）")
                        break

                scroll_count += 1

            # 如果达到最大滚动次数，给出提示
            if scroll_count >= max_scroll_times:
                print(f"  已达到最大滚动次数 {max_scroll_times}，停止加载")

            # === 步骤3：解析回答内容 ===
            # 获取最终的页面HTML
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            # 获取所有回答元素
            all_answer_items = soup.select('div.List-item')

            # 根据max_count参数决定取多少个
            if max_count:
                answer_items = all_answer_items[:max_count]
            else:
                answer_items = all_answer_items

            print(f"找到 {len(answer_items)} 个回答，开始提取内容...")

            # 遍历所有回答，提取信息
            for idx, item in enumerate(answer_items, 1):
                # 创建字典存储当前回答
                answer = {}

                # === 提取回答者信息 ===
                author_elem = item.select_one('meta[itemprop="name"]')
                if author_elem:
                    answer['author'] = author_elem.get('content', '')
                    print(f"\n回答 {idx} - 作者: {answer['author']}")

                # === 提取回答内容 ===
                content_elem = item.select_one('span.RichText')
                if content_elem:
                    answer['content'] = content_elem.get_text(strip=True)
                    # 显示内容预览
                    preview = answer['content'][:100] + '...' if len(answer['content']) > 100 else answer['content']
                    print(f"内容预览: {preview}")

                    # === 提取回答中的图片 ===
                    images = content_elem.select('img')
                    if images:
                        answer['images'] = []
                        for img in images:
                            # 知乎图片URL可能在多个属性中
                            img_url = img.get('src') or img.get('data-original') or img.get('data-actualsrc')
                            if img_url:
                                # 补充协议头（如果是相对路径）
                                if not img_url.startswith('http'):
                                    img_url = 'https:' + img_url
                                answer['images'].append(img_url)

                        if answer['images']:
                            print(f"图片数量: {len(answer['images'])} 张")

                # === 提取点赞数 ===
                vote_elem = item.select_one('button.VoteButton')
                if vote_elem:
                    answer['vote_count'] = vote_elem.get_text(strip=True)
                    print(f"点赞数: {answer['vote_count']}")

                # === 提取评论数 ===
                comment_elem = item.select_one('button.ContentItem-action')
                if comment_elem and '评论' in comment_elem.get_text():
                    answer['comment_count'] = comment_elem.get_text(strip=True)
                    print(f"评论数: {answer['comment_count']}")

                # === 提取发布时间 ===
                time_elem = item.select_one('span[data-tooltip]')
                if time_elem:
                    answer['created_time'] = time_elem.get('data-tooltip', '')

                # 添加到答案列表
                answers.append(answer)

            print(f"\n✅ 成功提取 {len(answers)} 个回答")
            return answers

        except Exception as e:
            print(f"❌ 获取回答失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def download_answer_images(self, answer, save_dir='zhihu_images'):
        """
        下载单个回答中的所有图片

        Args:
            answer (dict): 回答字典，必须包含'images'字段
            save_dir (str): 图片保存目录

        Returns:
            dict: 下载结果，{图片URL: 本地路径}
        """
        # 检查回答中是否有图片
        if 'images' not in answer or not answer['images']:
            print("该回答没有图片")
            return {}

        # 创建保存目录
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            print(f"✅ 创建目录: {save_dir}")

        downloaded = {}

        # 遍历所有图片URL
        for idx, img_url in enumerate(answer['images'], 1):
            try:
                print(f"  下载图片 {idx}/{len(answer['images'])}: {img_url[:60]}...")

                # 发送HTTP GET请求下载图片
                response = requests.get(img_url, timeout=10)

                if response.status_code == 200:
                    # 生成文件名（使用时间戳避免重名）
                    import time
                    timestamp = int(time.time())

                    # 从URL中提取文件扩展名
                    ext = img_url.split('.')[-1].split('?')[0]
                    if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                        ext = 'jpg'  # 默认使用jpg

                    filename = f"zhihu_img_{idx}_{timestamp}.{ext}"
                    filepath = os.path.join(save_dir, filename)

                    # 保存图片
                    with open(filepath, 'wb') as f:
                        f.write(response.content)

                    downloaded[img_url] = filepath
                    print(f"  ✅ 已保存: {filename}")
                else:
                    print(f"  ❌ 下载失败，状态码: {response.status_code}")

            except Exception as e:
                print(f"  ❌ 下载失败: {str(e)}")

        return downloaded

    def download_all_images(self, question_id, save_dir='zhihu_images', max_answers=None):
        """
        下载问题所有回答中的图片

        Args:
            question_id (str): 问题ID
            save_dir (str): 保存目录
            max_answers (int): 最多下载多少个回答的图片

        Returns:
            int: 成功下载的图片数量
        """
        print(f"\n开始批量下载问题 {question_id} 的图片...")

        # 获取回答列表
        answers = self.get_answers(question_id, max_count=max_answers)

        if not answers:
            print("未获取到回答")
            return 0

        total_downloaded = 0

        # 遍历所有回答
        for idx, answer in enumerate(answers, 1):
            if answer.get('images'):
                print(f"\n下载第 {idx} 个回答的图片...")
                downloaded = self.download_answer_images(answer, save_dir)
                total_downloaded += len(downloaded)

        print(f"\n✅ 批量下载完成！共下载 {total_downloaded} 张图片")
        return total_downloaded

    def close(self):
        """关闭浏览器"""
        self.login_manager.close()


# =============================================================================
# 演示代码
# =============================================================================

def demo():
    """演示如何使用ZhihuCrawler类"""
    print("""
    🎓 知乎爬虫使用示例
    ==================
    """)

    # 创建爬虫实例
    crawler = ZhihuCrawler()

    try:
        # 启动浏览器并加载登录状态
        crawler.start()

        # 示例问题ID
        question_id = '1960311173875495094'

        # 获取问题详情
        question = crawler.get_question_detail(question_id)

        # 获取回答列表（最多5个）
        answers = crawler.get_answers(question_id, max_count=5)

        print(f"\n共获取 {len(answers)} 个回答")

    finally:
        # 关闭浏览器
        input("\n按回车键关闭浏览器...")
        crawler.close()


if __name__ == '__main__':
    demo()

