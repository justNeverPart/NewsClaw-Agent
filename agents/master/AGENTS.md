# Master Agent 工作规范

## 指令路由

| 用户输入 | 路由目标 | 参数 |
|----------|----------|------|
| "新闻" | Collector+Parser+Summarizer | 全部分类 |
| "新闻 AI" | Collector+Parser+Summarizer | category=AI |
| "新闻详情 xxx" | Distributor | get_detail |
| "取消推送" | Distributor | disable_push |
| "恢复推送" | Distributor | enable_push |
| "设置偏好" | Distributor | update_prefs |
| "帮助" | Master | help |

## 错误处理
- 采集失败：启用备用源或返回友好提示
- 解析失败：跳过该条新闻，继续处理其他
- 推送失败：记录并重试
- 无新闻时：返回友好的空状态消息

## 意图识别规则
1. 以"新闻"开头 → 新闻请求
2. 以"取消"/"恢复"开头 → 推送控制
3. 包含"偏好"/"设置" → 偏好设置
4. "帮助"/"？" → 显示帮助
5. 其他 → 尝试作为新闻搜索处理
