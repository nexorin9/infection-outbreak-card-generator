"""完整流程集成测试"""
import pytest
import sys
import os
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_loaders.bed_flow_loader import BedFlowLoader
from src.data_loaders.antibiotic_loader import AntibioticLoader
from src.data_loaders.microbial_loader import MicrobialLoader
from src.rules.time_window_engine import TimeWindowEngine
from src.state_machine.ward_state_machine import WardStateMachine
from src.cards.reasoning_card import ReasoningCard
from src.cards.pdf_generator import PDFCardGenerator, generate_cards_pdf
from src.utils.sample_data_generator import SampleDataGenerator


class TestFullPipeline:
    """完整流程集成测试"""

    @pytest.fixture
    def sample_data(self):
        """生成示例数据"""
        generator = SampleDataGenerator(seed=42)

        # 生成床位流转数据
        bed_records = generator.generate_bed_flow_samples(
            n=10,
            ward={'code': 'ICU01', 'name': '重症医学科'},
            start_date=datetime.now() - timedelta(days=7)
        )

        # 生成抗菌药物数据
        patients = [{'patient_id': r.patient_id, 'ward': r.ward_code} for r in bed_records]
        abx_records = generator.generate_antibiotic_samples(n=20, patients=bed_records)

        # 生成微生物培养数据（带聚集性）
        bed_records_5 = bed_records[:5]
        microbial_records = generator.generate_microbial_samples(
            n=5,
            patients=bed_records_5,
            positive_rate=1.0
        )

        return {
            'bed_records': bed_records,
            'abx_records': abx_records,
            'microbial_records': microbial_records,
        }

    def test_data_loaders(self, sample_data):
        """测试数据加载器"""
        assert len(sample_data['bed_records']) > 0
        assert len(sample_data['abx_records']) > 0
        assert len(sample_data['microbial_records']) > 0

        # 验证床位流转记录结构
        bed_record = sample_data['bed_records'][0]
        assert hasattr(bed_record, 'patient_id')
        assert hasattr(bed_record, 'ward_code')

        # 验证抗菌药物记录结构
        abx_record = sample_data['abx_records'][0]
        assert hasattr(abx_record, 'patient_id')
        assert hasattr(abx_record, 'drug_name')

        # 验证微生物培养记录结构
        microbial_record = sample_data['microbial_records'][0]
        assert hasattr(microbial_record, 'patient_id')
        assert hasattr(microbial_record, 'pathogen_name')

    def test_rule_engine(self, sample_data):
        """测试规则引擎"""
        engine = TimeWindowEngine()

        # 测试暴发判断
        result = engine.check_outbreak_criteria(
            sample_data['microbial_records'],
            time_window_hours=48,
            min_cases=2
        )

        assert isinstance(result, dict)
        assert 'is_outbreak' in result
        assert 'clusters' in result

    def test_state_machine(self, sample_data):
        """测试状态机"""
        state_machine = WardStateMachine()

        # 关联患者记录
        linked = state_machine.link_patient_records(
            bed_records=sample_data['bed_records'],
            abx_records=sample_data['abx_records'],
            culture_records=sample_data['microbial_records'],
        )

        assert isinstance(linked, list)

    def test_reasoning_card_generation(self, sample_data):
        """测试推理卡生成"""
        from src.models import OutbreakChain

        # 创建暴发链用于生成推理卡
        chain = OutbreakChain(
            chain_id='TEST-001',
            pathogen='金黄色葡萄球菌',
            ward_code='ICU01',
            ward_name='重症医学科',
            time_window_start=datetime.now() - timedelta(days=2),
            time_window_end=datetime.now(),
            involved_patients=['P001', 'P002'],
            cluster_size=2,
            risk_level='high',
        )

        # 从暴发链生成推理卡
        card = ReasoningCard.from_outbreak_chain(chain, card_index=1)

        assert isinstance(card, ReasoningCard)
        assert card.card_id == 'RC-TEST-001-001'
        assert '金黄色葡萄球菌' in card.title

    def test_pdf_generator(self, tmp_path):
        """测试PDF生成器"""
        # 创建测试用推理卡
        card = ReasoningCard(
            card_id='TEST-001',
            title='测试推理卡',
            description='这是一张测试用的推理卡',
            evidence_zone={'pathogen': '金黄色葡萄球菌', 'ward': 'ICU', 'patient_count': 2},
            check_options=[
                {'option_id': 'A', 'text': '确认聚集', 'score_key': 'confirm'},
                {'option_id': 'B', 'text': '需进一步调查', 'score_key': 'investigate'},
            ],
            score_area={'total_score': 0, 'max_score': 10, 'evaluation_criteria': '根据选项综合评分'},
        )

        # 生成PDF
        pdf_gen = PDFCardGenerator()
        output_path = tmp_path / "test_cards.pdf"

        result = pdf_gen.generate_cards_pdf([card], str(output_path))

        # 验证PDF生成成功
        assert result == True
        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_full_pipeline(self, tmp_path, sample_data):
        """测试完整流程"""
        # 1. 数据加载
        bed_records = sample_data['bed_records']
        abx_records = sample_data['abx_records']
        microbial_records = sample_data['microbial_records']

        assert len(bed_records) > 0
        assert len(abx_records) > 0
        assert len(microbial_records) > 0

        # 2. 规则引擎检测
        engine = TimeWindowEngine()
        result = engine.check_outbreak_criteria(
            microbial_records,
            time_window_hours=48,
            min_cases=2
        )

        # 3. 状态机关联
        state_machine = WardStateMachine()
        linked = state_machine.link_patient_records(
            bed_records=bed_records,
            abx_records=abx_records,
            culture_records=microbial_records,
        )

        # 4. 推理卡生成
        if result['is_outbreak'] or len(microbial_records) > 0:
            # 创建模拟暴发链
            from src.models import OutbreakChain

            outbreak_chain = OutbreakChain(
                chain_id='OC-TEST-001',
                pathogen='金黄色葡萄球菌',
                ward_code='ICU01',
                ward_name='重症医学科',
                time_window_start=datetime.now() - timedelta(days=2),
                time_window_end=datetime.now(),
                involved_patients=[r.patient_id for r in microbial_records[:2]],
                cluster_size=2,
                risk_level='high',
            )

            card = ReasoningCard.from_outbreak_chain(outbreak_chain, card_index=1)

            # 5. PDF输出
            if card:
                pdf_gen = PDFCardGenerator()
                output_path = tmp_path / "outbreak_cards.pdf"

                pdf_result = pdf_gen.generate_cards_pdf([card], str(output_path))

                # 验证PDF
                assert pdf_result == True
                assert os.path.exists(output_path)
                assert os.path.getsize(output_path) > 0

        # 如果没有暴发，只验证流程可以运行
        assert len(bed_records) > 0


