import feedparser
import json
import argparse
import sys
import os
import hashlib
import random
import requests
from datetime import datetime
from googletrans import Translator

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news_config.json')
EXAMPLE_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news_config.example.json')

DEFAULT_CONFIG = {
    "feeds": [
        "https://techcrunch.com/feed/",
        "https://hnrss.org/frontpage"
    ],
    "limit": 5,
    "translation": {
        "provider": "google",  # options: "google", "baidu"
        "baidu": {
            "appid": "",
            "secret_key": ""
        }
    }
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        # Try to load from example config first if it exists
        if os.path.exists(EXAMPLE_CONFIG_FILE):
            try:
                with open(EXAMPLE_CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                save_config(config)
                return config
            except Exception:
                pass # Fallback to default if example is broken
        
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG

    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)
        # Merge with default config to ensure new keys exist
        if "translation" not in config:
            config["translation"] = DEFAULT_CONFIG["translation"]
            save_config(config)
        return config

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def baidu_translate(text, appid, secret_key):
    if not appid or not secret_key:
        return text + " (Error: Missing Baidu AppID/Key)"
    
    url = 'http://api.fanyi.baidu.com/api/trans/vip/translate'
    salt = random.randint(32768, 65536)
    sign = appid + text + str(salt) + secret_key
    sign = hashlib.md5(sign.encode()).hexdigest()
    
    params = {
        'q': text,
        'from': 'en',
        'to': 'zh',
        'appid': appid,
        'salt': salt,
        'sign': sign
    }
    
    try:
        response = requests.get(url, params=params)
        result = response.json()
        if 'trans_result' in result:
            return result['trans_result'][0]['dst']
        else:
            return f"{text} (Baidu Error: {result.get('error_msg')})"
    except Exception as e:
        return f"{text} (Network Error: {e})"

def translate_text(text, config, translator=None):
    if not text:
        return ""
        
    provider = config.get("translation", {}).get("provider", "google")
    
    if provider == "baidu":
        baidu_conf = config.get("translation", {}).get("baidu", {})
        return baidu_translate(text, baidu_conf.get("appid"), baidu_conf.get("secret_key"))
    
    # Default to Google
    try:
        if translator:
            return translator.translate(text, dest='zh-cn').text
        else:
            return text
    except Exception as e:
        return text

def generate_json_digest(limit=None):
    config = load_config()
    limit = limit or config.get("limit", 5)
    feeds = config.get("feeds", [])
    
    # Initialize translator
    translator = None
    if config.get("translation", {}).get("provider", "google") == "google":
        translator = Translator()
    
    digest_data = {
        "date": datetime.now().strftime('%Y-%m-%d'),
        "feeds": []
    }
    
    for url in feeds:
        feed_data = {
            "source_url": url,
            "title": url,
            "articles": [],
            "status": "success",
            "error": None
        }
        
        try:
            feed = feedparser.parse(url)
            feed_title = feed.feed.get('title', url)
            feed_data["title"] = feed_title
            
            if not feed.entries:
                feed_data["status"] = "empty"
                digest_data["feeds"].append(feed_data)
                continue

            for entry in feed.entries[:limit]:
                # Extract Metadata
                title = entry.get('title', '无标题')
                link = entry.get('link', '#')
                author = entry.get('author', '未知作者')
                published = entry.get('published', '')
                source = feed_title
                summary = entry.get('summary', '')
                
                # Cleanup Summary
                if summary:
                    summary = summary.replace('<p>', '').replace('</p>', '').strip()
                    if len(summary) > 500: # Keep more context for JSON
                        summary = summary[:500] + "..."
                
                # Translation
                title_zh = translate_text(title, config, translator)
                summary_zh = translate_text(summary, config, translator)
                
                # Format Date
                try:
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                         dt = datetime(*entry.published_parsed[:6])
                         published = dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass

                article = {
                    "title": title_zh,
                    "original_title": title,
                    "link": link,
                    "published": published,
                    "author": author,
                    "source": source,
                    "summary": summary_zh,
                    "original_summary": summary
                }
                feed_data["articles"].append(article)
                
        except Exception as e:
            feed_data["status"] = "error"
            feed_data["error"] = str(e)
            
        digest_data["feeds"].append(feed_data)
            
    return json.dumps(digest_data, ensure_ascii=False, indent=2)

def generate_html_digest(limit=None):
    config = load_config()
    limit = limit or config.get("limit", 5)
    feeds = config.get("feeds", [])
    
    # Initialize translator
    translator = None
    if config.get("translation", {}).get("provider", "google") == "google":
        translator = Translator()
    
    html_content = [
        "<!DOCTYPE html>",
        "<html lang='zh-CN'>",
        "<head>",
        "<meta charset='UTF-8'>",
        "<meta name='viewport' content='width=device-width, initial-scale=1.0'>",
        "<title>每日新闻简报</title>",
        "<style>",
        "body { font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; background-color: #f4f4f9; }",
        "h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }",
        "h2 { color: #2980b9; margin-top: 30px; }",
        ".news-item { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }",
        ".news-title { font-size: 1.2em; font-weight: bold; margin-bottom: 10px; }",
        ".news-title a { color: #2c3e50; text-decoration: none; }",
        ".news-title a:hover { color: #3498db; }",
        ".news-meta { font-size: 0.85em; color: #7f8c8d; margin-bottom: 10px; display: flex; flex-wrap: wrap; gap: 15px; }",
        ".meta-item { display: flex; align-items: center; }",
        ".news-summary { color: #555; }",
        ".source-tag { background-color: #e0f7fa; color: #006064; padding: 2px 8px; border-radius: 4px; font-size: 0.8em; }",
        "</style>",
        "</head>",
        "<body>",
        f"<h1>每日新闻简报 - {datetime.now().strftime('%Y-%m-%d')}</h1>"
    ]
    
    for url in feeds:
        try:
            feed = feedparser.parse(url)
            feed_title = feed.feed.get('title', url)
            html_content.append(f"<h2>{feed_title}</h2>")
            
            if not feed.entries:
                html_content.append("<p>暂无内容。</p>")
                continue

            for entry in feed.entries[:limit]:
                # Extract Metadata
                title = entry.get('title', '无标题')
                link = entry.get('link', '#')
                author = entry.get('author', '未知作者')
                published = entry.get('published', '')
                source = feed_title # Use feed title as source if entry source is missing
                summary = entry.get('summary', '')
                
                # Cleanup Summary
                if summary:
                    summary = summary.replace('<p>', '').replace('</p>', '').strip()
                    if len(summary) > 300:
                        summary = summary[:300] + "..."
                
                # Translation
                title_zh = translate_text(title, config, translator)
                summary_zh = translate_text(summary, config, translator)
                # author_zh = translate_text(author, config, translator) # Optional: translate author name? Usually keeping original is better.
                
                # Format Date
                try:
                    # Try to parse and reformat date if possible, otherwise keep original
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                         dt = datetime(*entry.published_parsed[:6])
                         published = dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass

                html_content.append(f"""
                <div class="news-item">
                    <div class="news-title"><a href="{link}" target="_blank">{title_zh}</a></div>
                    <div class="news-meta">
                        <span class="meta-item">📅 {published}</span>
                        <span class="meta-item">✍️ {author}</span>
                        <span class="meta-item source-tag">{source}</span>
                    </div>
                    <div class="news-summary">{summary_zh}</div>
                </div>
                """)
                
        except Exception as e:
            html_content.append(f"<div class='error'>获取 {url} 失败: {e}</div>")
            
    html_content.append("</body></html>")
    return "\n".join(html_content)

def get_digest(limit=None):
    config = load_config()
    limit = limit or config.get("limit", 5)
    feeds = config.get("feeds", [])
    
    # Initialize translator only if needed for Google
    translator = None
    if config.get("translation", {}).get("provider", "google") == "google":
        translator = Translator()
    
    report = []
    report.append(f"# 每日新闻简报 - {datetime.now().strftime('%Y-%m-%d')}\n")
    
    for url in feeds:
        try:
            feed = feedparser.parse(url)
            feed_title = feed.feed.get('title', url)
            report.append(f"## {feed_title}")
            
            if not feed.entries:
                report.append("暂无内容。\n")
                continue

            for entry in feed.entries[:limit]:
                title = entry.get('title', '无标题')
                link = entry.get('link', '#')
                summary = entry.get('summary', '')
                author = entry.get('author', '')
                published = entry.get('published', '')
                
                if summary:
                    summary = summary.replace('<p>', '').replace('</p>', '').strip()
                    if len(summary) > 200:
                        summary = summary[:200] + "..."
                
                # Translate title and summary
                title_zh = translate_text(title, config, translator)
                summary_zh = translate_text(summary, config, translator)

                report.append(f"- **[{title_zh}]({link})**")
                
                # Add metadata line
                meta = []
                if published:
                     meta.append(f"🕒 {published}")
                if author:
                     meta.append(f"✍️ {author}")
                
                if meta:
                    report.append(f"  > *{' | '.join(meta)}*")

                if summary_zh:
                    report.append(f"  > {summary_zh}")
            report.append("\n")
        except Exception as e:
            report.append(f"获取 {url} 失败: {e}\n")
            
    return "\n".join(report)

def add_feed(url):
    config = load_config()
    if url not in config['feeds']:
        config['feeds'].append(url)
        save_config(config)
        print(f"Added {url}")
    else:
        print(f"{url} already exists")

def remove_feed(url):
    config = load_config()
    if url in config['feeds']:
        config['feeds'].remove(url)
        save_config(config)
        print(f"Removed {url}")
    else:
        print(f"{url} not found")

def list_feeds():
    config = load_config()
    for url in config['feeds']:
        print(url)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="News Digest Skill")
    parser.add_argument("--digest", action="store_true", help="Generate news digest (Markdown)")
    parser.add_argument("--html", action="store_true", help="Generate news digest (HTML)")
    parser.add_argument("--json", action="store_true", help="Generate news digest (JSON for Agent consumption)")
    parser.add_argument("--add", help="Add RSS feed URL")
    parser.add_argument("--remove", help="Remove RSS feed URL")
    parser.add_argument("--list", action="store_true", help="List RSS feeds")
    parser.add_argument("--limit", type=int, help="Limit number of items per feed")
    
    args = parser.parse_args()
    
    if args.add:
        add_feed(args.add)
    elif args.remove:
        remove_feed(args.remove)
    elif args.list:
        list_feeds()
    elif args.html:
        print(generate_html_digest(args.limit))
    elif args.json:
        print(generate_json_digest(args.limit))
    else:
        # Default action is markdown digest
        print(get_digest(args.limit))
