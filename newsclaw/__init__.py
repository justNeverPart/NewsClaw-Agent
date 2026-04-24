#!/usr/bin/env python3
"""
NewsClaw Agent - OpenClaw Native Integration
基于 OpenClaw 框架的多 Agent 新闻推送系统

重构要点：
1. 使用 OpenClaw TaskFlow 进行 Agent 编排
2. 使用 qqbot_channel_api 进行 QQ 消息推送（而非手动调用 API）
3. 每个专业 Agent 是独立的 OpenClaw 会话
4. Master Agent 通过 sessions_spawn 调度子 Agent
"""

import sys
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

__version__ = "0.2.0"