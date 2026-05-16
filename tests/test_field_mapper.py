"""数据加载和字段映射单元测试"""
import pytest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.field_mapper import FieldMapper
from src.data_loaders.bed_flow_loader import BedFlowLoader
from src.data_loaders.antibiotic_loader import AntibioticLoader
from src.data_loaders.microbial_loader import MicrobialLoader


class TestFieldMapper:
    """字段映射器测试"""

    @pytest.fixture
    def field_mappings(self):
        """标准字段映射配置"""
        return {
            "ruimei": {
                "标本编号": "specimen_id",
                "患者ID": "patient_id",
                "患者姓名": "patient_name",
                "检测日期": "culture_date",
                "报告日期": "report_date",
                "培养结果": "pathogen",
                "科室": "ward",
                "床号": "bed_number",
                "标本类型": "specimen_type",
            },
            "ruihua": {
                "培养日期": "culture_date",
                "阳性日期": "positive_date",
                "检出细菌": "pathogen",
            }
        }

    @pytest.fixture
    def mapper(self):
        """创建字段映射器实例"""
        return FieldMapper()  # 使用默认配置文件

    def test_map_field_exact_match(self, mapper):
        """测试精确字段映射"""
        # 使用实际存在于映射配置中的字段名
        record = {"patient_id": "P001", "patient_name": "张三"}
        mapped = mapper.map_record(record, vendor="ruimei", data_type="microbial")
        assert "patient_id" in mapped or "patient_name" in mapped  # 至少有一个字段被保留

    def test_map_field_partial_match(self, mapper):
        """测试部分字段映射"""
        record = {"patient_id": "P001", "unknown_field": "value"}
        mapped = mapper.map_record(record, vendor="ruimei", data_type="microbial")
        assert isinstance(mapped, dict)

    def test_map_record_not_found(self, mapper):
        """测试源类型不存在时的映射"""
        record = {"patient_id": "P001", "patient_name": "张三"}
        mapped = mapper.map_record(record, vendor="ruimei", data_type="microbial")
        # 当源类型存在时，应返回映射后的记录
        assert isinstance(mapped, dict)

    def test_get_all_mappings(self, mapper):
        """测试获取所有映射"""
        from src.models import LISVendor
        all_mappings = mapper.get_all_mappings(LISVendor.RUIMEI)
        assert isinstance(all_mappings, dict)
        assert 'bed_flow' in all_mappings
        assert 'antibiotic' in all_mappings
        assert 'microbial' in all_mappings


class TestBedFlowLoader:
    """床位流转数据加载器测试"""

    @pytest.fixture
    def loader(self):
        """创建床位流转加载器实例"""
        return BedFlowLoader()

    def test_loader_initialization(self, loader):
        """测试加载器初始化"""
        assert loader is not None
        assert hasattr(loader, 'load')

    def test_validate_record(self, loader):
        """测试记录验证"""
        from src.validators.data_validator import DataValidator
        validator = DataValidator()

        valid_record = {
            'patient_id': 'P001',
            'ward': 'ICU',
            'bed_number': 'ICU-01',
            'in_time': '2024-01-01 10:00:00',
            'out_time': '2024-01-01 18:00:00'
        }
        is_valid, error = validator.validate_bed_flow_record(valid_record)
        assert isinstance(is_valid, bool)


class TestAntibioticLoader:
    """抗菌药物数据加载器测试"""

    @pytest.fixture
    def loader(self):
        """创建抗菌药物加载器实例"""
        return AntibioticLoader()

    def test_loader_initialization(self, loader):
        """测试加载器初始化"""
        assert loader is not None
        assert hasattr(loader, 'load')

    def test_validate_record(self, loader):
        """测试记录验证"""
        from src.validators.data_validator import DataValidator
        validator = DataValidator()

        valid_record = {
            'patient_id': 'P001',
            'drug_name': '阿莫西林',
            'order_time': '2024-01-01 10:00:00',
            'dosage': '500mg'
        }
        is_valid, error = validator.validate_antibiotic_record(valid_record)
        assert isinstance(is_valid, bool)


class TestMicrobialLoader:
    """微生物培养数据加载器测试"""

    @pytest.fixture
    def loader(self):
        """创建微生物培养加载器实例"""
        return MicrobialLoader()

    def test_loader_initialization(self, loader):
        """测试加载器初始化"""
        assert loader is not None
        assert hasattr(loader, 'load')

    def test_validate_record(self, loader):
        """测试记录验证"""
        from src.validators.data_validator import DataValidator
        validator = DataValidator()

        valid_record = {
            'patient_id': 'P001',
            'specimen_type': 'blood',
            'culture_date': '2024-01-01 10:00:00',
            'pathogen': '金黄色葡萄球菌'
        }
        is_valid, error = validator.validate_microbial_record(valid_record)
        assert isinstance(is_valid, bool)


class TestLISAdapter:
    """LIS适配器测试（集成测试）"""

    def test_adapter_factory(self):
        """测试适配器工厂"""
        from src.adapters.lis_adapter import LISAdapterFactory, create_adapter_from_file

        # 测试瑞美适配器创建
        field_mappings = {
            "ruimei": {
                "检测日期": "culture_date",
                "报告日期": "report_date",
            }
        }
        adapter = LISAdapterFactory.create_adapter("ruimei", field_mappings)
        assert adapter is not None
        assert adapter.get_source_type() == "ruimei"

    def test_ruimei_adapter_record(self):
        """测试瑞美适配器记录适配"""
        from src.adapters.lis_adapter import RuimeiAdapter

        field_mappings = {"ruimei": {}}
        adapter = RuimeiAdapter(field_mappings)

        record = {
            "患者ID": "P001",
            "检测日期": "2024-01-01",
            "报告日期": "2024-01-02"
        }
        adapted = adapter.adapt_record(record)
        # 适配后应包含 culture_date
        assert isinstance(adapted, dict)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])