"""
知乎Selenium爬虫 - 更可靠的方案
使用Selenium + BeautifulSoup解析页面内容
"""

import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from zhihu_login import ZhihuLogin


class ZhihuSeleniumCrawler:
    """基于Selenium的知乎爬虫（更稳定）"""

    def __init__(self):
        """初始化爬虫"""
        self.login_manager = ZhihuLogin('zhihu_cookies.json')

    def start(self):
        """启动浏览器并加载登录状态"""
        print("正在启动浏览器...")
        self.login_manager.setup_driver()

        # 先访问知乎首页
        self.login_manager.driver.get('https://www.zhihu.com')
        time.sleep(2)

        # 加载cookies
        cookies = self.login_manager.load_cookies()
        if cookies:
            for cookie in cookies:
                try:
                    self.login_manager.driver.add_cookie(cookie)
                except Exception as e:
                    pass

            # 刷新页面使cookies生效
            self.login_manager.driver.refresh()
            time.sleep(2)
            print("✅ 登录状态已加载")
        else:
            print("⚠️  未找到登录cookies，需要先登录")

    def get_question_detail(self, question_id):
        """
        获取问题详细信息

        Args:
            question_id: 问题ID

        Returns:
            dict: 问题信息
        """
        url = f'https://www.zhihu.com/question/{question_id}'
        print(f"\n正在访问: {url}")

        self.login_manager.driver.get(url)
        time.sleep(3)  # 等待页面加载

        try:
            # 等待关键元素加载
            WebDriverWait(self.login_manager.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "QuestionPage"))
            )

            # 获取页面HTML
            page_source = self.login_manager.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            # 提取问题信息
            question_info = {}

            # 1. 问题标题
            title_elem = soup.select_one('h1.QuestionHeader-title')
            if title_elem:
                question_info['title'] = title_elem.get_text(strip=True)
                print(f"✅ 问题标题: {question_info['title']}")

            # 2. 问题描述
            detail_elem = soup.select_one('div.QuestionRichText span[itemprop="text"]')
            if detail_elem:
                question_info['detail'] = detail_elem.get_text(strip=True)
                print(f"✅ 问题描述: {question_info['detail'][:50]}..." if len(question_info['detail']) > 50 else f"✅ 问题描述: {question_info['detail']}")

            # 3. 关注人数、浏览次数、回答数
            meta_items = soup.select('div.QuestionHeader-side button')
            for item in meta_items:
                text = item.get_text(strip=True)
                if '关注' in text:
                    question_info['followers'] = text
                    print(f"✅ 关注数: {text}")

            # 4. 回答数（尝试多种选择器）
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

            if answer_count:
                question_info['answer_count'] = answer_count
                # 尝试提取纯数字
                import re
                numbers = re.findall(r'\d+', answer_count)
                if numbers:
                    question_info['answer_count_number'] = int(numbers[0])
                    print(f"✅ 回答数: {answer_count} (数字: {question_info['answer_count_number']})")
                else:
                    print(f"✅ 回答数: {answer_count}")
            else:
                print("⚠️  未能获取回答数")

            # 5. 话题标签
            topics = soup.select('div.QuestionHeader-topics a.TopicLink')
            if topics:
                question_info['topics'] = [topic.get_text(strip=True) for topic in topics]
                print(f"✅ 话题标签: {', '.join(question_info['topics'])}")

            question_info['url'] = url
            question_info['question_id'] = question_id

            return question_info

        except Exception as e:
            print(f"❌ 提取信息失败: {str(e)}")
            return None

    def get_answers(self, question_id, max_count=None):
        """
        获取问题的回答列表

        Args:
            question_id: 问题ID
            max_count: 最多获取多少个回答，None表示获取所有回答

        Returns:
            list: 回答列表
        """
        # 构造问题页面的URL（知乎问题的标准URL格式）
        url = f'https://www.zhihu.com/question/{question_id}'
        # 打印提示信息，告知用户开始获取回答列表
        if max_count:
            print(f"\n正在获取回答列表（最多{max_count}个）...")
        else:
            print(f"\n正在获取所有回答列表...")

        # 使用Selenium驱动浏览器访问问题页面
        self.login_manager.driver.get(url)
        # 等待3秒，让页面充分加载（包括JavaScript渲染）
        time.sleep(3)

        # 创建一个空列表，用于存储所有解析出来的回答
        answers = []

        # 用于存储总回答数
        total_answer_count = None

        try:
            # 首先尝试获取总回答数（在开始滚动前）
            initial_page = self.login_manager.driver.page_source
            initial_soup = BeautifulSoup(initial_page, 'html.parser')

            # 方法1：从回答列表标题获取（例如："35 个回答"）
            answer_count_elem = initial_soup.select_one('h4.List-headerText span')
            if answer_count_elem:
                total_answer_count = answer_count_elem.get_text(strip=True)

            # 方法2：从问题底部获取
            if not total_answer_count:
                answer_meta = initial_soup.select_one('div.QuestionHeader-footer-main button')
                if answer_meta and '个回答' in answer_meta.get_text():
                    total_answer_count = answer_meta.get_text(strip=True)

            # 方法3：查找包含"个回答"的任意元素
            if not total_answer_count:
                all_text_elems = initial_soup.find_all(text=lambda x: x and '个回答' in str(x))
                for elem in all_text_elems:
                    text = str(elem).strip()
                    if text and '个回答' in text:
                        total_answer_count = text
                        break

            # 提取纯数字
            if total_answer_count:
                import re
                numbers = re.findall(r'\d+', total_answer_count)
                if numbers:
                    total_count_number = int(numbers[0])
                    print(f"📊 该问题总共有 {total_count_number} 个回答")
                else:
                    print(f"📊 回答数: {total_answer_count}")
            else:
                print("⚠️  未能获取总回答数")
            # 智能滚动页面加载更多回答（知乎采用懒加载，需要滚动才会加载更多内容）
            print("正在滚动页面加载更多回答...")

            # 记录上一次找到的回答数量，用于判断是否还有新内容加载
            previous_count = 0
            # 记录连续多少次滚动没有新内容加载
            no_change_count = 0
            # 最大滚动次数（防止无限循环）
            max_scroll_times = 50
            # 当前滚动次数
            scroll_count = 0

            # 循环滚动，直到没有新内容或达到最大次数
            while scroll_count < max_scroll_times:
                # 执行JavaScript代码，将页面滚动到最底部（document.body.scrollHeight是页面总高度）
                self.login_manager.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                # 每次滚动后等待2秒，让新内容有时间加载出来
                time.sleep(2)

                # 获取当前页面中回答元素的数量
                current_page = self.login_manager.driver.page_source
                current_soup = BeautifulSoup(current_page, 'html.parser')
                current_count = len(current_soup.select('div.List-item'))

                # 打印当前加载进度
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

            # 获取当前页面的完整HTML源代码（包括JavaScript渲染后的内容）
            page_source = self.login_manager.driver.page_source
            # 使用BeautifulSoup解析HTML，创建一个可以方便查询的文档对象
            soup = BeautifulSoup(page_source, 'html.parser')

            # 使用CSS选择器查找所有class为"List-item"的div元素（每个元素代表一个回答）
            all_answer_items = soup.select('div.List-item')

            # 根据max_count参数决定取多少个回答
            if max_count:
                # 如果指定了数量，只取前max_count个
                answer_items = all_answer_items[:max_count]
            else:
                # 如果没有指定，取所有回答
                answer_items = all_answer_items

            # 打印实际找到的回答数量
            print(f"找到 {len(answer_items)} 个回答")

            # 遍历所有回答元素，enumerate从1开始编号（idx是序号，item是回答元素）
            for idx, item in enumerate(answer_items, 1):
                # 创建一个空字典，用于存储当前回答的所有信息
                answer = {}

                # === 提取回答者信息 ===
                # 在当前回答元素中查找meta标签，itemprop="name"属性存储了作者名
                author_elem = item.select_one('meta[itemprop="name"]')
                # 如果找到了作者元素
                if author_elem:
                    # 从meta标签的content属性中获取作者名，没有则返回空字符串
                    answer['author'] = author_elem.get('content', '')
                    # 打印当前回答的序号和作者信息
                    print(f"\n回答 {idx} - 作者: {answer['author']}")

                # === 提取回答内容 ===
                # 查找class为"RichText"的span元素（这里存放回答的正文内容）
                content_elem = item.select_one('span.RichText')
                # 如果找到了内容元素
                if content_elem:
                    # 提取纯文本内容，strip=True会去除首尾空白字符
                    answer['content'] = content_elem.get_text(strip=True)
                    # 打印内容的前100个字符作为预览（如果内容超过100字就加省略号）
                    print(f"内容预览: {answer['content'][:100]}...")

                    # === 提取回答中的图片 ===
                    # 在回答内容中查找所有img标签
                    images = content_elem.select('img')
                    # 如果找到了图片
                    if images:
                        # 为当前回答创建一个图片URL列表
                        answer['images'] = []
                        # 遍历每个图片元素
                        for img in images:
                            # 尝试从多个可能的属性中获取图片URL
                            # 知乎图片可能存在src、data-original或data-actualsrc属性中
                            img_url = img.get('src') or img.get('data-original') or img.get('data-actualsrc')
                            # 如果成功获取到了图片URL
                            if img_url:
                                # 知乎的图片URL可能是相对路径（以//开头），需要补充协议
                                if not img_url.startswith('http'):
                                    # 在URL前面加上https:协议
                                    img_url = 'https:' + img_url
                                # 将处理好的图片URL添加到列表中
                                answer['images'].append(img_url)

                        # 如果成功提取到了图片
                        if answer['images']:
                            # 打印图片总数
                            print(f"图片数量: {len(answer['images'])} 张")
                            # 遍历并打印每张图片的URL（从1开始编号）
                            for img_idx, img_url in enumerate(answer['images'], 1):
                                # 打印图片编号和URL的前80个字符（避免输出太长）
                                print(f"  图片{img_idx}: {img_url[:80]}...")

                # === 提取点赞数 ===
                # 查找class为"VoteButton"的button元素（点赞按钮）
                vote_elem = item.select_one('button.VoteButton')
                # 如果找到了点赞按钮
                if vote_elem:
                    # 提取按钮中的文本（就是点赞数），去除空白
                    answer['vote_count'] = vote_elem.get_text(strip=True)
                    # 打印点赞数
                    print(f"点赞数: {answer['vote_count']}")

                # === 提取评论数 ===
                # 查找class为"ContentItem-action"的button元素（操作按钮）
                comment_elem = item.select_one('button.ContentItem-action')
                # 如果找到了按钮，并且按钮文本中包含"评论"二字
                if comment_elem and '评论' in comment_elem.get_text():
                    # 提取按钮文本（包含评论数），去除空白
                    answer['comment_count'] = comment_elem.get_text(strip=True)
                    # 打印评论数
                    print(f"评论数: {answer['comment_count']}")

                # 将当前回答的所有信息添加到答案列表中
                answers.append(answer)

            # 打印最终统计信息
            print(f"\n{'='*60}")
            if total_answer_count:
                print(f"✅ 实际获取了 {len(answers)} 个回答（总共 {total_answer_count}）")
            else:
                print(f"✅ 实际获取了 {len(answers)} 个回答")
            print(f"{'='*60}")

            # 返回所有回答的列表和总回答数
            return {
                'answers': answers,
                'total_count': total_answer_count,
                'fetched_count': len(answers)
            }

        except Exception as e:
            # 如果过程中发生任何异常，打印错误信息
            print(f"❌ 获取回答失败: {str(e)}")
            # 返回已经收集到的回答（可能是空列表）和总数信息
            return {
                'answers': answers,
                'total_count': total_answer_count,
                'fetched_count': len(answers)
            }

    def search_questions(self, keyword, max_results=5):
        """
        搜索问题

        Args:
            keyword: 搜索关键词
            max_results: 最多返回几个结果

        Returns:
            list: 搜索结果列表
        """
        search_url = f'https://www.zhihu.com/search?type=content&q={keyword}'
        print(f"\n正在搜索: {keyword}")

        self.login_manager.driver.get(search_url)
        time.sleep(3)

        try:
            # 滚动加载更多结果
            self.login_manager.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            page_source = self.login_manager.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            results = []
            search_items = soup.select('div.List-item')[:max_results]

            print(f"找到 {len(search_items)} 个搜索结果")

            for idx, item in enumerate(search_items, 1):
                result = {}

                # 标题和链接
                title_elem = item.select_one('h2.ContentItem-title a')
                if title_elem:
                    result['title'] = title_elem.get_text(strip=True)
                    result['url'] = 'https:' + title_elem.get('href', '') if title_elem.get('href', '').startswith('//') else title_elem.get('href', '')
                    print(f"\n{idx}. {result['title']}")
                    print(f"   链接: {result['url']}")

                results.append(result)

            return results

        except Exception as e:
            print(f"❌ 搜索失败: {str(e)}")
            return []

    def download_images(self, image_urls, save_dir='images'):
        """
        下载图片到本地

        Args:
            image_urls: 图片URL列表
            save_dir: 保存目录

        Returns:
            list: 成功下载的图片路径列表
        """
        import os
        import requests
        from urllib.parse import urlparse

        # 创建保存目录
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            print(f"✅ 创建目录: {save_dir}")

        downloaded_files = []

        for idx, img_url in enumerate(image_urls, 1):
            try:
                print(f"\n正在下载图片 {idx}/{len(image_urls)}: {img_url[:60]}...")

                # 发送请求下载图片
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://www.zhihu.com/'
                }

                response = requests.get(img_url, headers=headers, timeout=30)

                if response.status_code == 200:
                    # 生成文件名
                    parsed_url = urlparse(img_url)
                    file_ext = os.path.splitext(parsed_url.path)[1] or '.jpg'
                    file_name = f'zhihu_img_{idx}_{int(time.time())}{file_ext}'
                    file_path = os.path.join(save_dir, file_name)

                    # 保存图片
                    with open(file_path, 'wb') as f:
                        f.write(response.content)

                    file_size = len(response.content) / 1024  # KB
                    print(f"✅ 下载成功: {file_name} ({file_size:.2f} KB)")
                    downloaded_files.append(file_path)
                else:
                    print(f"❌ 下载失败，状态码: {response.status_code}")

            except Exception as e:
                print(f"❌ 下载失败: {str(e)}")
                continue

            # 添加延迟避免请求过快
            time.sleep(1)

        print(f"\n✅ 下载完成！成功下载 {len(downloaded_files)}/{len(image_urls)} 张图片")
        return downloaded_files

    def get_answer_images_only(self, question_id, max_count=5):
        """
        只获取回答中的所有图片URL（不包括其他信息）

        Args:
            question_id: 问题ID
            max_count: 最多获取多少个回答

        Returns:
            list: 所有图片URL列表
        """
        print(f"\n正在提取问题 {question_id} 中的所有图片...")

        result = self.get_answers(question_id, max_count)
        answers = result['answers']

        all_images = []
        for answer in answers:
            if 'images' in answer and answer['images']:
                all_images.extend(answer['images'])

        print(f"\n✅ 总共找到 {len(all_images)} 张图片")
        return all_images

    def close(self):
        """关闭浏览器"""
        self.login_manager.close()


