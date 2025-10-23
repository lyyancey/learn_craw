"""
知乎数据库管理模块
使用SQLite数据库存储问题和回答信息
"""

import sqlite3
import json
from datetime import datetime
import os


class ZhihuDatabase:
    """知乎数据库管理类"""

    def __init__(self, db_name='zhihu_data.db'):
        """
        初始化数据库连接

        Args:
            db_name: 数据库文件名
        """
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()

    def connect(self):
        """连接到SQLite数据库"""
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.cursor = self.conn.cursor()
            print(f"✅ 成功连接到数据库: {self.db_name}")
        except sqlite3.Error as e:
            print(f"❌ 数据库连接失败: {e}")

    def create_tables(self):
        """创建数据表"""
        try:
            # 创建问题表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id TEXT UNIQUE NOT NULL,
                    title TEXT,
                    detail TEXT,
                    followers TEXT,
                    answer_count TEXT,
                    answer_count_number INTEGER,
                    topics TEXT,
                    url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 创建回答表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id TEXT NOT NULL,
                    author TEXT,
                    content TEXT,
                    vote_count TEXT,
                    comment_count TEXT,
                    created_time TEXT,
                    image_count INTEGER DEFAULT 0,
                    images TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (question_id) REFERENCES questions(question_id)
                )
            ''')

            # 创建图片表（可选，用于详细记录每张图片）
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS images (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    answer_id INTEGER NOT NULL,
                    image_url TEXT NOT NULL,
                    local_path TEXT,
                    downloaded BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (answer_id) REFERENCES answers(id)
                )
            ''')

            self.conn.commit()
            print("✅ 数据表创建/检查完成")

        except sqlite3.Error as e:
            print(f"❌ 创建数据表失败: {e}")

    def save_question(self, question_info):
        """
        保存问题信息

        Args:
            question_info: 问题信息字典

        Returns:
            bool: 是否保存成功
        """
        try:
            # 将话题列表转换为JSON字符串存储
            topics_json = json.dumps(question_info.get('topics', []), ensure_ascii=False)

            # 使用INSERT OR REPLACE确保不会重复插入
            self.cursor.execute('''
                INSERT OR REPLACE INTO questions 
                (question_id, title, detail, followers, answer_count, 
                 answer_count_number, topics, url, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                question_info.get('question_id', ''),
                question_info.get('title', ''),
                question_info.get('detail', ''),
                question_info.get('followers', ''),
                question_info.get('answer_count', ''),
                question_info.get('answer_count_number', 0),
                topics_json,
                question_info.get('url', ''),
                datetime.now()
            ))

            self.conn.commit()
            print(f"✅ 问题信息已保存: {question_info.get('title', 'Unknown')}")
            return True

        except sqlite3.Error as e:
            print(f"❌ 保存问题信息失败: {e}")
            return False

    def save_answer(self, question_id, answer_info):
        """
        保存单个回答信息

        Args:
            question_id: 问题ID
            answer_info: 回答信息字典

        Returns:
            int: 回答的数据库ID，失败返回None
        """
        try:
            # 将图片列表转换为JSON字符串
            images_json = json.dumps(answer_info.get('images', []), ensure_ascii=False)
            image_count = len(answer_info.get('images', []))

            self.cursor.execute('''
                INSERT INTO answers 
                (question_id, author, content, vote_count, comment_count, 
                 created_time, image_count, images, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                question_id,
                answer_info.get('author', ''),
                answer_info.get('content', ''),
                answer_info.get('vote_count', '0'),
                answer_info.get('comment_count', '0'),
                answer_info.get('created_time', ''),
                image_count,
                images_json,
                datetime.now()
            ))

            answer_id = self.cursor.lastrowid
            self.conn.commit()

            # 如果有图片，保存图片信息到images表
            if answer_info.get('images'):
                self.save_images(answer_id, answer_info['images'])

            print(f"✅ 回答已保存: {answer_info.get('author', 'Anonymous')}")
            return answer_id

        except sqlite3.Error as e:
            print(f"❌ 保存回答失败: {e}")
            return None

    def save_answers_batch(self, question_id, answers_list):
        """
        批量保存回答

        Args:
            question_id: 问题ID
            answers_list: 回答列表

        Returns:
            int: 成功保存的回答数量
        """
        success_count = 0
        for answer in answers_list:
            if self.save_answer(question_id, answer):
                success_count += 1

        print(f"✅ 批量保存完成: {success_count}/{len(answers_list)} 个回答")
        return success_count

    def save_images(self, answer_id, image_urls):
        """
        保存图片URL信息

        Args:
            answer_id: 回答的数据库ID
            image_urls: 图片URL列表

        Returns:
            bool: 是否保存成功
        """
        try:
            for img_url in image_urls:
                self.cursor.execute('''
                    INSERT INTO images (answer_id, image_url)
                    VALUES (?, ?)
                ''', (answer_id, img_url))

            self.conn.commit()
            return True

        except sqlite3.Error as e:
            print(f"❌ 保存图片信息失败: {e}")
            return False

    def update_image_download_status(self, image_url, local_path):
        """
        更新图片下载状态

        Args:
            image_url: 图片URL
            local_path: 本地保存路径
        """
        try:
            self.cursor.execute('''
                UPDATE images 
                SET local_path = ?, downloaded = 1
                WHERE image_url = ?
            ''', (local_path, image_url))

            self.conn.commit()
            return True

        except sqlite3.Error as e:
            print(f"❌ 更新图片下载状态失败: {e}")
            return False

    def get_question(self, question_id):
        """
        获取问题信息

        Args:
            question_id: 问题ID

        Returns:
            dict: 问题信息字典
        """
        try:
            self.cursor.execute('''
                SELECT * FROM questions WHERE question_id = ?
            ''', (question_id,))

            row = self.cursor.fetchone()
            if row:
                columns = [desc[0] for desc in self.cursor.description]
                question = dict(zip(columns, row))
                # 将JSON字符串转换回列表
                if question.get('topics'):
                    question['topics'] = json.loads(question['topics'])
                return question
            return None

        except sqlite3.Error as e:
            print(f"❌ 获取问题信息失败: {e}")
            return None

    def get_answers(self, question_id, limit=None):
        """
        获取问题的所有回答

        Args:
            question_id: 问题ID
            limit: 限制返回数量

        Returns:
            list: 回答列表
        """
        try:
            if limit:
                self.cursor.execute('''
                    SELECT * FROM answers WHERE question_id = ? LIMIT ?
                ''', (question_id, limit))
            else:
                self.cursor.execute('''
                    SELECT * FROM answers WHERE question_id = ?
                ''', (question_id,))

            rows = self.cursor.fetchall()
            columns = [desc[0] for desc in self.cursor.description]

            answers = []
            for row in rows:
                answer = dict(zip(columns, row))
                # 将JSON字符串转换回列表
                if answer.get('images'):
                    answer['images'] = json.loads(answer['images'])
                answers.append(answer)

            return answers

        except sqlite3.Error as e:
            print(f"❌ 获取回答列表失败: {e}")
            return []

    def get_all_questions(self):
        """
        获取所有问题列表

        Returns:
            list: 问题列表
        """
        try:
            self.cursor.execute('''
                SELECT question_id, title, answer_count_number, created_at 
                FROM questions 
                ORDER BY created_at DESC
            ''')

            rows = self.cursor.fetchall()
            columns = [desc[0] for desc in self.cursor.description]

            questions = []
            for row in rows:
                questions.append(dict(zip(columns, row)))

            return questions

        except sqlite3.Error as e:
            print(f"❌ 获取问题列表失败: {e}")
            return []

    def get_statistics(self):
        """
        获取数据库统计信息

        Returns:
            dict: 统计信息
        """
        try:
            stats = {}

            # 问题总数
            self.cursor.execute('SELECT COUNT(*) FROM questions')
            stats['total_questions'] = self.cursor.fetchone()[0]

            # 回答总数
            self.cursor.execute('SELECT COUNT(*) FROM answers')
            stats['total_answers'] = self.cursor.fetchone()[0]

            # 图片总数
            self.cursor.execute('SELECT COUNT(*) FROM images')
            stats['total_images'] = self.cursor.fetchone()[0]

            # 已下载的图片数
            self.cursor.execute('SELECT COUNT(*) FROM images WHERE downloaded = 1')
            stats['downloaded_images'] = self.cursor.fetchone()[0]

            return stats

        except sqlite3.Error as e:
            print(f"❌ 获取统计信息失败: {e}")
            return {}

    def search_answers_by_keyword(self, keyword):
        """
        按关键词搜索回答

        Args:
            keyword: 搜索关键词

        Returns:
            list: 匹配的回答列表
        """
        try:
            self.cursor.execute('''
                SELECT a.*, q.title as question_title
                FROM answers a
                JOIN questions q ON a.question_id = q.question_id
                WHERE a.content LIKE ? OR a.author LIKE ?
                ORDER BY a.created_at DESC
            ''', (f'%{keyword}%', f'%{keyword}%'))

            rows = self.cursor.fetchall()
            columns = [desc[0] for desc in self.cursor.description]

            results = []
            for row in rows:
                result = dict(zip(columns, row))
                if result.get('images'):
                    result['images'] = json.loads(result['images'])
                results.append(result)

            return results

        except sqlite3.Error as e:
            print(f"❌ 搜索失败: {e}")
            return []

    def delete_question(self, question_id):
        """
        删除问题及其所有回答

        Args:
            question_id: 问题ID

        Returns:
            bool: 是否删除成功
        """
        try:
            # 先删除相关的图片记录
            self.cursor.execute('''
                DELETE FROM images 
                WHERE answer_id IN (
                    SELECT id FROM answers WHERE question_id = ?
                )
            ''', (question_id,))

            # 删除回答
            self.cursor.execute('DELETE FROM answers WHERE question_id = ?', (question_id,))

            # 删除问题
            self.cursor.execute('DELETE FROM questions WHERE question_id = ?', (question_id,))

            self.conn.commit()
            print(f"✅ 问题及相关数据已删除: {question_id}")
            return True

        except sqlite3.Error as e:
            print(f"❌ 删除失败: {e}")
            return False

    def export_to_json(self, question_id, output_file):
        """
        导出问题和回答为JSON文件

        Args:
            question_id: 问题ID
            output_file: 输出文件路径

        Returns:
            bool: 是否导出成功
        """
        try:
            question = self.get_question(question_id)
            answers = self.get_answers(question_id)

            data = {
                'question': question,
                'answers': answers,
                'total_answers': len(answers)
            }

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"✅ 数据已导出到: {output_file}")
            return True

        except Exception as e:
            print(f"❌ 导出失败: {e}")
            return False

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            print("✅ 数据库连接已关闭")


# 测试和演示代码
if __name__ == '__main__':
    print("""
    📊 知乎数据库管理系统
    ====================
    本模块提供数据库操作功能，用于存储和管理爬取的知乎数据
    """)

    # 创建数据库实例
    db = ZhihuDatabase('zhihu_data.db')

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

    db.close()

