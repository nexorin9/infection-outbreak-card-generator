"""
微生物培养阳性数据加载器
支持 CSV/Excel 格式加载微生物培养阳性数据
"""
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import pandas as pd

from ..models import MicrobialCultureRecord


class MicrobialLoader:
    """微生物培养阳性数据加载器"""

    def __init__(self, field_mapper=None):
        """
        初始化加载器

        Args:
            field_mapper: 字段映射器实例（可选）
        """
        self.field_mapper = field_mapper

    def load(self, file_path: str) -> List[MicrobialCultureRecord]:
        """
        加载微生物培养数据（自动识别文件格式）

        Args:
            file_path: 文件路径

        Returns:
            MicrobialCultureRecord 列表
        """
        return self.load_from_file(file_path)

    def load_from_csv(self, file_path: str, delimiter: str = ",") -> List[MicrobialCultureRecord]:
        """
        从 CSV 文件加载微生物培养阳性数据

        Args:
            file_path: CSV 文件路径
            delimiter: 分隔符

        Returns:
            MicrobialCultureRecord 列表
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

    def load_from_excel(self, file_path: str, sheet_name: str = 0) -> List[MicrobialCultureRecord]:
        """
        从 Excel 文件加载微生物培养阳性数据

        Args:
            file_path: Excel 文件路径
            sheet_name: 工作表名称或索引

        Returns:
            MicrobialCultureRecord 列表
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

    def load_from_file(self, file_path: str) -> List[MicrobialCultureRecord]:
        """
        自动识别文件格式并加载

        Args:
            file_path: 文件路径

        Returns:
            MicrobialCultureRecord 列表
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return self.load_from_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            return self.load_from_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {suffix}")

    def _parse_row(self, row: dict) -> MicrobialCultureRecord:
        """解析 CSV 行"""
        return self._parse_dict_row(row)

    def _parse_dict_row(self, row: dict) -> MicrobialCultureRecord:
        """
        解析字典格式的行数据

        Args:
            row: 字典格式的字段名→值

        Returns:
            MicrobialCultureRecord 实例
        """
        # 应用字段映射（如果提供了映射器且方法存在）
        if self.field_mapper and hasattr(self.field_mapper, 'map_microbial_fields'):
            row = self.field_mapper.map_microbial_fields(row)

        # 日期时间字段解析 - 兼容多种列名
        specimen_collection_time = self._parse_datetime(
            row.get("specimen_collection_time") or row.get("标本采集时间") or row.get("culture_date") or row.get("培养日期")
        )
        lab_receive_time = self._parse_datetime(
            row.get("lab_receive_time") or row.get("实验室接收时间") or row.get("culture_date") or row.get("培养日期")
        )
        report_time = self._parse_datetime(
            row.get("report_time") or row.get("报告日期") or row.get("report_date") or row.get("报告时间")
        )

        # 药敏结果解析（可能是 JSON 字符串或字典）
        antibiotic_sensitivity = row.get("antibiotic_sensitivity") or row.get("药敏结果") or "[]"
        if isinstance(antibiotic_sensitivity, str):
            try:
                antibiotic_sensitivity = json.loads(antibiotic_sensitivity)
            except json.JSONDecodeError:
                antibiotic_sensitivity = []
        elif not isinstance(antibiotic_sensitivity, list):
            antibiotic_sensitivity = []

        # 布尔值解析
        is_positive = row.get("is_positive") or row.get("是否阳性") or "true"
        if isinstance(is_positive, str):
            is_positive = is_positive.lower() in ("true", "1", "yes", "是", "阳性")
        else:
            is_positive = bool(is_positive)

        # 菌落计数解析
        colony_count = row.get("colony_count") or row.get("菌落计数")
        if colony_count is not None and colony_count != "":
            try:
                colony_count = float(colony_count)
            except (ValueError, TypeError):
                colony_count = None

        return MicrobialCultureRecord(
            patient_id=str(row.get("patient_id") or row.get("患者ID") or ""),
            patient_name=str(row.get("patient_name") or row.get("患者姓名") or "未知"),
            culture_id=str(row.get("culture_id") or row.get("培养单号") or f"CU-{row.get('patient_id', 'unknown')[:8]}"),
            specimen_type=str(row.get("specimen_type") or row.get("标本类型") or "unknown"),
            specimen_collection_time=specimen_collection_time,
            lab_receive_time=lab_receive_time,
            report_time=report_time,
            pathogen_code=str(row.get("pathogen_code") or row.get("病原菌编码") or ""),
            pathogen_name=str(row.get("pathogen_name") or row.get("pathogen") or row.get("病原菌名称") or "unknown"),
            gram_stain=str(row.get("gram_stain") or row.get("革兰氏染色") or "unknown"),
            is_positive=is_positive,
            colony_count=colony_count,
            colony_unit=str(row.get("colony_unit") or row.get("菌落计数单位") or "CFU/ml"),
            antibiotic_sensitivity=antibiotic_sensitivity,
            lab_code=str(row.get("lab_code") or row.get("实验室编码") or ""),
            lab_name=str(row.get("lab_name") or row.get("ward") or row.get("病区") or ""),
            performer=str(row.get("performer") or row.get("检验者") or ""),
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