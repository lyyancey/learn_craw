"""
知乎MySQL数据库管理模块
======================
功能：
1. 连接MySQL数据库
2. 保存问题和回答到数据库
3. 查询和统计数据
4. 导出数据

作者：Learn Crawler
日期：2025-10-23
"""

import pymysql
import json
from datetime import datetime
from typing import Dict, List, Optional, Any


class DatabaseManager:
    """
    数据库管理类

    封装了所有数据库操作，包括：
    - 连接管理
    - 数据保存
    - 数据查询
    - 统计分析
    """

    def __init__(self, host='localhost', port=3306, user='root',
                 password='', database='zhihu_crawler', charset='utf8mb4'):
        """
        初始化数据库连接

        Args:
            host (str): MySQL服务器地址
            port (int): MySQL端口号
            user (str): 数据库用户名
            password (str): 数据库密码
            database (str): 数据库名称
            charset (str): 字符集，默认utf8mb4（支持emoji）
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.charset = charset
        self.conn = None  # 数据库连接对象
        self.cursor = None  # 游标对象

        # 连接数据库
        self.connect()

    def connect(self):
        """
        连接到MySQL数据库

        使用DictCursor使查询结果返回字典格式，更方便使用
        """
        try:
            # 创建数据库连接
            self.conn = pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset=self.charset,
                cursorclass=pymysql.cursors.DictCursor,  # 返回字典格式
                autocommit=False  # 手动提交事务
            )

            # 创建游标
            self.cursor = self.conn.cursor()

            print(f"✅ 成功连接到MySQL数据库: {self.database}")

        except pymysql.Error as e:
            print(f"❌ 数据库连接失败: {e}")
            raise

    def save_question(self, question_info: Dict[str, Any]) -> bool:
        """
        保存问题信息到数据库

        Args:
            question_info (dict): 问题信息字典

        Returns:
            bool: 是否保存成功
        """
        try:
            # 将话题列表转换为JSON字符串存储
            topics_json = json.dumps(question_info.get('topics', []), ensure_ascii=False)

            # SQL语句：使用ON DUPLICATE KEY UPDATE实现"有则更新，无则插入"
            sql = """
                INSERT INTO questions 
                (question_id, title, detail, followers, answer_count, 
                 answer_count_number, topics, url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title),
                    detail = VALUES(detail),
                    followers = VALUES(followers),
                    answer_count = VALUES(answer_count),
                    answer_count_number = VALUES(answer_count_number),
                    topics = VALUES(topics),
                    url = VALUES(url),
                    updated_at = CURRENT_TIMESTAMP
            """

            # 执行SQL语句
            self.cursor.execute(sql, (
                question_info.get('question_id', ''),
                question_info.get('title', ''),
                question_info.get('detail', ''),
                question_info.get('followers', ''),
                question_info.get('answer_count', ''),
                question_info.get('answer_count_number', 0),
                topics_json,
                question_info.get('url', '')
            ))

            # 提交事务
            self.conn.commit()

            print(f"✅ 问题已保存: {question_info.get('title', 'Unknown')}")
            return True

        except pymysql.Error as e:
            print(f"❌ 保存问题失败: {e}")
            # 回滚事务
            self.conn.rollback()
            return False

    def save_answer(self, question_id: str, answer_info: Dict[str, Any]) -> Optional[int]:
        """
        保存单个回答到数据库

        Args:
            question_id (str): 问题ID
            answer_info (dict): 回答信息字典

        Returns:
            int: 回答的数据库ID，失败返回None
        """
        try:
            # 将图片列表转换为JSON字符串
            images_json = json.dumps(answer_info.get('images', []), ensure_ascii=False)
            image_count = len(answer_info.get('images', []))

            # SQL插入语句
            sql = """
                INSERT INTO answers 
                (question_id, author, content, vote_count, comment_count, 
                 created_time, image_count, images)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            # 执行SQL
            self.cursor.execute(sql, (
                question_id,
                answer_info.get('author', ''),
                answer_info.get('content', ''),
                answer_info.get('vote_count', '0'),
                answer_info.get('comment_count', '0'),
                answer_info.get('created_time', ''),
                image_count,
                images_json
            ))

            # 获取刚插入记录的ID
            answer_id = self.cursor.lastrowid

            # 提交事务
            self.conn.commit()

            # 如果有图片，保存图片信息到images表
            if answer_info.get('images'):
                self.save_images(answer_id, answer_info['images'])

            print(f"✅ 回答已保存: {answer_info.get('author', 'Anonymous')}")
            return answer_id

        except pymysql.Error as e:
            print(f"❌ 保存回答失败: {e}")
            self.conn.rollback()
            return None

    def save_answers_batch(self, question_id: str, answers_list: List[Dict[str, Any]]) -> int:
        """
        批量保存多个回答

        Args:
            question_id (str): 问题ID
            answers_list (list): 回答列表

        Returns:
            int: 成功保存的回答数量
        """
        success_count = 0

        # 遍历所有回答，逐个保存
        for answer in answers_list:
            if self.save_answer(question_id, answer):
                success_count += 1

        print(f"✅ 批量保存完成: {success_count}/{len(answers_list)} 个回答")
        return success_count

    def save_images(self, answer_id: int, image_urls: List[str]) -> bool:
        """
        保存图片URL信息到images表

        Args:
            answer_id (int): 回答的数据库ID
            image_urls (list): 图片URL列表

        Returns:
            bool: 是否保存成功
        """
        try:
            # SQL插入语句
            sql = "INSERT INTO images (answer_id, image_url) VALUES (%s, %s)"

            # 遍历所有图片URL，插入数据库
            for img_url in image_urls:
                self.cursor.execute(sql, (answer_id, img_url))

            # 提交事务
            self.conn.commit()
            return True

        except pymysql.Error as e:
            print(f"❌ 保存图片信息失败: {e}")
            self.conn.rollback()
            return False

    def update_image_download_status(self, image_url: str, local_path: str,
                                     file_size: int = None) -> bool:
        """
        更新图片的下载状态

        Args:
            image_url (str): 图片URL
            local_path (str): 本地保存路径
            file_size (int): 文件大小（字节）

        Returns:
            bool: 是否更新成功
        """
        try:
            # SQL更新语句
            sql = """
                UPDATE images 
                SET local_path = %s, downloaded = 1, file_size = %s
                WHERE image_url = %s
            """

            self.cursor.execute(sql, (local_path, file_size, image_url))
            self.conn.commit()
            return True

        except pymysql.Error as e:
            print(f"❌ 更新图片状态失败: {e}")
            self.conn.rollback()
            return False

    def get_statistics(self) -> Dict[str, int]:
        """
        获取数据库统计信息

        Returns:
            dict: 统计信息字典
        """
        try:
            stats = {}

            # 统计问题总数
            self.cursor.execute('SELECT COUNT(*) as count FROM questions')
            stats['total_questions'] = self.cursor.fetchone()['count']

            # 统计回答总数
            self.cursor.execute('SELECT COUNT(*) as count FROM answers')
            stats['total_answers'] = self.cursor.fetchone()['count']

            # 统计图片总数
            self.cursor.execute('SELECT COUNT(*) as count FROM images')
            stats['total_images'] = self.cursor.fetchone()['count']

            # 统计已下载的图片数
            self.cursor.execute('SELECT COUNT(*) as count FROM images WHERE downloaded = 1')
            stats['downloaded_images'] = self.cursor.fetchone()['count']

            return stats

        except pymysql.Error as e:
            print(f"❌ 获取统计信息失败: {e}")
            return {}

    def get_all_questions(self) -> List[Dict[str, Any]]:
        """
        获取所有问题列表

        Returns:
            list: 问题列表
        """
        try:
            sql = """
                SELECT question_id, title, answer_count_number, created_at 
                FROM questions 
                ORDER BY created_at DESC
            """
            self.cursor.execute(sql)
            return self.cursor.fetchall()

        except pymysql.Error as e:
            print(f"❌ 获取问题列表失败: {e}")
            return []

    def export_to_json(self, question_id: str, output_file: str) -> bool:
        """
        导出问题和回答为JSON文件

        Args:
            question_id (str): 问题ID
            output_file (str): 输出文件路径

        Returns:
            bool: 是否导出成功
        """
        try:
            # 获取问题信息
            self.cursor.execute('SELECT * FROM questions WHERE question_id = %s', (question_id,))
            question = self.cursor.fetchone()

            # 获取回答列表
            self.cursor.execute('SELECT * FROM answers WHERE question_id = %s', (question_id,))
            answers = self.cursor.fetchall()

            # 转换datetime对象为字符串
            if question:
                for key in ['created_at', 'updated_at']:
                    if key in question and question[key]:
                        question[key] = str(question[key])
                # 转换JSON字段
                if question.get('topics'):
                    question['topics'] = json.loads(question['topics'])

            for answer in answers:
                for key in ['created_at', 'updated_at']:
                    if key in answer and answer[key]:
                        answer[key] = str(answer[key])
                # 转换JSON字段
                if answer.get('images'):
                    answer['images'] = json.loads(answer['images'])

            # 组装数据
            data = {
                'question': question,
                'answers': answers,
                'total_answers': len(answers)
            }

            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"✅ 数据已导出到: {output_file}")
            return True

        except Exception as e:
            print(f"❌ 导出失败: {e}")
            return False

    def close(self):
        """
        关闭数据库连接

        释放游标和连接资源
        """
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
            print("✅ 数据库连接已关闭")


