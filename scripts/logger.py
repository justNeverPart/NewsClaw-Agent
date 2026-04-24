#!/usr/bin/env python3
"""
日志配置模块
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


# 日志目录
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)


def setup_logger(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    配置日志记录器

    Args:
        name: 日志记录器名称
        level: 日志级别
        log_file: 自定义日志文件名（不含路径）

    Returns:
        配置好的Logger实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 生成日志文件名
    if log_file is None:
        date_str = datetime.now().strftime('%Y%m%d')
        log_file = f"{name}_{date_str}.log"

    log_path = LOG_DIR / log_file

    # 文件handler
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(level)

    # 控制台handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)

    # 格式化
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# 预定义日志记录器
collector_logger = setup_logger("collector")
parser_logger = setup_logger("parser")
filter_logger = setup_logger("filter")
summarizer_logger = setup_logger("summarizer")
distributor_logger = setup_logger("distributor")
scheduler_logger = setup_logger("scheduler")


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志记录器

    Args:
        name: 日志记录器名称

    Returns:
        Logger实例
    """
    return logging.getLogger(name)


class LogContext:
    """日志上下文管理器"""

    def __init__(self, logger: logging.Logger, message: str, level: int = logging.INFO):
        self.logger = logger
        self.message = message
        self.level = level
        self.start_time = None

    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.log(self.level, f"开始: {self.message}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (datetime.now() - self.start_time).total_seconds()
        if exc_type:
            self.logger.error(f"失败: {self.message} (耗时: {elapsed:.2f}秒) - {exc_val}")
        else:
            self.logger.info(f"完成: {self.message} (耗时: {elapsed:.2f}秒)")

    def log(self, message: str, level: int = None):
        """在上下文中记录日志"""
        if level is None:
            level = self.level
        self.logger.log(level, f"  {message}")


def log_function_call(logger: logging.Logger):
    """函数调用日志装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger.debug(f"调用: {func.__name__}(args={args}, kwargs={kwargs})")
            try:
                result = func(*args, **kwargs)
                logger.debug(f"返回: {func.__name__} -> {type(result)}")
                return result
            except Exception as e:
                logger.error(f"异常: {func.__name__} - {e}")
                raise
        return wrapper
    return decorator
