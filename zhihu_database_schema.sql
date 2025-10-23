-- ====================================================
-- 知乎爬虫数据库表结构
-- 数据库类型：MySQL 8.4
-- 创建日期：2025-10-23
-- ====================================================

-- 创建数据库（如果需要）
-- CREATE DATABASE IF NOT EXISTS zhihu_crawler DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- USE zhihu_crawler;

-- ====================================================
-- 1. 问题表 (questions)
-- 存储知乎问题的基本信息
-- ====================================================
CREATE TABLE IF NOT EXISTS `questions` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `question_id` VARCHAR(50) NOT NULL COMMENT '知乎问题ID',
    `title` VARCHAR(500) DEFAULT NULL COMMENT '问题标题',
    `detail` TEXT DEFAULT NULL COMMENT '问题描述',
    `followers` VARCHAR(50) DEFAULT NULL COMMENT '关注人数',
    `answer_count` VARCHAR(50) DEFAULT NULL COMMENT '回答数（文本）',
    `answer_count_number` INT DEFAULT 0 COMMENT '回答数（数字）',
    `topics` JSON DEFAULT NULL COMMENT '话题标签（JSON数组）',
    `url` VARCHAR(500) DEFAULT NULL COMMENT '问题URL',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_question_id` (`question_id`),
    KEY `idx_created_at` (`created_at`),
    KEY `idx_answer_count` (`answer_count_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知乎问题表';

-- ====================================================
-- 2. 回答表 (answers)
-- 存储知乎问题的回答信息
-- ====================================================
CREATE TABLE IF NOT EXISTS `answers` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `question_id` VARCHAR(50) NOT NULL COMMENT '关联的问题ID',
    `answer_id` VARCHAR(50) DEFAULT NULL COMMENT '知乎回答ID（如果有）',
    `author` VARCHAR(200) DEFAULT NULL COMMENT '回答作者',
    `content` MEDIUMTEXT DEFAULT NULL COMMENT '回答内容',
    `vote_count` VARCHAR(50) DEFAULT NULL COMMENT '点赞数',
    `comment_count` VARCHAR(50) DEFAULT NULL COMMENT '评论数',
    `created_time` VARCHAR(100) DEFAULT NULL COMMENT '发布时间',
    `image_count` INT DEFAULT 0 COMMENT '图片数量',
    `images` JSON DEFAULT NULL COMMENT '图片URL列表（JSON数组）',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_question_id` (`question_id`),
    KEY `idx_author` (`author`),
    KEY `idx_created_at` (`created_at`),
    CONSTRAINT `fk_answers_question` FOREIGN KEY (`question_id`) REFERENCES `questions` (`question_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知乎回答表';

-- ====================================================
-- 3. 图片表 (images)
-- 存储回答中的图片详细信息
-- ====================================================
CREATE TABLE IF NOT EXISTS `images` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `answer_id` BIGINT UNSIGNED NOT NULL COMMENT '关联的回答ID',
    `image_url` VARCHAR(1000) NOT NULL COMMENT '图片URL',
    `local_path` VARCHAR(500) DEFAULT NULL COMMENT '本地保存路径',
    `downloaded` TINYINT(1) DEFAULT 0 COMMENT '是否已下载（0-未下载，1-已下载）',
    `file_size` BIGINT DEFAULT NULL COMMENT '文件大小（字节）',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_answer_id` (`answer_id`),
    KEY `idx_downloaded` (`downloaded`),
    KEY `idx_image_url` (`image_url`(255)),
    CONSTRAINT `fk_images_answer` FOREIGN KEY (`answer_id`) REFERENCES `answers` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='图片表';

-- ====================================================
-- 4. 爬取任务表 (crawl_tasks) - 可选
-- 用于记录和管理爬取任务
-- ====================================================
CREATE TABLE IF NOT EXISTS `crawl_tasks` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `question_id` VARCHAR(50) NOT NULL COMMENT '问题ID',
    `task_type` VARCHAR(50) DEFAULT 'full' COMMENT '任务类型（full-完整爬取，update-更新）',
    `status` VARCHAR(20) DEFAULT 'pending' COMMENT '任务状态（pending-待处理，running-运行中，completed-已完成，failed-失败）',
    `total_answers` INT DEFAULT 0 COMMENT '总回答数',
    `crawled_answers` INT DEFAULT 0 COMMENT '已爬取回答数',
    `error_message` TEXT DEFAULT NULL COMMENT '错误信息',
    `started_at` TIMESTAMP NULL DEFAULT NULL COMMENT '开始时间',
    `completed_at` TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_question_id` (`question_id`),
    KEY `idx_status` (`status`),
    KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬取任务表';

-- ====================================================
-- 创建视图：问题统计视图
-- ====================================================
CREATE OR REPLACE VIEW `v_question_statistics` AS
SELECT
    q.question_id,
    q.title,
    q.answer_count_number AS expected_answers,
    COUNT(a.id) AS actual_answers,
    SUM(a.image_count) AS total_images,
    q.created_at,
    q.updated_at
FROM questions q
LEFT JOIN answers a ON q.question_id = a.question_id
GROUP BY q.id, q.question_id, q.title, q.answer_count_number, q.created_at, q.updated_at;

-- ====================================================
-- 创建视图：图片下载统计
-- ====================================================
CREATE OR REPLACE VIEW `v_image_statistics` AS
SELECT
    q.question_id,
    q.title,
    COUNT(i.id) AS total_images,
    SUM(CASE WHEN i.downloaded = 1 THEN 1 ELSE 0 END) AS downloaded_images,
    SUM(CASE WHEN i.downloaded = 0 THEN 1 ELSE 0 END) AS pending_images,
    SUM(i.file_size) AS total_size_bytes
FROM questions q
JOIN answers a ON q.question_id = a.question_id
JOIN images i ON a.id = i.answer_id
GROUP BY q.question_id, q.title;

-- ====================================================
-- 示例查询语句
-- ====================================================

-- 查询所有问题及其回答数
-- SELECT * FROM v_question_statistics ORDER BY created_at DESC;

-- 查询某个问题的所有回答
-- SELECT * FROM answers WHERE question_id = '1960311173875495094' ORDER BY created_at;

-- 查询包含特定关键词的回答
-- SELECT q.title, a.author, a.content
-- FROM answers a
-- JOIN questions q ON a.question_id = q.question_id
-- WHERE a.content LIKE '%关键词%' OR a.author LIKE '%关键词%';

-- 查询图片下载进度
-- SELECT * FROM v_image_statistics;

-- 查询未下载的图片
-- SELECT a.author, i.image_url
-- FROM images i
-- JOIN answers a ON i.answer_id = a.id
-- WHERE i.downloaded = 0;