# =============================================================================
# 配置管理
# =============================================================================

class DatabaseConfig:
    """数据库配置管理类"""

    # 默认配置
    DEFAULT_CONFIG = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': '',
        'database': 'zhihu_crawler',
        'charset': 'utf8mb4'
    }

    @classmethod
    def load_from_file(cls, config_file='db_config.json'):
        """
        从配置文件加载数据库配置

        Args:
            config_file (str): 配置文件路径

        Returns:
            dict: 配置字典
        """
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return cls.DEFAULT_CONFIG

    @classmethod
    def save_to_file(cls, config, config_file='db_config.json'):
        """
        保存配置到文件

        Args:
            config (dict): 配置字典
            config_file (str): 配置文件路径
        """
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)


# =============================================================================
# 测试代码
# =============================================================================

if __name__ == '__main__':
    print("""
    📊 MySQL数据库管理模块测试
    =========================
    """)

    # 提示用户输入数据库配置
    print("请输入MySQL数据库配置（直接回车使用默认值）：")

    host = input("主机地址 [localhost]: ").strip() or 'localhost'
    port = input("端口 [3306]: ").strip() or '3306'
    user = input("用户名 [root]: ").strip() or 'root'
    password = input("密码: ").strip()
    database = input("数据库名 [zhihu_crawler]: ").strip() or 'zhihu_crawler'

    try:
        # 创建数据库管理器实例
        db = DatabaseManager(
            host=host,
            port=int(port),
            user=user,
            password=password,
            database=database
        )

        # 显示统计信息
        print("\n当前数据库统计：")
        stats = db.get_statistics()
        print(f"  问题总数: {stats.get('total_questions', 0)}")
        print(f"  回答总数: {stats.get('total_answers', 0)}")
        print(f"  图片总数: {stats.get('total_images', 0)}")
        print(f"  已下载图片: {stats.get('downloaded_images', 0)}")

        # 显示所有问题
        questions = db.get_all_questions()
        if questions:
            print("\n已保存的问题：")
            for q in questions:
                print(f"  - {q['title']} ({q['answer_count_number']} 个回答)")
        else:
            print("\n数据库中还没有数据")

        db.close()

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n请确保：")
        print("1. MySQL服务已启动")
        print("2. 数据库配置正确")
        print("3. 已安装pymysql: pip install pymysql")
        print("4. 已运行setup_mysql.py创建数据库和表")

