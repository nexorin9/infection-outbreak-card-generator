"""
抗菌药物医嘱数据加载器
支持 CSV/Excel 格式加载抗菌药物医嘱数据
"""
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import pandas as pd

from ..models import AntibioticOrderRecord


class AntibioticLoader:
    """抗菌药物医嘱数据加载器"""

    def __init__(self, field_mapper=None):
        """
        初始化加载器

        Args:
            field_mapper: 字段映射器实例（可选）
        """
        self.field_mapper = field_mapper

    def load(self, file_path: str) -> List[AntibioticOrderRecord]:
        """
        加载抗菌药物数据（自动识别文件格式）

        Args:
            file_path: 文件路径

        Returns:
            AntibioticOrderRecord 列表
        """
        return self.load_from_file(file_path)

    def load_from_csv(self, file_path: str, delimiter: str = ",") -> List[AntibioticOrderRecord]:
        """
        从 CSV 文件加载抗菌药物医嘱数据

        Args:
            file_path: CSV 文件路径
            delimiter: 分隔符

        Returns:
            AntibioticOrderRecord 列表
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

    def load_from_excel(self, file_path: str, sheet_name: str = 0) -> List[AntibioticOrderRecord]:
        """
        从 Excel 文件加载抗菌药物医嘱数据

        Args:
            file_path: Excel 文件路径
            sheet_name: 工作表名称或索引

        Returns:
            AntibioticOrderRecord 列表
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

    def load_from_file(self, file_path: str) -> List[AntibioticOrderRecord]:
        """
        自动识别文件格式并加载

        Args:
            file_path: 文件路径

        Returns:
            AntibioticOrderRecord 列表
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return self.load_from_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            return self.load_from_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}")

    def _parse_row(self, row: dict) -> AntibioticOrderRecord:
        """解析 CSV 行"""
        return self._parse_dict_row(row)

    def _parse_dict_row(self, row: dict) -> AntibioticOrderRecord:
        """
        解析字典格式的行数据

        Args:
            row: 字典格式的字段名→值

        Returns:
            AntibioticOrderRecord 实例
        """
        # 应用字段映射（如果提供了映射器且方法存在）
        if self.field_mapper and hasattr(self.field_mapper, 'map_antibiotic_fields'):
            row = self.field_mapper.map_antibiotic_fields(row)

        # 日期时间字段解析 - 兼容多种列名
        start_time = self._parse_datetime(
            row.get("start_time") or row.get("开始时间") or row.get("order_time") or row.get("医嘱时间")
        )
        end_time = row.get("end_time") or row.get("结束时间")
        if end_time:
            end_time = self._parse_datetime(end_time)
        else:
            end_time = None

        # 剂量解析（处理带单位的剂量值如 "2500mg"）
        dosage_str = row.get("dosage") or row.get("剂量") or "0"
        # 提取数字部分
        import re
        dosage_match = re.search(r'[\d.]+', str(dosage_str))
        if dosage_match:
            dosage = float(dosage_match.group())
        else:
            dosage = 0.0

        return AntibioticOrderRecord(
            patient_id=str(row.get("patient_id") or row.get("患者ID") or ""),
            patient_name=str(row.get("patient_name") or row.get("患者姓名") or "未知"),
            order_id=str(row.get("order_id") or row.get("医嘱ID") or ""),
            drug_code=str(row.get("drug_code") or row.get("药品编码") or ""),
            drug_name=str(row.get("drug_name") or row.get("药品名称") or ""),
            dosage=dosage,
            dosage_unit=str(row.get("dosage_unit") or row.get("剂量单位") or "g"),
            administration_route=str(row.get("administration_route") or row.get("给药途径") or "iv"),
            frequency=str(row.get("frequency") or row.get("用药频率") or "qd"),
            start_time=start_time,
            end_time=end_time,
            prescriber=str(row.get("prescriber") or row.get("开具医师") or ""),
            department=str(row.get("department") or row.get("开具科室") or ""),
            antibiotic_category=str(row.get("antibiotic_category") or row.get("抗菌药物类别") or "broad_spectrum"),
        )

    def _parse_datetime(self, value) -> datetime:
        """解析日期时间"""
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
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