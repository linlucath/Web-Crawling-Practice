"""
日志配置模块
提供统一的日志配置和管理
"""
import logging
import os
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler


def setup_logger(
    name='web_crawler',
    log_file='crawler.log',
    level=logging.DEBUG,
    console_level=logging.INFO,
    max_bytes=10*1024*1024,  # 10MB
    backup_count=5,
    use_time_rotation=False,
    when='midnight',
    interval=1
):
    """
    配置并返回一个日志记录器
    
    Args:
        name: 日志记录器名称
        log_file: 日志文件路径
        level: 文件日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        console_level: 控制台日志级别
        max_bytes: 单个日志文件最大字节数 (仅size rotation使用)
        backup_count: 保留的日志文件备份数量
        use_time_rotation: 是否使用时间轮转 (True) 或大小轮转 (False)
        when: 时间轮转单位 ('S'秒, 'M'分, 'H'小时, 'D'天, 'midnight'每天午夜)
        interval: 时间轮转间隔
    
    Returns:
        logging.Logger: 配置好的日志记录器
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加handler
    if logger.handlers:
        return logger
    
    # 创建日志目录
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 创建详细的格式化器
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(funcName)s() - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 创建简洁的格式化器（用于控制台）
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 文件处理器 - 根据配置选择轮转方式
    if use_time_rotation:
        # 使用时间轮转
        file_handler = TimedRotatingFileHandler(
            log_file,
            when=when,
            interval=interval,
            backupCount=backup_count,
            encoding='utf-8'
        )
    else:
        # 使用大小轮转
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
    
    file_handler.setLevel(level)
    file_handler.setFormatter(detailed_formatter)
    
    # 控制台处理器 - 使用简洁格式
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(simple_formatter)
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def get_logger(name='web_crawler'):
    """
    获取已配置的日志记录器，如果不存在则创建默认配置
    
    Args:
        name: 日志记录器名称
    
    Returns:
        logging.Logger: 日志记录器
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        # 如果logger还没有配置，使用默认配置
        return setup_logger(name)
    return logger


# 日志级别常量
LOG_LEVEL_DEBUG = logging.DEBUG
LOG_LEVEL_INFO = logging.INFO
LOG_LEVEL_WARNING = logging.WARNING
LOG_LEVEL_ERROR = logging.ERROR
LOG_LEVEL_CRITICAL = logging.CRITICAL