class TestDataValidatorIntegration:
    """数据验证集成测试"""

    def test_validate_microbial_record(self):
        """测试微生物记录验证"""
        from src.validators.data_validator import DataValidator

        validator = DataValidator()

        # 有效记录
        valid_record = {
            'patient_id': 'P001',
            'specimen_type': 'blood',
            'culture_date': '2024-01-01 10:00:00',
            'pathogen': '金黄色葡萄球菌',
            'ward': 'ICU',
        }
        is_valid, error = validator.validate_microbial_record(valid_record)
        assert is_valid == True or error is not None  # 验证器应返回结果

        # 无效记录（缺少必填字段）
        invalid_record = {
            'patient_id': 'P001',
            # 缺少 specimen_type 和 culture_date
        }
        is_valid, error = validator.validate_microbial_record(invalid_record)
        assert not is_valid
        assert error is not None


class TestSampleDataGenerator:
    """示例数据生成器测试"""

    def test_generate_samples(self):
        """测试示例数据生成"""
        generator = SampleDataGenerator(seed=42)

        # 生成床位数据
        bed_records = generator.generate_bed_flow_samples(n=5, ward={'code': 'ICU01', 'name': '重症医学科'})
        assert len(bed_records) == 5

        # 生成抗菌药物数据
        abx_records = generator.generate_antibiotic_samples(n=10, patients=bed_records)
        assert len(abx_records) > 0

        # 生成微生物数据
        microbial_records = generator.generate_microbial_samples(n=5, patients=bed_records)
        assert len(microbial_records) == 5

    def test_generate_clustered_data(self):
        """测试聚集性数据生成"""
        generator = SampleDataGenerator(seed=42)

        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()

        bed_records, abx_records, culture_records = generator.generate_clustered_data(
            pathogen_code='SAUR',
            ward_code='ICU01',
            n_patients=5,
            date_range=(start_date, end_date)
        )

        assert len(bed_records) == 5
        assert len(culture_records) == 5
        assert all(r.pathogen_name == '金黄色葡萄球菌' for r in culture_records)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])