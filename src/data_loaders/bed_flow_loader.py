"""
床位流转数据加载器
支持 CSV/Excel 格式加载床位流转数据
"""
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import pandas as pd

from ..models import BedFlowRecord


class BedFlowLoader:
    """床位流转数据加载器"""

    def __init__(self, field_mapper=None):
        """
        初始化加载器

        Args:
            field_mapper: 字段映射器实例（可选）
        """
        self.field_mapper = field_mapper

    def load(self, file_path: str) -> List[BedFlowRecord]:
        """
        加载床位流转数据（自动识别文件格式）

        Args:
            file_path: 文件路径

        Returns:
            BedFlowRecord 列表
        """
        return self.load_from_file(file_path)

    def load_from_csv(self, file_path: str, delimiter: str = ",") -> List[BedFlowRecord]:
        """
        从 CSV 文件加载床位流转数据

        Args:
            file_path: CSV 文件路径
            delimiter: 分隔符

        Returns:
            BedFlowRecord 列表
        """
        records = []
        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=delimiter)
            for row in reader:
                try:
                    record = self._parse_row(row)
                    records.append(record)
                except Exception as e:
                    # 跳过无效行
                    continue
        return records

    def load_from_excel(self, file_path: str, sheet_name: str = 0) -> List[BedFlowRecord]:
        """
        从 Excel 文件加载床位流转数据

        Args:
            file_path: Excel 文件路径
            sheet_name: 工作表名称或索引

        Returns:
            BedFlowRecord 列表
        """
        df = pd.read_excel(file_path, sheet_name=sheet_name)
        records = []
        for _, row in df.iterrows():
            try:
                record = self._parse_dict_row(row.to_dict())
                records.append(record)
            except Exception as e:
                # 跳过无效行
                continue
        return records

    def load_from_file(self, file_path: str) -> List[BedFlowRecord]:
        """
        自动识别文件格式并加载

        Args:
            file_path: 文件路径

        Returns:
            BedFlowRecord 列表
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return self.load_from_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            return self.load_from_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}")

    def _parse_row(self, row: dict) -> BedFlowRecord:
        """解析 CSV 行"""
        return self._parse_dict_row(row)

    def _parse_dict_row(self, row: dict) -> BedFlowRecord:
        """
        解析字典格式的行数据

        Args:
            row: 字典格式的字段名→值

        Returns:
            BedFlowRecord 实例
        """
        # 应用字段映射（如果提供了映射器且方法存在）
        if self.field_mapper and hasattr(self.field_mapper, 'map_bed_flow_fields'):
            row = self.field_mapper.map_bed_flow_fields(row)

        # 日期时间字段解析 - 兼容多种列名
        admission_date = self._parse_datetime(
            row.get("admission_date") or row.get("入院时间") or row.get("in_time") or row.get("入住时间")
        )
        discharge_date = row.get("discharge_date") or row.get("出院时间") or row.get("out_time") or row.get("出院时间")
        if discharge_date:
            discharge_date = self._parse_datetime(discharge_date)
        else:
            discharge_date = None

        return BedFlowRecord(
            patient_id=str(row.get("patient_id") or row.get("患者ID") or ""),
            patient_name=str(row.get("patient_name") or row.get("患者姓名") or "未知"),
            admission_date=admission_date,
            discharge_date=discharge_date,
            bed_no=str(row.get("bed_no") or row.get("bed_number") or row.get("床位号") or ""),
            ward_code=str(row.get("ward_code") or row.get("ward") or row.get("病区代码") or ""),
            ward_name=str(row.get("ward_name") or row.get("ward") or row.get("病区名称") or ""),
            bed_status=str(row.get("bed_status") or row.get("床位状态") or "occupied"),
            admission_type=str(row.get("admission_type") or row.get("入院类型") or "planned"),
            attending_doctor=str(row.get("attending_doctor") or row.get("主诊医师") or ""),
            diagnosis=row.get("diagnosis") or row.get("诊断"),
        )

    def _parse_datetime(self, value) -> datetime:
        """解析日期时间"""
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            # 尝试多种日期格式
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%Y/%m/%d %H:%M:%S",
                "%Y/%m/%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(value.strip(), fmt)
                except ValueError:
                    continue
            raise ValueError(f"无法解析日期时间: {value}")
        return datetime.fromisoformat(str(value))