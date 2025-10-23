"""
知乎爬虫主程序
============
整合登录、爬取和数据库存储功能

使用说明：
1. 首次运行会要求手动登录知乎
2. 登录后自动保存Cookie，下次无需重新登录
3. 爬取的数据自动保存到MySQL数据库

作者：Learn Crawler
日期：2025-10-23
"""

import os
import json
from crawler import ZhihuCrawler
from database import DatabaseManager, DatabaseConfig


def main():
    """主程序入口"""
    print("""
    ╔═══════════════════════════════════════╗
    ║     知乎爬虫 + MySQL数据库存储        ║
    ║     Zhihu Crawler with MySQL          ║
    ╚═══════════════════════════════════════╝
    
    功能：
    1. 爬取知乎问题详情
    2. 爬取问题的所有回答
    3. 下载回答中的图片
    4. 保存数据到MySQL数据库
    """)

    # === 步骤1：加载数据库配置 ===
    print("\n" + "=" * 60)
    print("步骤1：连接数据库")
    print("=" * 60)

    try:
        # 尝试从配置文件加载
        db_config = DatabaseConfig.load_from_file('db_config.json')
        print("✅ 配置文件加载成功")
    except FileNotFoundError:
        print("⚠️  未找到配置文件，使用默认配置")
        db_config = DatabaseConfig.DEFAULT_CONFIG
        # 保存默认配置
        DatabaseConfig.save_to_file(db_config)
        print("✅ 已创建默认配置文件 db_config.json")
        print("⚠️  请修改配置文件中的密码后重新运行")
        return

    # 创建数据库连接
    try:
        db = DatabaseManager(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database'],
            charset=db_config.get('charset', 'utf8mb4')
        )
    except Exception as e:
        print(f"\n❌ 数据库连接失败: {e}")
        print("\n请检查：")
        print("1. MySQL服务是否已启动")
        print("2. db_config.json 中的配置是否正确")
        print("3. 数据库是否已创建（运行 python setup_mysql.py 初始化）")
        return

    # === 步骤2：创建爬虫实例并启动 ===
    print("\n" + "=" * 60)
    print("步骤2：启动爬虫")
    print("=" * 60)

    # 创建爬虫实例
    crawler = ZhihuCrawler()

    try:
        # 启动浏览器并加载登录状态
        crawler.start()

        # === 步骤3：输入要爬取的问题ID ===
        print("\n" + "=" * 60)
        print("步骤3：选择要爬取的问题")
        print("=" * 60)

        print("\n请输入知乎问题ID（或直接回车使用默认示例）：")
        print("提示：从URL中获取ID")
        print("例如：https://www.zhihu.com/question/19550225")
        print("     问题ID就是：19550225")

        question_id = input("\n问题ID: ").strip()
        if not question_id:
            question_id = '1960311173875495094'  # 默认示例
            print(f"使用默认问题ID: {question_id}")

        # 询问要获取多少个回答
        max_count_input = input("\n要获取多少个回答？(直接回车获取所有): ").strip()
        max_count = int(max_count_input) if max_count_input else None

        # === 步骤4：获取并保存问题详情 ===
        print("\n" + "=" * 60)
        print("步骤4：获取问题详情")
        print("=" * 60)

        question_info = crawler.get_question_detail(question_id)

        if question_info:
            # 保存问题到数据库
            db.save_question(question_info)
            print(f"\n✅ 问题已保存到MySQL数据库")
        else:
            print("\n❌ 获取问题信息失败")
            return

        # === 步骤5：获取并保存回答列表 ===
        print("\n" + "=" * 60)
        print("步骤5：获取回答列表")
        print("=" * 60)

        answers = crawler.get_answers(question_id, max_count=max_count)

        if answers:
            print(f"\n共获取到 {len(answers)} 个回答")

            # 批量保存回答到数据库
            saved_count = db.save_answers_batch(question_id, answers)
            print(f"\n✅ 成功保存 {saved_count} 个回答到MySQL数据库")

            # 统计图片数量
            total_images = sum(len(ans.get('images', [])) for ans in answers)
            print(f"✅ 共包含 {total_images} 张图片信息")

            # === 步骤6：询问是否下载图片 ===
            if total_images > 0:
                print("\n" + "=" * 60)
                print("步骤6：下载图片（可选）")
                print("=" * 60)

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
                                    # 获取文件大小
                                    file_size = None
                                    if os.path.exists(local_path):
                                        file_size = os.path.getsize(local_path)

                                    db.update_image_download_status(img_url, local_path, file_size)

                    print("\n✅ 图片下载完成！")
                else:
                    print("\n跳过图片下载")

        else:
            print("\n❌ 未获取到回答")

        # === 步骤7：显示统计信息 ===
        print("\n" + "=" * 60)
        print("数据库统计信息")
        print("=" * 60)

        stats = db.get_statistics()
        print(f"\n📊 当前MySQL数据库包含：")
        print(f"  - 问题总数: {stats.get('total_questions', 0)}")
        print(f"  - 回答总数: {stats.get('total_answers', 0)}")
        print(f"  - 图片总数: {stats.get('total_images', 0)}")
        print(f"  - 已下载图片: {stats.get('downloaded_images', 0)}")

        # === 步骤8：询问是否导出为JSON ===
        print("\n" + "=" * 60)
        print("导出数据（可选）")
        print("=" * 60)

        export_choice = input("\n是否导出数据为JSON文件？(y/n): ").strip().lower()

        if export_choice == 'y':
            output_file = f"question_{question_id}_export.json"
            if db.export_to_json(question_id, output_file):
                print(f"\n✅ 数据已导出到: {output_file}")

        print("\n" + "=" * 60)
        print("✅ 所有操作完成！")
        print("=" * 60)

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
    """查询数据库中的数据"""
    print("""
    🔍 查询MySQL数据库
    ==================
    """)

    # 加载配置
    try:
        db_config = DatabaseConfig.load_from_file('db_config.json')
    except:
        print("❌ 无法加载配置文件 db_config.json")
        return

    try:
        # 连接数据库
        db = DatabaseManager(**db_config)
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return

    # 显示所有问题
    questions = db.get_all_questions()

    if not questions:
        print("数据库中还没有数据，请先运行主程序爬取数据。")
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

            # 查询回答
            sql = "SELECT * FROM answers WHERE question_id = %s"
            db.cursor.execute(sql, (question_id,))
            answers = db.cursor.fetchall()

            print(f"\n该问题有 {len(answers)} 个回答：\n")
            for i, ans in enumerate(answers[:5], 1):  # 只显示前5个
                print(f"{i}. 作者: {ans['author']}")
                print(f"   点赞: {ans['vote_count']}")
                print(f"   图片: {ans['image_count']} 张")
                content = ans['content'][:100] + '...' if len(ans['content']) > 100 else ans['content']
                print(f"   内容: {content}")
                print()

            if len(answers) > 5:
                print(f"... 还有 {len(answers) - 5} 个回答未显示")

    db.close()


if __name__ == '__main__':
    print("╔═══════════════════════════════════════╗")
    print("║         知乎爬虫系统菜单              ║")
    print("╚═══════════════════════════════════════╝")
    print("\n选择操作：")
    print("1. 爬取数据并保存到MySQL数据库")
    print("2. 查询数据库中的数据")

    choice = input("\n请选择 (1/2): ").strip()

    if choice == '1':
        main()
    elif choice == '2':
        query_database()
    else:
        print("无效选择")

