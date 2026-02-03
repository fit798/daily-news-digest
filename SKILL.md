---
name: daily-news-digest
description: 全面的新闻聚合与日报生成工具包。当 Claude 需要获取最新新闻、创建每日简报或为用户管理 RSS 订阅源时使用。用于从配置的来源检索实时信息更新。
---

# 每日新闻摘要 (Daily News Digest)

## 概述
此 Skill 允许您从多个 RSS 源生成合并的新闻摘要。它会创建一个结构化的 Markdown 报告，总结最新的文章。您还可以动态管理 RSS 源列表。

## 前置条件
- 已安装 Python 3.x
- 已安装 `feedparser` 库 (`pip install feedparser`)
- 已安装 `requests` 库 (`pip install requests`) - 用于百度翻译
- 已安装 `googletrans==4.0.0-rc1` (可选，用于 Google 翻译)
- `news_skill.py` 脚本位于 skill 目录中。

## 功能
1.  **生成摘要**: 获取并总结所有已配置源的新闻，支持自动翻译成中文。
2.  **管理订阅源**: 添加、删除或列出 RSS 源。
3.  **多语言支持**: 支持 Google 翻译和百度翻译 API（推荐中国大陆用户使用）。

## 配置翻译
脚本首次运行后会生成 `news_config.json`，您可以编辑该文件配置翻译服务：

```json
{
    "translation": {
        "provider": "baidu",
        "baidu": {
            "appid": "您的APPID",
            "secret_key": "您的密钥"
        }
    }
}
```

## 使用说明

### 1. 生成新闻摘要
要生成最新新闻的摘要，请直接运行脚本或带上 `--digest` 参数。

```bash
python3 skills/daily-news-digest/news_skill.py
```

要生成 **HTML** 格式（适合阅读）：
```bash
python3 skills/daily-news-digest/news_skill.py --html > daily_news.html
```

要生成 **JSON** 格式（适合 Agent/机器处理）：
```bash
python3 skills/daily-news-digest/news_skill.py --json
```

要限制每个源的文章数量（例如：前 3 篇）：
```bash
python3 skills/daily-news-digest/news_skill.py --limit 3
```

### 2. 管理 RSS 订阅源

#### 添加新订阅源
```bash
python3 skills/daily-news-digest/news_skill.py --add "FEED_URL"
```

#### 删除订阅源
```bash
python3 skills/daily-news-digest/news_skill.py --remove "FEED_URL"
```

#### 列出所有已配置的订阅源
```bash
python3 skills/daily-news-digest/news_skill.py --list
```

## 错误处理
- 如果订阅源 URL 无效或无法访问，脚本将在输出中记录错误，但会继续处理其他订阅源。
- 如果 `news_config.json` 缺失，将使用默认值自动创建。
