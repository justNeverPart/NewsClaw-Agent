#!/usr/bin/env python3
"""
NewsClaw Master Agent - OpenClaw Native Implementation
通过 OpenClaw sessions_spawn 编排多 Agent 工作流

Usage:
    python -m newsclaw.master_agent --command "新闻" --category "AI"
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# 添加项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


async def run_news_command(command: str, category: str = None) -> dict:
    """
    执行新闻命令
    
    Args:
        command: 命令类型，如 "news", "help"
        category: 可选的新闻分类
        
    Returns:
        执行结果字典
    """
    from newsclaw.master_agent import MasterAgentOpenClaw
    
    agent = MasterAgentOpenClaw()
    
    if command == "news":
        result = await agent.handle_news_request(category)
        return result
    elif command == "help":
        return {"status": "success", "message": agent._get_help_text()}
    else:
        result = await agent.handle_command(command)
        return result


def main():
    parser = argparse.ArgumentParser(description="NewsClaw Master Agent")
    parser.add_argument("--command", "-c", default="news", help="命令类型")
    parser.add_argument("--category", "-t", default=None, help="新闻分类")
    parser.add_argument("--user-id", "-u", default="default", help="用户ID")
    parser.add_argument("--json", "-j", action="store_true", help="JSON格式输出")
    
    args = parser.parse_args()
    
    # 执行命令
    result = asyncio.run(run_news_command(args.command, args.category))
    
    # 输出
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result.get("message", str(result)))


if __name__ == "__main__":
    main()