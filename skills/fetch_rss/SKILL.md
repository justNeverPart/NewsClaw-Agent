# fetch_rss Skill

## 触发条件
当用户请求从RSS源获取新闻，或系统需要采集RSS订阅内容时触发

## 使用方法
```bash
python skills/fetch_rss/main.py --url "https://example.com/feed.xml"
```

## 参数
- url: RSS订阅源URL（必需）
- max_items: 最大条目数（默认20）
- category: 分类标签（可选）

## 返回
JSON格式的新闻条目列表，包含title, url, summary, published, source, category, author字段
