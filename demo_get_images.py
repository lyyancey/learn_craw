"""
知乎图片爬取示例
演示如何获取和下载知乎回答中的图片
"""

from zhihu_selenium_crawler import ZhihuSeleniumCrawler


def main():
    print("""
    📸 知乎图片爬取教程
    ==================
    本示例将教你如何从知乎回答中提取和下载图片
    """)

    # 创建爬虫实例
    crawler = ZhihuSeleniumCrawler()

    try:
        # 启动浏览器并加载登录状态
        crawler.start()

        # 输入你想爬取的问题ID
        print("\n请输入知乎问题ID（或直接回车使用默认示例）：")
        print("示例：https://www.zhihu.com/question/19550225")
        print("问题ID就是：19550225")

        question_id = input("\n问题ID: ").strip()
        if not question_id:
            question_id = '1960311173875495094'  # 默认示例
            print(f"使用默认问题ID: {question_id}")

        # 方法1：获取回答列表（包含图片）
        print("\n" + "=" * 60)
        print("方法1：获取完整回答信息（包括图片）")
        print("=" * 60)

        answers = crawler.get_answers(question_id, max_count=3)

        # 统计图片数量
        total_images = 0
        for idx, answer in enumerate(answers, 1):
            if 'images' in answer and answer['images']:
                total_images += len(answer['images'])
                print(f"\n回答 {idx} 包含 {len(answer['images'])} 张图片")

        print(f"\n总共找到 {total_images} 张图片")

        # 方法2：直接获取所有图片URL
        print("\n" + "=" * 60)
        print("方法2：直接提取所有图片URL")
        print("=" * 60)

        all_image_urls = crawler.get_answer_images_only(question_id, max_count=5)

        if all_image_urls:
            print("\n图片URL列表：")
            for idx, url in enumerate(all_image_urls, 1):
                print(f"{idx}. {url}")

            # 询问是否下载
            print("\n" + "=" * 60)
            choice = input("\n是否下载这些图片到本地？(y/n): ").strip().lower()

            if choice == 'y':
                print("\n开始下载图片...")
                downloaded_files = crawler.download_images(
                    all_image_urls,
                    save_dir='zhihu_images'
                )

                if downloaded_files:
                    print(f"\n✅ 成功！图片已保存到 'zhihu_images' 目录")
                    print("\n下载的文件：")
                    for file_path in downloaded_files:
                        print(f"  - {file_path}")
            else:
                print("\n跳过下载")
        else:
            print("\n⚠️ 该问题的回答中没有找到图片")

        print("\n✅ 完成！")

    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")

    finally:
        input("\n按回车键关闭浏览器...")
        crawler.close()


if __name__ == '__main__':
    main()

