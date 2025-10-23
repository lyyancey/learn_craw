# 🎓 知乎爬虫项目 (Zhihu Crawler)

一个功能完整、代码清晰的知乎爬虫学习项目，支持登录管理、数据爬取、图片下载和MySQL存储。

## 📚 项目简介

本项目是一个完整的网络爬虫实战案例，包含：
- ✅ Selenium自动化登录管理
- ✅ Cookie持久化存储
- ✅ 动态页面内容爬取（自动滚动加载）
- ✅ 图片批量下载
- ✅ MySQL数据库存储
- ✅ 完整的中文注释

## 🏗️ 项目结构

```
learn_craw/
│
├── 核心模块
│   ├── login_manager.py          # 登录管理模块
│   ├── crawler.py                # 爬虫核心模块
│   ├── database.py               # 数据库管理模块
│   └── main.py                   # 主程序入口
│
├── 配置和数据
│   ├── db_config.json            # 数据库配置文件
│   ├── zhihu_cookies.json        # 登录Cookie（自动生成）
│   └── zhihu_database_schema.sql # MySQL建表SQL
│
├── 工具脚本
│   └── init_database.py          # 数据库初始化工具
│
└── 数据目录
    └── zhihu_images/             # 下载的图片目录
```

## 🛠️ 环境准备

### 1. Python依赖

```bash
pip install selenium beautifulsoup4 requests pymysql
```

### 2. Chrome浏览器驱动

下载并安装与Chrome浏览器版本匹配的ChromeDriver：
- 下载地址：https://chromedriver.chromium.org/
- 将 `chromedriver.exe` 添加到系统PATH环境变量

### 3. MySQL数据库

确保已安装MySQL 8.0或更高版本，并启动服务。

## 🚀 快速开始

### 第一步：初始化数据库

```bash
python init_database.py
```

按提示输入MySQL配置信息：
- 主机地址（默认localhost）
- 端口（默认3306）
- 用户名（默认root）
- 密码
- 数据库名（默认zhihu_crawler）

程序会自动：
1. 创建数据库
2. 创建表结构
3. 保存配置到 `db_config.json`

### 第二步：运行主程序

```bash
python main.py
```

选择 `1. 爬取数据并保存到MySQL数据库`

**首次运行流程：**
1. 浏览器自动打开知乎登录页
2. 手动完成登录（输入手机号、验证码）
3. 登录成功后按回车键
4. 程序自动保存Cookie
5. 输入要爬取的问题ID
6. 自动爬取并保存数据

**后续运行：**
- 自动加载已保存的Cookie，无需重新登录

## 💡 核心模块说明

### 1. `login_manager.py` - 登录管理模块

```python
from login_manager import ZhihuLoginManager

# 创建登录管理器
login_mgr = ZhihuLoginManager('zhihu_cookies.json')

# 启动浏览器
login_mgr.setup_driver()

# 手动登录（首次使用）
if login_mgr.manual_login():
    # 保存Cookie
    login_mgr.save_cookies()

# 加载已保存的Cookie
cookies = login_mgr.load_cookies()

# 关闭浏览器
login_mgr.close()
```

**主要功能：**
- `setup_driver()` - 配置并启动Chrome浏览器
- `manual_login()` - 手动登录（需要用户输入验证码）
- `save_cookies()` - 保存Cookie到文件
- `load_cookies()` - 从文件加载Cookie
- `close()` - 关闭浏览器

### 2. `crawler.py` - 爬虫核心模块

```python
from crawler import ZhihuCrawler

# 创建爬虫实例
crawler = ZhihuCrawler()

# 启动并加载登录状态
crawler.start()

# 获取问题详情
question = crawler.get_question_detail('1960311173875495094')

# 获取回答列表（最多10个）
answers = crawler.get_answers('1960311173875495094', max_count=10)

# 下载单个回答的图片
crawler.download_answer_images(answers[0], save_dir='zhihu_images')

# 批量下载所有图片
crawler.download_all_images('1960311173875495094', max_answers=5)

# 关闭浏览器
crawler.close()
```

**主要功能：**
- `start()` - 启动浏览器并加载登录状态
- `get_question_detail(question_id)` - 获取问题详情
- `get_answers(question_id, max_count)` - 获取回答列表（支持自动滚动）
- `download_answer_images(answer, save_dir)` - 下载回答中的图片
- `download_all_images(question_id, save_dir, max_answers)` - 批量下载

### 3. `database.py` - 数据库管理模块

```python
from database import DatabaseManager

# 创建数据库管理器
db = DatabaseManager(
    host='localhost',
    user='root',
    password='your_password',
    database='zhihu_crawler'
)

# 保存问题
db.save_question(question_info)

# 批量保存回答
db.save_answers_batch(question_id, answers_list)

# 更新图片下载状态
db.update_image_download_status(img_url, local_path, file_size)

# 获取统计信息
stats = db.get_statistics()

# 导出为JSON
db.export_to_json(question_id, 'output.json')

# 关闭连接
db.close()
```

**主要功能：**
- `save_question(question_info)` - 保存问题信息
- `save_answer(question_id, answer_info)` - 保存单个回答
- `save_answers_batch(question_id, answers_list)` - 批量保存回答
- `update_image_download_status(url, path, size)` - 更新图片下载状态
- `get_statistics()` - 获取数据库统计信息
- `export_to_json(question_id, output_file)` - 导出数据为JSON

