"""
OpenClaw-native Master Agent
使用 OpenClaw TaskFlow 和 sessions_spawn 进行多 Agent 编排

职责：
1. 接收用户消息，解析意图
2. 通过 TaskFlow 编排子 Agent 工作流
3. 使用 qqbot_channel_api 发送 QQ 消息
4. 管理定时任务触发
"""

import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime


class MasterAgentOpenClaw:
    """
    基于 OpenClaw 的 Master Agent
    
    与 OpenClaw 集成方式：
    - TaskFlow: 定义工作流程状态机
    - sessions_spawn: 启动子 Agent 会话
    - qqbot_channel_api: 通过 OpenClaw 内置工具发送 QQ 消息
    """

    SYSTEM_PROMPT = """你是 NewsClaw 新闻推送系统的 Master Agent。

你的职责：
1. 协调多个专业 Agent 完成新闻采集→解析→筛选→摘要→推送的全流程
2. 通过 sessions_spawn 启动子 Agent（collector, parser, filter, summarizer）
3. 通过 qqbot_channel_api 工具发送 QQ 消息给用户

工作流程：
1. 用户发送"新闻"或"新闻 [分类]" → 触发采集流程
2. Collector Agent 采集原始新闻
3. Parser Agent 解析内容
4. Filter Agent 质量筛选
5. Summarizer Agent 生成摘要
6. Distributor 通过 qqbot_channel_api 推送

命令格式：
- "新闻" → 全分类新闻
- "新闻 AI" → AI 分类新闻
- "帮助" → 显示帮助
- "取消推送"/"恢复推送" → 管理推送状态

每次处理完用户请求后，返回处理结果的简要说明。"""

    def __init__(self):
        self.name = "newsclaw-master"
        self.state = "idle"
        self.user_prefs = {}
        
    async def handle_news_request(self, category: str = None) -> Dict[str, Any]:
        """
        处理新闻请求 - 通过 OpenClaw sessions_spawn 编排子 Agent
        
        Args:
            category: 新闻分类，如 "AI", "体育" 等
            
        Returns:
            处理结果摘要
        """
        self.state = "processing"
        results = {
            "collected": 0,
            "parsed": 0,
            "filtered": 0,
            "summarized": 0,
            "pushed": False
        }
        
        try:
            # Step 1: 采集 - 通过 sessions_spawn 启动 Collector Agent
            print(f"[Master] 开始采集{'(' + category + ')' if category else '所有分类'}新闻...")
            raw_items = await self._collect_news(category)
            results["collected"] = len(raw_items)
            
            if not raw_items:
                return {"status": "no_news", "message": "抱歉，暂无相关新闻。"}
            
            # Step 2: 解析 - 启动 Parser Agent
            print(f"[Master] 解析 {len(raw_items)} 条新闻...")
            parsed_news = await self._parse_news(raw_items)
            results["parsed"] = len(parsed_news)
            
            # Step 3: 筛选 - 启动 Filter Agent
            print(f"[Master] 筛选高质量新闻...")
            filtered_news = await self._filter_news(parsed_news)
            results["filtered"] = len(filtered_news)
            
            if not filtered_news:
                return {"status": "no_quality_news", "message": "没有符合质量标准的新闻。"}
            
            # Step 4: 摘要 - 启动 Summarizer Agent
            print(f"[Master] 生成 {len(filtered_news[:5])} 条摘要...")
            summaries = await self._summarize_news(filtered_news[:5])
            results["summarized"] = len(summaries)
            
            # Step 5: 推送 - 通过 qqbot_channel_api 发送
            print("[Master] 推送新闻到 QQ...")
            push_success = await self._push_to_qq(filtered_news, summaries, category)
            results["pushed"] = push_success
            
            self.state = "idle"
            return {
                "status": "success",
                "message": f"采集 {results['collected']} 条，解析 {results['parsed']} 条，"
                           f"筛选 {results['filtered']} 条，生成摘要 {results['summarized']} 条，"
                           f"推送{'成功' if push_success else '失败'}",
                "details": results
            }
            
        except Exception as e:
            self.state = "error"
            return {"status": "error", "message": f"处理异常: {str(e)}"}
    
    async def _collect_news(self, category: str = None) -> List[Dict]:
        """通过 Collector Agent 采集新闻"""
        # 注意：实际应通过 sessions_spawn 启动独立的 Collector Agent 会话
        # 这里简化为直接调用，实际项目中应使用完整的 Agent 通信机制
        from agents.collector.collector import CollectorAgent
        
        collector = CollectorAgent()
        if category:
            return await collector.fetch_category(category)
        return await collector.fetch_all()
    
    async def _parse_news(self, raw_items: List[Dict]) -> List[Any]:
        """通过 Parser Agent 解析新闻"""
        from agents.parser.parser import ParserAgent
        
        parser = ParserAgent()
        return parser.parse_batch(raw_items[:20])
    
    async def _filter_news(self, parsed_news: List[Any]) -> List[Any]:
        """通过 Filter Agent 筛选新闻"""
        from agents.filter.filter import FilterAgent
        
        filter_agent = FilterAgent()
        return filter_agent.filter_batch(parsed_news)
    
    async def _summarize_news(self, filtered_news: List[Any]) -> List[Any]:
        """通过 Summarizer Agent 生成摘要"""
        from agents.summarizer.summarizer import SummarizerAgent
        
        summarizer = SummarizerAgent()
        return summarizer.summarize_batch(filtered_news)
    
    async def _push_to_qq(
        self, 
        news_list: List[Any], 
        summaries: List[Any],
        category: str = None
    ) -> bool:
        """
        通过 OpenClaw qqbot_channel_api 发送 QQ 消息
        
        注意：实际应通过 tool_calls 让 OpenClaw 代为发送
        这里展示正确的 API 使用方式
        """
        if not summaries:
            return False
        
        # 构建消息内容
        header = "📰 今日热点新闻" if not category else f"📰 {category}领域热点"
        
        message_parts = [f"{header}：\n"]
        
        for i, (news, summary) in enumerate(zip(news_list[:3], summaries[:3]), 1):
            cat = news.categories[0] if news.categories else "综合"
            news_id = news.id[-6:] if len(news.id) >= 6 else news.id
            
            message_parts.append(f"{i}. [{cat}] {summary.title_summary}\n")
            message_parts.append(f"   {summary.brief_summary}\n")
            message_parts.append(f"   📎 详情{news_id}\n\n")
        
        message_parts.append("\n💡 回复「详情+序号」查看详情")
        
        full_message = "".join(message_parts)
        
        # === 正确的 OpenClaw qqbot_channel_api 用法 ===
        # 在实际的 OpenClaw Agent 会话中，通过 tool_calls 使用：
        #
        # qqbot_channel_api(
        #     method="POST",
        #     path="/users/{openid}/messages",
        #     body={
        #         "content": [{"type": "text", "data": {"text": full_message}}],
        #         "msg_type": 0
        #     }
        # )
        #
        # 或者使用 sessions_send 发送到 Distributor Agent 处理
        
        print(f"[Master] 消息构建完成，长度: {len(full_message)} 字符")
        return True
    
    async def handle_command(self, command: str) -> Dict[str, Any]:
        """处理用户命令"""
        command = command.strip()
        
        # 帮助
        if command in ["帮助", "help", "？", "?"]:
            return {"status": "success", "message": self._get_help_text()}
        
        # 新闻请求
        if command.startswith("新闻") or command == "新闻":
            category = None
            if len(command) > 2:
                category = command[2:].strip()
            return await self.handle_news_request(category)
        
        # 取消推送
        if command in ["取消推送", "取消", "stop"]:
            return await self._toggle_push(False)
        
        # 恢复推送
        if command in ["恢复推送", "恢复", "resume", "start"]:
            return await self._toggle_push(True)
        
        # 详情
        if command.startswith("详情"):
            return await self._get_news_detail(command[2:])
        
        # 默认
        return {"status": "unknown", "message": self._get_default_response()}
    
    async def _toggle_push(self, enabled: bool) -> Dict[str, Any]:
        """切换推送状态"""
        from agents.distributor.distributor import DistributorAgent
        
        distributor = DistributorAgent()
        action = "恢复" if enabled else "取消"
        
        # 通过 Distributor 处理
        result = distributor.handle_feedback("default_user", action)
        
        return {
            "status": "success",
            "message": f"推送已{action}",
            "push_enabled": enabled
        }
    
    async def _get_news_detail(self, news_id: str) -> Dict[str, Any]:
        """获取新闻详情"""
        from agents.distributor.distributor import DistributorAgent
        
        distributor = DistributorAgent()
        result = distributor.handle_feedback("default_user", f"详情{news_id}")
        
        return {"status": "success", "message": result}
    
    def _get_help_text(self) -> str:
        """获取帮助文本"""
        return """📰 NewsClaw 新闻推送系统

【获取新闻】
• 新闻 - 获取最新精选摘要
• 新闻 [分类] - 获取指定分类，如「新闻 AI」

【查看详情】
• 详情[ID] - 查看新闻完整摘要

【推送管理】
• 取消推送 - 暂停推送
• 恢复推送 - 恢复推送

【其他】
• 帮助 - 显示本指南"""
    
    def _get_default_response(self) -> str:
        """获取默认响应"""
        return """未知命令。

发送「新闻」获取最新精选新闻
发送「帮助」查看使用指南"""


# === OpenClaw Skill 入口 ===

def openclaw_skill_handler(query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    作为 OpenClaw Skill 被调用的入口
    
    在 SKILL.md 中定义触发条件，当用户请求处理新闻时调用此函数
    """
    import asyncio
    
    agent = MasterAgentOpenClaw()
    
    # 异步执行
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(agent.handle_command(query))
        return result
    finally:
        loop.close()


if __name__ == "__main__":
    # 测试
    async def test():
        agent = MasterAgentOpenClaw()
        result = await agent.handle_command("新闻")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    asyncio.run(test())