# Collector Agent 工作规范

## 工具使用
- fetch_rss: 采集RSS订阅源
- fetch_webpage: 抓取网页内容
- fetch_search: 搜索引擎查询
- fetch_newsapi: 新闻API调用

## 数据去重规则
1. URL精确匹配去重
2. 标题相似度>80%去重
3. 发布时间差<1小时去重

## 采集限制
- 单源请求间隔：≥30秒
- 最大并发数：5
- 单次最大采集量：100条
- 失败重试次数：3次
- 超时时间：10秒

## 支持的新闻源类型
- `rss`: RSS/Atom订阅源
- `search`: 搜索引擎
- `api`: 新闻API接口
- `custom`: 自定义网页源

## 返回数据格式
```python
{
    "title": str,      # 标题
    "url": str,        # 原文链接
    "summary": str,    # 摘要
    "published": datetime,  # 发布时间
    "source": str,     # 来源名称
    "category": str,   # 分类标签
    "author": str,     # 作者
    "html": str        # 原始HTML（如果有）
}
```
