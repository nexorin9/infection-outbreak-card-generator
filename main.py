"""
院感暴发时间线推理卡生成器

项目入口脚本，整合所有模块
"""
import sys
import os

# 添加 src 目录到 Python 路径
sys.path.insert(0, os.path.dirname(__file__))

from src.cli.commands import cli


def main():
    """项目入口"""
    cli()


if __name__ == '__main__':
    main()