### 4. `main.py` - 主程序

整合所有功能，提供完整的工作流程：
1. 连接数据库
2. 启动爬虫
3. 获取问题详情
4. 获取回答列表
5. 下载图片（可选）
6. 显示统计信息
7. 导出数据（可选）

## 📊 数据库表结构

### questions 表 - 问题信息

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| question_id | VARCHAR(50) | 知乎问题ID（唯一） |
| title | VARCHAR(500) | 问题标题 |
| detail | TEXT | 问题描述 |
| followers | VARCHAR(50) | 关注人数 |
| answer_count | VARCHAR(50) | 回答数（文本） |
| answer_count_number | INT | 回答数（数字） |
| topics | JSON | 话题标签 |
| url | VARCHAR(500) | 问题URL |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### answers 表 - 回答信息

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| question_id | VARCHAR(50) | 关联的问题ID（外键） |
| author | VARCHAR(200) | 回答作者 |
| content | MEDIUMTEXT | 回答内容 |
| vote_count | VARCHAR(50) | 点赞数 |
| comment_count | VARCHAR(50) | 评论数 |
| created_time | VARCHAR(100) | 发布时间 |
| image_count | INT | 图片数量 |
| images | JSON | 图片URL列表 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### images 表 - 图片信息

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| answer_id | BIGINT | 关联的回答ID（外键） |
| image_url | VARCHAR(1000) | 图片URL |
| local_path | VARCHAR(500) | 本地保存路径 |
| downloaded | TINYINT(1) | 是否已下载 |
| file_size | BIGINT | 文件大小（字节） |
| created_at | TIMESTAMP | 创建时间 |

## 🎯 使用案例

### 案例1：爬取热门问题

```python
from crawler import ZhihuCrawler
from database import DatabaseManager, DatabaseConfig

# 加载配置
db_config = DatabaseConfig.load_from_file('db_config.json')

# 创建实例
crawler = ZhihuCrawler()
db = DatabaseManager(**db_config)

# 启动
crawler.start()

# 爬取问题
question_id = '19550225'  # 替换为你想爬的问题ID
question = crawler.get_question_detail(question_id)
answers = crawler.get_answers(question_id, max_count=20)

# 保存到数据库
db.save_question(question)
db.save_answers_batch(question_id, answers)

# 关闭
db.close()
crawler.close()
```

### 案例2：查询数据库

```bash
python main.py
```

选择 `2. 查询数据库中的数据`

### 案例3：批量下载图片

```python
from crawler import ZhihuCrawler

crawler = ZhihuCrawler()
crawler.start()

# 下载问题的所有图片
crawler.download_all_images(
    question_id='1960311173875495094',
    save_dir='zhihu_images',
    max_answers=10  # 只下载前10个回答的图片
)

crawler.close()
```

## ❓ 常见问题

### Q1: 如何找到知乎问题的ID？

**A:** 从URL中提取：
```
https://www.zhihu.com/question/19550225
                                ^^^^^^^^
                                这就是ID
```

### Q2: Cookie失效怎么办？

**A:** 重新运行程序，会提示手动登录。登录成功后会自动保存新的Cookie。

### Q3: 为什么只能获取部分回答？

**A:** 程序已实现自动滚动加载，但如果回答特别多（几百个），可能需要较长时间。可以设置 `max_count` 参数限制数量。

### Q4: 如何修改数据库配置？

**A:** 编辑 `db_config.json` 文件：
```json
{
  "host": "localhost",
  "port": 3306,
  "user": "root",
  "password": "your_password",
  "database": "zhihu_crawler",
  "charset": "utf8mb4"
}
```

### Q5: 程序运行很慢怎么办？

**A:** 原因和优化方案：
- **滚动加载慢**：知乎采用懒加载，需要逐步滚动
- **图片下载慢**：取决于网络速度
- **优化建议**：限制获取数量（设置 `max_count` 参数）

## ⚠️ 注意事项

### 法律和道德规范
1. **仅用于学习**：本项目仅供学习爬虫技术
2. **尊重版权**：爬取的内容版权归原作者所有
3. **遵守协议**：遵守知乎的robots.txt
4. **控制频率**：避免高频请求

### 技术限制
1. **Cookie有效期**：定期需要重新登录
2. **反爬机制**：知乎可能更新反爬策略
3. **页面结构变化**：如果知乎修改页面结构，代码需要相应调整

## 📝 代码特点

1. **完整注释**：每个函数、每行关键代码都有中文注释
2. **模块化设计**：功能分离，易于维护和扩展
3. **错误处理**：完善的异常捕获和提示
4. **清晰命名**：变量和函数命名符合Python规范
5. **类型提示**：使用类型注解，代码更清晰

## 🔧 技术栈

- **Python 3.x** - 编程语言
- **Selenium** - 浏览器自动化
- **BeautifulSoup4** - HTML解析
- **Requests** - HTTP请求
- **PyMySQL** - MySQL数据库驱动
- **MySQL 8.0+** - 数据存储

## 📄 许可证

本项目仅供学习交流使用，请勿用于商业用途。

---

**Happy Crawling! 🎉**

如有问题，请检查代码注释或参考上面的常见问题章节。

