"""
MySQL数据库快速初始化脚本
=======================
一键创建数据库、表结构，并保存配置

使用方法：
    python init_database.py

作者：Learn Crawler
日期：2025-10-23
"""

from database import DatabaseManager, DatabaseConfig
import json
import os


def init_mysql():
    """初始化MySQL数据库"""
    print("""
    ╔═══════════════════════════════════════╗
    ║     MySQL数据库初始化工具             ║
    ║     Database Initialization Tool      ║
    ╚═══════════════════════════════════════╝
    
    本工具将帮助你：
    1. 创建数据库
    2. 创建表结构
    3. 保存配置文件
    """)

    # === 步骤1：获取数据库配置 ===
    print("\n请输入MySQL数据库配置：")

    host = input("主机地址 [localhost]: ").strip() or 'localhost'
    port = input("端口 [3306]: ").strip() or '3306'
    user = input("用户名 [root]: ").strip() or 'root'
    password = input("密码: ").strip()
    database = input("数据库名 [zhihu_crawler]: ").strip() or 'zhihu_crawler'

    config = {
        'host': host,
        'port': int(port),
        'user': user,
        'password': password,
        'database': database,
        'charset': 'utf8mb4'
    }

    try:
        # === 步骤2：创建数据库 ===
        print("\n" + "=" * 60)
        print("步骤1：创建数据库")
        print("=" * 60)

        import pymysql

        # 先连接到MySQL服务器（不指定数据库）
        temp_conn = pymysql.connect(
            host=config['host'],
            port=config['port'],
            user=config['user'],
            password=config['password'],
            charset=config['charset']
        )
        temp_cursor = temp_conn.cursor()

        # 创建数据库
        temp_cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{config['database']}` "
            f"DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        temp_conn.commit()
        print(f"✅ 数据库 '{config['database']}' 已创建")

        temp_cursor.close()
        temp_conn.close()

        # === 步骤3：创建表结构 ===
        print("\n" + "=" * 60)
        print("步骤2：创建表结构")
        print("=" * 60)

        # 连接到指定数据库
        db = DatabaseManager(**config)

        # 执行建表SQL
        sql_file = 'zhihu_database_schema.sql'
        if os.path.exists(sql_file):
            print(f"\n正在执行 {sql_file}...")

            # 读取SQL文件
            with open(sql_file, 'r', encoding='utf-8') as f:
                sql_content = f.read()

            # 分割并执行每条SQL语句
            statements = sql_content.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement and not statement.startswith('--') and not statement.startswith('CREATE OR REPLACE VIEW'):
                    try:
                        db.cursor.execute(statement)
                    except Exception as e:
                        if 'already exists' not in str(e):
                            print(f"⚠️ 执行SQL出错: {e}")

            db.conn.commit()
            print("✅ 表结构创建完成")
        else:
            print(f"⚠️ 未找到SQL文件: {sql_file}")
            print("手动创建表结构...")
            create_tables_manually(db)

        # === 步骤4：保存配置文件 ===
        print("\n" + "=" * 60)
        print("步骤3：保存配置文件")
        print("=" * 60)

        DatabaseConfig.save_to_file(config, 'db_config.json')
        print("✅ 配置已保存到 db_config.json")

        # === 步骤5：验证安装 ===
        print("\n" + "=" * 60)
        print("步骤4：验证安装")
        print("=" * 60)

        stats = db.get_statistics()
        print(f"\n✅ 数据库初始化成功！")
        print(f"\n当前数据库统计：")
        print(f"  - 问题总数: {stats.get('total_questions', 0)}")
        print(f"  - 回答总数: {stats.get('total_answers', 0)}")
        print(f"  - 图片总数: {stats.get('total_images', 0)}")

        db.close()

        print("\n" + "=" * 60)
        print("✅ 初始化完成！")
        print("=" * 60)
        print("\n现在你可以运行以下命令开始爬取：")
        print("  python main.py")

    except Exception as e:
        print(f"\n❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()

        print("\n请检查：")
        print("1. MySQL服务是否已启动")
        print("2. 用户名和密码是否正确")
        print("3. 是否安装了pymysql: pip install pymysql")


def create_tables_manually(db):
    """手动创建表结构（如果SQL文件不存在）"""
    try:
        # 创建问题表
        db.cursor.execute('''
            CREATE TABLE IF NOT EXISTS `questions` (
                `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                `question_id` VARCHAR(50) NOT NULL,
                `title` VARCHAR(500) DEFAULT NULL,
                `detail` TEXT DEFAULT NULL,
                `followers` VARCHAR(50) DEFAULT NULL,
                `answer_count` VARCHAR(50) DEFAULT NULL,
                `answer_count_number` INT DEFAULT 0,
                `topics` JSON DEFAULT NULL,
                `url` VARCHAR(500) DEFAULT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                PRIMARY KEY (`id`),
                UNIQUE KEY `uk_question_id` (`question_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        ''')

        # 创建回答表
        db.cursor.execute('''
            CREATE TABLE IF NOT EXISTS `answers` (
                `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                `question_id` VARCHAR(50) NOT NULL,
                `author` VARCHAR(200) DEFAULT NULL,
                `content` MEDIUMTEXT DEFAULT NULL,
                `vote_count` VARCHAR(50) DEFAULT NULL,
                `comment_count` VARCHAR(50) DEFAULT NULL,
                `created_time` VARCHAR(100) DEFAULT NULL,
                `image_count` INT DEFAULT 0,
                `images` JSON DEFAULT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                PRIMARY KEY (`id`),
                KEY `idx_question_id` (`question_id`),
                CONSTRAINT `fk_answers_question` FOREIGN KEY (`question_id`) 
                    REFERENCES `questions` (`question_id`) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        ''')

        # 创建图片表
        db.cursor.execute('''
            CREATE TABLE IF NOT EXISTS `images` (
                `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                `answer_id` BIGINT UNSIGNED NOT NULL,
                `image_url` VARCHAR(1000) NOT NULL,
                `local_path` VARCHAR(500) DEFAULT NULL,
                `downloaded` TINYINT(1) DEFAULT 0,
                `file_size` BIGINT DEFAULT NULL,
                `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (`id`),
                KEY `idx_answer_id` (`answer_id`),
                CONSTRAINT `fk_images_answer` FOREIGN KEY (`answer_id`) 
                    REFERENCES `answers` (`id`) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        ''')

        db.conn.commit()
        print("✅ 表结构创建成功")

    except Exception as e:
        print(f"❌ 创建表失败: {e}")
        raise


if __name__ == '__main__':
    init_mysql()

