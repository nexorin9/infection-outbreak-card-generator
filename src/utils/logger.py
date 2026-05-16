"""日志和调试模块"""
import os
import sys
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional
from pathlib import Path


class Logger:
    """项目日志记录器"""

    _instance = None
    _logger = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._logger is None:
            self._setup_logger()

    def _setup_logger(self):
        """设置日志记录器"""
        self._logger = logging.getLogger('infection_outbreak_card_generator')
        self._logger.setLevel(logging.DEBUG)

        # 避免重复添加 handler
        if self._logger.handlers:
            return

        # 控制台 handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)

        # 文件 handler
        log_dir = Path(__file__).parent.parent.parent / 'logs'
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / f'app_{datetime.now().strftime("%Y%m%d")}.log'

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)

        self._logger.addHandler(console_handler)
        self._logger.addHandler(file_handler)

    def debug(self, message: str, **kwargs):
        """记录 DEBUG 级别日志"""
        self._logger.debug(message, extra=kwargs)

    def info(self, message: str, **kwargs):
        """记录 INFO 级别日志"""
        self._logger.info(message, extra=kwargs)

    def warning(self, message: str, **kwargs):
        """记录 WARNING 级别日志"""
        self._logger.warning(message, extra=kwargs)

    def error(self, message: str, **kwargs):
        """记录 ERROR 级别日志"""
        self._logger.error(message, extra=kwargs)

    def critical(self, message: str, **kwargs):
        """记录 CRITICAL 级别日志"""
        self._logger.critical(message, extra=kwargs)


# 全局 logger 实例
_logger_instance = Logger()
debug = _logger_instance.debug
info = _logger_instance.info
warning = _logger_instance.warning
error = _logger_instance.error
critical = _logger_instance.critical


def dump_intermediate_data(data: Any, path: str, format: str = 'json') -> bool:
    """将中间数据导出到文件，用于调试

    Args:
        data: 要导出的数据
        path: 输出文件路径
        format: 输出格式 ('json' 或 'txt')

    Returns:
        bool: 是否成功
    """
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)

        if format == 'json':
            with open(path, 'w', encoding='utf-8') as f:
                # 处理无法序列化的对象
                try:
                    json.dump(data, f, ensure_ascii=False, indent=2, default=str)
                except (TypeError, ValueError) as e:
                    # 如果JSON序列化失败，转换为可序列化的格式
                    serializable_data = _make_serializable(data)
                    json.dump(serializable_data, f, ensure_ascii=False, indent=2)
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(str(data))

        return True
    except Exception as e:
        print(f"导出调试数据失败: {e}")
        return False


def _make_serializable(obj: Any) -> Any:
    """将对象转换为可序列化的格式"""
    if isinstance(obj, dict):
        return {k: _make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_make_serializable(item) for item in obj]
    elif isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    else:
        return str(obj)


def log_dataframe_info(df, name: str = 'DataFrame'):
    """记录 DataFrame 的基本信息"""
    info(f"=== {name} ===")
    info(f"Shape: {df.shape}")
    info(f"Columns: {list(df.columns)}")
    info(f"Data types:\n{df.dtypes}")
    info(f"First 5 rows:\n{df.head()}")


def log_records_count(records: list, source: str = "records"):
    """记录数据条数"""
    info(f"{source}: {len(records)} records")


def setup_log_level(level: str = 'INFO'):
    """设置日志级别

    Args:
        level: 日志级别 ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
    """
    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL,
    }
    log_level = level_map.get(level.upper(), logging.INFO)
    _logger_instance._logger.setLevel(log_level)
    for handler in _logger_instance._logger.handlers:
        handler.setLevel(log_level)