def demo():
    """演示使用"""
    print("""
    🎓 知乎Selenium爬虫演示
    ======================
    本演示将展示如何使用Selenium稳定地爬取知乎内容
    """)

    crawler = ZhihuSeleniumCrawler()

    try:
        # 启动浏览器
        crawler.start()

        # 示例1：获取问题详情
        print("\n" + "=" * 60)
        print("示例1：获取问题详情")
        print("=" * 60)
        question_info = crawler.get_question_detail('19550225')

        # 示例2：获取回答列表
        if question_info:
            print("\n" + "=" * 60)
            print("示例2：获取回答列表（限制3个）")
            print("=" * 60)
            result = crawler.get_answers('19550225', max_count=3)
            answers = result['answers']
            print(f"\n成功获取 {len(answers)} 个回答")
            if result['total_count']:
                print(f"总回答数: {result['total_count']}")

            # 询问是否获取所有回答
            print("\n是否要获取所有回答？")
            choice = input("输入 'y' 获取所有回答，或直接回车跳过: ").strip().lower()
            if choice == 'y':
                print("\n" + "=" * 60)
                print("获取所有回答")
                print("=" * 60)
                all_result = crawler.get_answers('19550225', max_count=None)
                all_answers = all_result['answers']
                print(f"\n成功获取所有 {len(all_answers)} 个回答")
                if all_result['total_count']:
                    print(f"总回答数: {all_result['total_count']}")

        # 示例3：获取回答中的图片
        print("\n" + "=" * 60)
        print("示例3：获取回答中的图片")
        print("=" * 60)
        all_images = crawler.get_answer_images_only('19550225', max_count=3)

        if all_images:
            print(f"\n找到 {len(all_images)} 张图片，是否下载？")
            choice = input("输入 'y' 下载图片，或直接回车跳过: ").strip().lower()

            if choice == 'y':
                downloaded = crawler.download_images(all_images, save_dir='zhihu_images')
                print(f"\n图片已保存到 zhihu_images 目录")

        # 示例4：搜索问题
        print("\n" + "=" * 60)
        print("示例4：搜索问题")
        print("=" * 60)
        search_results = crawler.search_questions('Python爬虫', max_results=3)
        print(f"\n成功获取 {len(search_results)} 个搜索结果")

        print("\n✅ 所有示例完成！")

    finally:
        input("\n按回车键关闭浏览器...")
        crawler.close()


if __name__ == '__main__':
    demo()

