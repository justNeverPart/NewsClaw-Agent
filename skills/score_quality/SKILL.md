# score_quality Skill

## 触发条件
当需要评估新闻质量分数时触发

## 使用方法
```bash
python skills/score_quality/main.py --content "文章内容..." --title "标题"
```

## 参数
- content: 文章正文（必需）
- title: 文章标题（可选）
- published: 发布时间ISO格式（可选）
- images: 图片数量（可选）
- keywords: 关键词列表（可选）

## 返回
JSON格式，包含总分和各维度分数
