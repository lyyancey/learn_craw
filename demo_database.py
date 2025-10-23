"""
知乎爬虫 + 数据库存储 完整示例
演示如何将爬取的数据保存到SQLite数据库
"""

from zhihu_selenium_crawler import ZhihuSeleniumCrawler
from zhihu_database import ZhihuDatabase


def main():
    print("""
    📊 知乎爬虫 + 数据库存储
    ======================
    本示例演示如何将爬取的问题和回答保存到数据库
    """)

    # 创建爬虫实例
    crawler = ZhihuSeleniumCrawler()

    # 创建数据库实例
    db = ZhihuDatabase('zhihu_data.db')

    try:
        # 启动浏览器并加载登录状态
        crawler.start()

        # 输入问题ID
        print("\n请输入知乎问题ID（或直接回车使用默认示例）：")
        print("示例：https://www.zhihu.com/question/19550225")
        print("问题ID就是：19550225")

        question_id = input("\n问题ID: ").strip()
        if not question_id:
            question_id = '1960311173875495094'  # 默认示例
            print(f"使用默认问题ID: {question_id}")

        # 询问要获取多少个回答
        max_count_input = input("\n要获取多少个回答？(直接回车获取所有): ").strip()
        max_count = int(max_count_input) if max_count_input else None

        # === 步骤1：获取并保存问题信息 ===
        print("\n" + "=" * 60)
        print("步骤1：获取问题详情")
        print("=" * 60)

        question_info = crawler.get_question_detail(question_id)

        if question_info:
            # 保存问题到数据库
            db.save_question(question_info)
            print(f"\n✅ 问题已保存到数据库")
        else:
            print("\n❌ 获取问题信息失败")
            return

        # === 步骤2：获取并保存回答列表 ===
        print("\n" + "=" * 60)
        print("步骤2：获取回答列表")
        print("=" * 60)

        answers = crawler.get_answers(question_id, max_count=max_count)

        if answers:
            print(f"\n共获取到 {len(answers)} 个回答")

            # 批量保存回答到数据库
            saved_count = db.save_answers_batch(question_id, answers)
            print(f"\n✅ 成功保存 {saved_count} 个回答到数据库")

            # 统计图片数量
            total_images = sum(len(ans.get('images', [])) for ans in answers)
            print(f"✅ 共包含 {total_images} 张图片信息")

        else:
            print("\n❌ 未获取到回答")

        # === 步骤3：询问是否下载图片 ===
        print("\n" + "=" * 60)
        print("步骤3：下载图片（可选）")
        print("=" * 60)

        if total_images > 0:
            choice = input(f"\n是否下载这 {total_images} 张图片？(y/n): ").strip().lower()

            if choice == 'y':
                print("\n开始下载图片...")

                # 下载所有回答的图片
                for idx, answer in enumerate(answers, 1):
                    if answer.get('images'):
                        print(f"\n下载第 {idx} 个回答的图片（共 {len(answer['images'])} 张）...")
                        downloaded = crawler.download_answer_images(
                            answer,
                            save_dir='zhihu_images'
                        )

                        # 更新数据库中的图片下载状态
                        if downloaded:
                            for img_url, local_path in downloaded.items():
                                db.update_image_download_status(img_url, local_path)

                print("\n✅ 图片下载完成！")
            else:
                print("\n跳过图片下载")

        # === 步骤4：显示数据库统计信息 ===
        print("\n" + "=" * 60)
        print("数据库统计信息")
        print("=" * 60)

        stats = db.get_statistics()
        print(f"\n📊 当前数据库包含：")
        print(f"  - 问题总数: {stats.get('total_questions', 0)}")
        print(f"  - 回答总数: {stats.get('total_answers', 0)}")
        print(f"  - 图片总数: {stats.get('total_images', 0)}")
        print(f"  - 已下载图片: {stats.get('downloaded_images', 0)}")

        # === 步骤5：询问是否导出为JSON ===
        print("\n" + "=" * 60)
        print("导出数据（可选）")
        print("=" * 60)

        export_choice = input("\n是否导出数据为JSON文件？(y/n): ").strip().lower()

        if export_choice == 'y':
            output_file = f"question_{question_id}_export.json"
            if db.export_to_json(question_id, output_file):
                print(f"\n✅ 数据已导出到: {output_file}")

        print("\n✅ 所有操作完成！")

    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        # 关闭数据库连接
        db.close()

        # 关闭浏览器
        input("\n按回车键关闭浏览器...")
        crawler.close()


def query_database():
    """查询数据库的示例函数"""
    print("""
    🔍 查询数据库
    =============
    """)

    db = ZhihuDatabase('zhihu_data.db')

    # 显示所有问题
    questions = db.get_all_questions()

    if not questions:
        print("数据库中还没有数据，请先运行爬虫获取数据。")
        db.close()
        return

    print("\n已保存的问题：")
    for idx, q in enumerate(questions, 1):
        print(f"\n{idx}. {q['title']}")
        print(f"   问题ID: {q['question_id']}")
        print(f"   回答数: {q['answer_count_number']}")
        print(f"   保存时间: {q['created_at']}")

    # 选择一个问题查看详情
    choice = input("\n输入问题编号查看详情 (直接回车跳过): ").strip()

    if choice and choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(questions):
            question_id = questions[idx]['question_id']

            # 获取回答
            answers = db.get_answers(question_id)

            print(f"\n该问题有 {len(answers)} 个回答：\n")
            for i, ans in enumerate(answers[:5], 1):  # 只显示前5个
                print(f"{i}. 作者: {ans['author']}")
                print(f"   点赞: {ans['vote_count']}")
                print(f"   图片: {ans['image_count']} 张")
                print(f"   内容: {ans['content'][:100]}...")
                print()

            if len(answers) > 5:
                print(f"... 还有 {len(answers) - 5} 个回答未显示")

    db.close()


if __name__ == '__main__':
    print("选择操作：")
    print("1. 爬取数据并保存到数据库")
    print("2. 查询数据库中的数据")

    choice = input("\n请选择 (1/2): ").strip()

    if choice == '1':
        main()
    elif choice == '2':
        query_database()
    else:
        print("无效选择")

