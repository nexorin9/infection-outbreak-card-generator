"""多厂商LIS系统字段映射适配层"""
import os
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import pandas as pd


class LISAdapter(ABC):
    """LIS适配器基类"""

    def __init__(self, field_mappings: Dict[str, Dict[str, str]]):
        self.field_mappings = field_mappings

    @abstractmethod
    def adapt_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """将原始记录适配为标准格式"""
        pass

    @abstractmethod
    def get_source_type(self) -> str:
        """获取数据源类型标识"""
        pass

    def map_field(self, source_field: str, record: Dict[str, Any]) -> Any:
        """映射单个字段"""
        mappings = self.field_mappings.get(self.get_source_type(), {})
        target_field = mappings.get(source_field, source_field)
        return record.get(target_field, record.get(source_field))


class RuimeiAdapter(LISAdapter):
    """瑞美LIS适配器"""

    def get_source_type(self) -> str:
        return "ruimei"

    def adapt_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """适配瑞美LIS系统字段"""
        adapted = {}
        for key, value in record.items():
            mapped_key = self.field_mappings.get(self.get_source_type(), {}).get(key, key)
            adapted[mapped_key] = value

        # 瑞美特定字段处理
        if '检测日期' in adapted:
            adapted['culture_date'] = adapted.pop('检测日期')
        if '报告日期' in adapted:
            adapted['report_date'] = adapted.pop('报告日期')

        return adapted


class RuiheAdapter(LISAdapter):
    """杏和LIS适配器"""

    def get_source_type(self) -> str:
        return "ruihua"

    def adapt_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """适配杏和LIS系统字段"""
        adapted = {}
        for key, value in record.items():
            mapped_key = self.field_mappings.get(self.get_source_type(), {}).get(key, key)
            adapted[mapped_key] = value

        # 杏和特定字段处理
        if '培养日期' in adapted:
            adapted['culture_date'] = adapted.pop('培养日期')
        if '阳性日期' in adapted:
            adapted['positive_date'] = adapted.pop('阳性日期')

        return adapted


class DongseAdapter(LISAdapter):
    """东软LIS适配器"""

    def get_source_type(self) -> str:
        return "dongse"

    def adapt_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """适配东软LIS系统字段"""
        adapted = {}
        for key, value in record.items():
            mapped_key = self.field_mappings.get(self.get_source_type(), {}).get(key, key)
            adapted[mapped_key] = value

        # 东软特定字段处理
        if '微生物检测日期' in adapted:
            adapted['culture_date'] = adapted.pop('微生物检测日期')
        if '出具日期' in adapted:
            adapted['report_date'] = adapted.pop('出具日期')

        return adapted


class LISAdapterFactory:
    """LIS适配器工厂"""

    _adapters: Dict[str, LISAdapter] = {
        "ruimei": None,
        "ruihua": None,
        "dongse": None,
    }

    @classmethod
    def create_adapter(
        cls,
        lis_type: str,
        field_mappings: Dict[str, Dict[str, str]]
    ) -> LISAdapter:
        """创建指定类型的LIS适配器"""
        if lis_type == "ruimei":
            return RuimeiAdapter(field_mappings)
        elif lis_type == "ruihua":
            return RuiheAdapter(field_mappings)
        elif lis_type == "dongse":
            return DongseAdapter(field_mappings)
        else:
            raise ValueError(f"Unknown LIS type: {lis_type}")

    @classmethod
    def detect_lis_type(cls, file_path: str) -> Optional[str]:
        """自动识别LIS厂商类型

        通过分析文件路径或内容中的特征来判断厂商类型。

        Returns:
            str: lis_type - "ruimei", "ruihua", "dongse" 或 None（无法识别）
        """
        if not os.path.exists(file_path):
            return None

        # 读取文件前几行进行分析
        try:
            # 先尝试读取文本文件
            with open(file_path, 'r', encoding='utf-8') as f:
                first_lines = [f.readline() for _ in range(10)]

            # 分析文件路径特征
            file_name = os.path.basename(file_path).lower()

            # 瑞美特征
            if 'rm' in file_name or 'ruimei' in file_name or '瑞美' in file_name:
                return "ruimei"

            # 杏和特征
            if 'xh' in file_name or 'ruihua' in file_name or '杏和' in file_name:
                return "ruihua"

            # 东软特征
            if 'ns' in file_name or 'dongse' in file_name or '东软' in file_name:
                return "dongse"

            # 尝试分析文件内容特征
            content = ''.join(first_lines)

            # 瑞美特征字段
            ruimei_markers = ['标本类型', '检测日期', '报告日期', '培养结果']
            if any(marker in content for marker in ruimei_markers):
                return "ruimei"

            # 杏和特征字段
            ruihe_markers = ['培养日期', '阳性日期', '药敏结果', '检出细菌']
            if any(marker in content for marker in ruihe_markers):
                return "ruihua"

            # 东软特征字段
            dongse_markers = ['微生物检测日期', '出具日期', '细菌培养', '抗菌药物']
            if any(marker in content for marker in dongse_markers):
                return "dongse"

            # 尝试Excel文件
            if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                try:
                    df = pd.read_excel(file_path, nrows=5)
                    columns = df.columns.tolist()

                    ruimei_markers = ['标本类型', '检测日期', '报告日期', '培养结果']
                    if any(m in columns for m in ruimei_markers):
                        return "ruimei"

                    ruihe_markers = ['培养日期', '阳性日期', '药敏结果', '检出细菌']
                    if any(m in columns for m in ruihe_markers):
                        return "ruihua"

                    dongse_markers = ['微生物检测日期', '出具日期', '细菌培养', '抗菌药物']
                    if any(m in columns for m in dongse_markers):
                        return "dongse"
                except Exception:
                    pass

            return None

        except Exception:
            return None

    @classmethod
    def register_adapter(cls, lis_type: str, adapter: LISAdapter):
        """注册适配器实例"""
        cls._adapters[lis_type] = adapter

    @classmethod
    def get_registered_adapters(cls) -> Dict[str, Optional[LISAdapter]]:
        """获取已注册的适配器"""
        return cls._adapters.copy()


def create_adapter_from_file(
    file_path: str,
    field_mappings: Dict[str, Dict[str, str]]
) -> Optional[LISAdapter]:
    """根据文件自动检测并创建适配器"""
    lis_type = LISAdapterFactory.detect_lis_type(file_path)
    if lis_type:
        return LISAdapterFactory.create_adapter(lis_type, field_mappings)
    return None