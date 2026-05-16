"""
字段映射器
实现多厂商LIS系统字段映射适配层
"""
import yaml
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from .models import LISVendor


@dataclass
class FieldMappingResult:
    """字段映射结果"""
    original_field: str
    mapped_field: str
    vendor: LISVendor
    confidence: float  # 0.0 - 1.0


class FieldMapper:
    """字段映射器

    支持多厂商LIS系统（瑞美、杏和、东软）的字段自动映射
    """

    def __init__(self, config_path: Optional[str] = None):
        """初始化字段映射器

        Args:
            config_path: 字段映射配置文件路径
        """
        if config_path is None:
            config_path = Path(__file__).parent / "field_mappings.yaml"
        else:
            config_path = Path(config_path)

        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.bed_flow_mapping = self.config.get('bed_flow_mapping', {})
        self.antibiotic_mapping = self.config.get('antibiotic_mapping', {})
        self.microbial_mapping = self.config.get('microbial_mapping', {})
        self.vendor_detection = self.config.get('vendor_detection', {})
        self.default_mapping = self.config.get('default_mapping', {})

    def detect_vendor(self, file_path: str, sample_data: Optional[Dict[str, Any]] = None) -> LISVendor:
        """自动识别LIS厂商类型

        Args:
            file_path: 数据文件路径
            sample_data: 样例数据（字段名列表或字典）

        Returns:
            识别的LISVendor枚举值
        """
        # 如果提供了样例数据，优先从样例数据检测
        if sample_data is not None:
            field_names = list(sample_data.keys()) if isinstance(sample_data, dict) else sample_data
            vendor = self._detect_vendor_from_fields(field_names)
            if vendor != LISVendor.UNKNOWN:
                return vendor

        # 从文件路径检测
        file_path_lower = file_path.lower()
        for vendor_name, detection in self.vendor_detection.items():
            keywords = detection.get('keywords', [])
            for keyword in keywords:
                if keyword.lower() in file_path_lower:
                    return LISVendor(vendor_name)

        # 返回未知
        return LISVendor.UNKNOWN

    def _detect_vendor_from_fields(self, field_names: List[str]) -> LISVendor:
        """从字段名列表检测厂商

        Args:
            field_names: 字段名列表

        Returns:
            识别的LISVendor枚举值
        """
        field_str = ' '.join(field_names).lower()

        for vendor_name, detection in self.vendor_detection.items():
            keywords = detection.get('keywords', [])
            for keyword in keywords:
                if keyword.lower() in field_str:
                    return LISVendor(vendor_name)

            # 检查字段后缀
            suffixes = detection.get('field_suffixes', [])
            for suffix in suffixes:
                for field in field_names:
                    if field.lower().endswith(suffix.lower()):
                        return LISVendor(vendor_name)

        return LISVendor.UNKNOWN

    def get_bed_flow_mapping(self, vendor: LISVendor) -> Dict[str, str]:
        """获取床位流转数据字段映射

        Args:
            vendor: LIS厂商枚举

        Returns:
            字段名映射字典 {目标字段名: 源字段名}
        """
        if isinstance(vendor, str):
            try:
                vendor = LISVendor(vendor)
            except ValueError:
                vendor = LISVendor.UNKNOWN

        if vendor == LISVendor.UNKNOWN:
            return self._build_default_mapping('bed_flow')

        vendor_key = vendor.value
        mapping = self.bed_flow_mapping.get(vendor_key, {})
        # 转换为 {标准字段名: 实际字段名} 格式
        return {v: k for k, v in mapping.items()}

    def get_antibiotic_mapping(self, vendor: LISVendor) -> Dict[str, str]:
        """获取抗菌药物医嘱字段映射

        Args:
            vendor: LIS厂商枚举

        Returns:
            字段名映射字典
        """
        if isinstance(vendor, str):
            try:
                vendor = LISVendor(vendor)
            except ValueError:
                vendor = LISVendor.UNKNOWN

        if vendor == LISVendor.UNKNOWN:
            return self._build_default_mapping('antibiotic')

        vendor_key = vendor.value
        mapping = self.antibiotic_mapping.get(vendor_key, {})
        return {v: k for k, v in mapping.items()}

    def get_microbial_mapping(self, vendor: LISVendor) -> Dict[str, str]:
        """获取微生物培养字段映射

        Args:
            vendor: LIS厂商枚举

        Returns:
            字段名映射字典
        """
        # 处理字符串转枚举
        if isinstance(vendor, str):
            try:
                vendor = LISVendor(vendor)
            except ValueError:
                vendor = LISVendor.UNKNOWN

        if vendor == LISVendor.UNKNOWN:
            return self._build_default_mapping('microbial')

        vendor_key = vendor.value
        mapping = self.microbial_mapping.get(vendor_key, {})
        return {v: k for k, v in mapping.items()}

    def _build_default_mapping(self, data_type: str) -> Dict[str, str]:
        """构建默认字段映射

        Args:
            data_type: 数据类型（bed_flow/antibiotic/microbial）

        Returns:
            默认字段映射字典
        """
        # 使用 default_mapping 中的字段作为目标
        return {}

    def map_record(self, record: Dict[str, Any], vendor: LISVendor, data_type: str) -> Dict[str, Any]:
        """将原始记录映射为标准格式

        Args:
            record: 原始记录字典
            vendor: LIS厂商枚举
            data_type: 数据类型（bed_flow/antibiotic/microbial）

        Returns:
            映射后的标准格式记录
        """
        if data_type == 'bed_flow':
            mapping = self.get_bed_flow_mapping(vendor)
        elif data_type == 'antibiotic':
            mapping = self.get_antibiotic_mapping(vendor)
        elif data_type == 'microbial':
            mapping = self.get_microbial_mapping(vendor)
        else:
            return record

        # 执行字段映射
        mapped_record = {}
        for std_field, src_field in mapping.items():
            if src_field in record:
                mapped_record[std_field] = record[src_field]

        # 保留未映射的原始字段
        for key, value in record.items():
            if key not in mapping.values():
                mapped_record[key] = value

        return mapped_record

    def map_batch(self, records: List[Dict[str, Any]], vendor: LISVendor, data_type: str) -> List[Dict[str, Any]]:
        """批量映射记录

        Args:
            records: 原始记录列表
            vendor: LIS厂商枚举
            data_type: 数据类型

        Returns:
            映射后的记录列表
        """
        return [self.map_record(r, vendor, data_type) for r in records]

    def get_all_mappings(self, vendor: LISVendor) -> Dict[str, Dict[str, str]]:
        """获取所有类型的字段映射

        Args:
            vendor: LIS厂商枚举

        Returns:
            包含所有类型映射的字典
        """
        return {
            'bed_flow': self.get_bed_flow_mapping(vendor),
            'antibiotic': self.get_antibiotic_mapping(vendor),
            'microbial': self.get_microbial_mapping(vendor),
        }

    def add_custom_mapping(self, data_type: str, vendor: LISVendor,
                          std_field: str, src_field: str) -> None:
        """添加自定义字段映射

        Args:
            data_type: 数据类型
            vendor: LIS厂商枚举
            std_field: 标准字段名
            src_field: 源字段名
        """
        vendor_key = vendor.value

        if data_type == 'bed_flow':
            mapping_dict = self.bed_flow_mapping
        elif data_type == 'antibiotic':
            mapping_dict = self.antibiotic_mapping
        elif data_type == 'microbial':
            mapping_dict = self.microbial_mapping
        else:
            return

        if vendor_key not in mapping_dict:
            mapping_dict[vendor_key] = {}

        mapping_dict[vendor_key][std_field] = src_field