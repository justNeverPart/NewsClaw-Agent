# parse_html Skill

## 触发条件
当需要解析HTML内容、提取文章正文和元数据时触发

## 使用方法
```bash
python skills/parse_html/main.py --url "https://example.com/article.html"
# 或者
python skills/parse_html/main.py --html "<html>...</html>"
```

## 参数
- url: 网页URL（与html二选一）
- html: HTML内容字符串
- language_hint: 语言提示（zh/en，可选）

## 返回
JSON格式，包含content, summary, author, images, title等字段
