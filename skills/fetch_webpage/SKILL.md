# fetch_webpage Skill

## 触发条件
当需要抓取指定网页内容时触发

## 使用方法
```bash
python skills/fetch_webpage/main.py --url "https://example.com/article.html"
```

## 参数
- url: 网页URL（必需）
- timeout: 超时时间（默认10秒）

## 返回
JSON格式，包含status, html, error字段
