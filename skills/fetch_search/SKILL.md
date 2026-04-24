# fetch_search Skill

## 触发条件
当需要从搜索引擎获取新闻时触发

## 使用方法
```bash
python skills/fetch_search/main.py --keywords "AI GPT OpenAI" --max_results 20
```

## 参数
- keywords: 搜索关键词（多个用空格分隔）
- max_results: 最大结果数（默认20）
- engine: 搜索引擎（目前支持duckduckgo）

## 返回
JSON格式的新闻条目列表
