# generate_summary Skill

## 触发条件
当需要生成新闻摘要时触发

## 使用方法
```bash
python skills/generate_summary/main.py --content "文章内容..." --title "标题"
```

## 参数
- content: 文章正文（必需）
- title: 文章标题（可选）
- source: 来源名称（可选）
- title_length: 标题摘要长度（默认15）
- brief_length: 要点摘要长度（默认50）
- detail_length: 详细摘要长度（默认200）

## 返回
JSON格式，包含多种规格的摘要
