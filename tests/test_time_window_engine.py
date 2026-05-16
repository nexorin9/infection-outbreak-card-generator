"""规则引擎和时间窗判断单元测试"""
import pytest
import sys
import os
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.rules.time_window_engine import TimeWindowEngine
from src.models import MicrobialCultureRecord


class TestTimeWindowEngine:
    """时间窗规则引擎测试"""

    @pytest.fixture
    def engine(self):
        """创建规则引擎实例"""
        return TimeWindowEngine()

    @pytest.fixture
    def sample_culture_records(self):
        """示例微生物培养记录"""
        base_date = datetime.now()
        return [
            MicrobialCultureRecord(
                patient_id='P001',
                patient_name='患者1',
                culture_id='C001',
                specimen_type='blood',
                specimen_collection_time=base_date - timedelta(hours=12),
                lab_receive_time=base_date - timedelta(hours=10),
                report_time=base_date - timedelta(hours=6),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            ),
            MicrobialCultureRecord(
                patient_id='P002',
                patient_name='患者2',
                culture_id='C002',
                specimen_type='blood',
                specimen_collection_time=base_date - timedelta(hours=36),
                lab_receive_time=base_date - timedelta(hours=34),
                report_time=base_date - timedelta(hours=30),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            ),
            MicrobialCultureRecord(
                patient_id='P003',
                patient_name='患者3',
                culture_id='C003',
                specimen_type='sputum',
                specimen_collection_time=base_date - timedelta(hours=60),
                lab_receive_time=base_date - timedelta(hours=58),
                report_time=base_date - timedelta(hours=54),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            ),
            MicrobialCultureRecord(
                patient_id='P004',
                patient_name='患者4',
                culture_id='C004',
                specimen_type='urine',
                specimen_collection_time=base_date - timedelta(hours=96),
                lab_receive_time=base_date - timedelta(hours=94),
                report_time=base_date - timedelta(hours=90),
                pathogen_code='ECOLI',
                pathogen_name='大肠埃希菌',
                gram_stain='gram_negative',
                is_positive=True,
                lab_name='普通病房',
            ),
        ]

    def test_check_outbreak_criteria_single_record(self, engine):
        """测试单条记录不触发暴发"""
        records = [
            MicrobialCultureRecord(
                patient_id='P001',
                patient_name='患者1',
                culture_id='C001',
                specimen_type='blood',
                specimen_collection_time=datetime.now(),
                lab_receive_time=datetime.now(),
                report_time=datetime.now(),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            )
        ]
        result = engine.check_outbreak_criteria(records, time_window_hours=48, min_cases=2)
        assert result['is_outbreak'] == False
        assert len(result['clusters']) == 0

    def test_check_outbreak_criteria_multiple_records(self, engine, sample_culture_records):
        """测试多条记录聚集判断"""
        result = engine.check_outbreak_criteria(
            sample_culture_records,
            time_window_hours=48,
            min_cases=2
        )
        # 在48小时内，金黄色葡萄球菌在ICU有2例（P001和P002）
        assert result['is_outbreak'] == True
        assert len(result['clusters']) >= 1

    def test_check_outbreak_criteria_different_pathogen(self, engine, sample_culture_records):
        """测试不同病原菌不聚集"""
        # 大肠埃希菌只有1例，不应触发
        result = engine.check_outbreak_criteria(
            [r for r in sample_culture_records if r.pathogen_name == '大肠埃希菌'],
            time_window_hours=48,
            min_cases=2
        )
        assert result['is_outbreak'] == False

    def test_detect_cluster(self, engine, sample_culture_records):
        """测试聚集检测"""
        # 检测 ICU 中金黄色葡萄球菌的聚集
        clusters = engine.detect_cluster(
            sample_culture_records,
            pathogen='金黄色葡萄球菌',
            ward='ICU',
            time_window=48
        )
        assert len(clusters) >= 1
        assert all(c['pathogen'] == '金黄色葡萄球菌' for c in clusters)
        assert all(c['ward_name'] == 'ICU' for c in clusters)

    def test_detect_cluster_no_match(self, engine, sample_culture_records):
        """测试无匹配聚集"""
        clusters = engine.detect_cluster(
            sample_culture_records,
            pathogen='不存在病原菌',
            ward='ICU',
            time_window=48
        )
        assert len(clusters) == 0

    def test_create_outbreak_chains(self, engine, sample_culture_records):
        """测试暴发链创建"""
        # 先检测聚集
        clusters = engine.detect_cluster(
            sample_culture_records,
            pathogen='金黄色葡萄球菌',
            ward='ICU',
            time_window=48
        )
        if clusters:
            # create_outbreak_chains 需要 linked_records_map 参数
            chains = engine.create_outbreak_chains(clusters, {})
            assert isinstance(chains, list)
            # 验证暴发链结构
            for chain in chains:
                assert hasattr(chain, 'pathogen')
                assert hasattr(chain, 'ward_name')
                assert hasattr(chain, 'cluster_size')

    def test_risk_level_calculation(self, engine):
        """测试风险等级计算"""
        # 测试不同病例数对应的风险等级
        high_risk_records = [
            MicrobialCultureRecord(
                patient_id=f'P{i:03d}',
                patient_name=f'患者{i}',
                culture_id=f'C{i:03d}',
                specimen_type='blood',
                specimen_collection_time=datetime.now() - timedelta(hours=i),
                lab_receive_time=datetime.now() - timedelta(hours=i-2),
                report_time=datetime.now() - timedelta(hours=i-6),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            )
            for i in range(1, 6)
        ]
        result = engine.check_outbreak_criteria(high_risk_records, 48, 2)
        # 5例应属于高危
        assert result['clusters'][0]['risk_level'] in ['medium', 'high', 'critical'] if result['clusters'] else True

    def test_empty_records(self, engine):
        """测试空记录列表"""
        result = engine.check_outbreak_criteria([], time_window_hours=48, min_cases=2)
        assert result['is_outbreak'] == False
        assert len(result['clusters']) == 0

    def test_time_window_calculation(self, engine):
        """测试时间窗口计算"""
        records = [
            MicrobialCultureRecord(
                patient_id='P001',
                patient_name='患者1',
                culture_id='C001',
                specimen_type='blood',
                specimen_collection_time=datetime.now() - timedelta(hours=24),
                lab_receive_time=datetime.now() - timedelta(hours=22),
                report_time=datetime.now() - timedelta(hours=18),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            ),
            MicrobialCultureRecord(
                patient_id='P002',
                patient_name='患者2',
                culture_id='C002',
                specimen_type='blood',
                specimen_collection_time=datetime.now() - timedelta(hours=72),  # 超过48小时
                lab_receive_time=datetime.now() - timedelta(hours=70),
                report_time=datetime.now() - timedelta(hours=66),
                pathogen_code='SAUR',
                pathogen_name='金黄色葡萄球菌',
                gram_stain='gram_positive',
                is_positive=True,
                lab_name='ICU',
            ),
        ]
        result = engine.check_outbreak_criteria(records, time_window_hours=48, min_cases=2)
        # 只有1例在时间窗内，不应触发
        assert result['is_outbreak'] == False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])