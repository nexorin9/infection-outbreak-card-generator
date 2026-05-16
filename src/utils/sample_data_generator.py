"""
示例数据生成器
用于生成脱敏测试数据，批量创建床位流转、抗菌药物、微生物培养数据
"""
import random
from datetime import datetime, timedelta
from typing import List, Optional

from ..models import (
    BedFlowRecord,
    AntibioticOrderRecord,
    MicrobialCultureRecord,
    LISVendor
)


class SampleDataGenerator:
    """示例数据生成器"""

    def __init__(self, seed: Optional[int] = None):
        """初始化生成器

        Args:
            seed: 随机种子，用于复现
        """
        if seed is not None:
            random.seed(seed)
        self._wards = [
            {"code": "ICU01", "name": "重症医学科"},
            {"code": "ICU02", "name": "重症医学科二病区"},
            {"code": "CARD01", "name": "心脏内科"},
            {"code": "NEUR01", "name": "神经内科"},
            {"code": "RESP01", "name": "呼吸内科"},
            {"code": "GI01", "name": "消化内科"},
        ]
        self._doctors = ["张医生", "李医生", "王医生", "刘医生", "陈医生"]
        self._drugs = [
            {"code": "AMOX", "name": "阿莫西林", "category": "narrow_spectrum"},
            {"code": "CIPRO", "name": "环丙沙星", "category": "broad_spectrum"},
            {"code": "CEFTR", "name": "头孢曲松", "category": "broad_spectrum"},
            {"code": "MEROP", "name": "美罗培南", "category": "carbapenem"},
            {"code": "VANCO", "name": "万古霉素", "category": "broad_spectrum"},
            {"code": "LEVO", "name": "左氧氟沙星", "category": "broad_spectrum"},
        ]
        self._pathogens = [
            {"code": "ECOLI", "name": "大肠埃希菌", "gram": "gram_negative"},
            {"code": "SAUR", "name": "金黄色葡萄球菌", "gram": "gram_positive"},
            {"code": "KPNE", "name": "肺炎克雷伯菌", "gram": "gram_negative"},
            {"code": "PAER", "name": "铜绿假单胞菌", "gram": "gram_negative"},
            {"code": "AFUM", "name": "烟曲霉", "gram": "fungus"},
            {"code": "Candida", "name": "白色念珠菌", "gram": "fungus"},
        ]
        self._specimen_types = ["blood", "urine", "sputum", "wound", "catheter"]
        self._administration_routes = ["iv", "im", "oral", "inhalation"]
        self._frequencies = ["qd", "bid", "tid", "qid", "prn"]

    def generate_bed_flow_samples(
        self,
        n: int,
        ward: Optional[dict] = None,
        start_date: Optional[datetime] = None
    ) -> List[BedFlowRecord]:
        """生成床位流转示例数据

        Args:
            n: 生成记录数
            ward: 指定病区（随机选择若为None）
            start_date: 开始日期（当前时间若为None）

        Returns:
            床位流转记录列表
        """
        if start_date is None:
            start_date = datetime.now() - timedelta(days=30)
        if ward is None:
            ward = random.choice(self._wards)

        records = []
        for i in range(n):
            patient_id = f"P{random.randint(10000, 99999)}"
            patient_name = f"患者{random.randint(1, 999):03d}"
            admission_date = start_date + timedelta(
                days=random.randint(0, 25),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            # 80%已出院，20%仍在院
            if random.random() > 0.2:
                discharge_date = admission_date + timedelta(
                    days=random.randint(1, 14),
                    hours=random.randint(0, 23)
                )
            else:
                discharge_date = None

            bed_no = f"{random.randint(1, 30):02d}"
            bed_status = "occupied" if discharge_date is None else random.choice(["vacant", "cleaning"])

            records.append(BedFlowRecord(
                patient_id=patient_id,
                patient_name=patient_name,
                admission_date=admission_date,
                discharge_date=discharge_date,
                bed_no=bed_no,
                ward_code=ward["code"],
                ward_name=ward["name"],
                bed_status=bed_status,
                admission_type=random.choice(["emergency", "planned", "transfer"]),
                attending_doctor=random.choice(self._doctors),
                diagnosis=None
            ))
        return records

    def generate_antibiotic_samples(
        self,
        n: int,
        patients: Optional[List[BedFlowRecord]] = None
    ) -> List[AntibioticOrderRecord]:
        """生成抗菌药物医嘱示例数据

        Args:
            n: 生成记录数
            patients: 患者列表（若为None则生成随机患者）

        Returns:
            抗菌药物医嘱记录列表
        """
        records = []
        for i in range(n):
            if patients and random.random() > 0.3:
                base_patient = random.choice(patients)
                patient_id = base_patient.patient_id
                patient_name = base_patient.patient_name
            else:
                patient_id = f"P{random.randint(10000, 99999)}"
                patient_name = f"患者{random.randint(1, 999):03d}"

            drug = random.choice(self._drugs)
            dosage = random.choice([0.5, 1.0, 1.5, 2.0])
            start_time = datetime.now() - timedelta(days=random.randint(0, 20))

            # 70%仍在用，30%已停
            if random.random() > 0.3:
                end_time = start_time + timedelta(hours=random.randint(24, 168))
            else:
                end_time = None

            records.append(AntibioticOrderRecord(
                patient_id=patient_id,
                patient_name=patient_name,
                order_id=f"AO{random.randint(100000, 999999)}",
                drug_code=drug["code"],
                drug_name=drug["name"],
                dosage=dosage,
                dosage_unit="g",
                administration_route=random.choice(self._administration_routes),
                frequency=random.choice(self._frequencies),
                start_time=start_time,
                end_time=end_time,
                prescriber=random.choice(self._doctors),
                department=random.choice(self._wards)["name"],
                antibiotic_category=drug["category"]
            ))
        return records

    def generate_microbial_samples(
        self,
        n: int,
        patients: Optional[List[BedFlowRecord]] = None,
        positive_rate: float = 0.6
    ) -> List[MicrobialCultureRecord]:
        """生成微生物培养示例数据

        Args:
            n: 生成记录数
            patients: 患者列表（若为None则生成随机患者）
            positive_rate: 阳性率（默认60%）

        Returns:
            微生物培养记录列表
        """
        records = []
        for i in range(n):
            if patients and random.random() > 0.4:
                base_patient = random.choice(patients)
                patient_id = base_patient.patient_id
                patient_name = base_patient.patient_name
            else:
                patient_id = f"P{random.randint(10000, 99999)}"
                patient_name = f"患者{random.randint(1, 999):03d}"

            pathogen = random.choice(self._pathogens)
            specimen_type = random.choice(self._specimen_types)
            specimen_collection_time = datetime.now() - timedelta(
                days=random.randint(0, 15),
                hours=random.randint(0, 23)
            )
            lab_receive_time = specimen_collection_time + timedelta(hours=random.randint(1, 4))
            report_time = lab_receive_time + timedelta(hours=random.randint(12, 48))

            is_positive = random.random() < positive_rate

            antibiotic_sensitivity = []
            if is_positive:
                for drug in random.sample(self._drugs, k=random.randint(2, 4)):
                    antibiotic_sensitivity.append({
                        "drug_code": drug["code"],
                        "drug_name": drug["name"],
                        "sensitivity": random.choice(["S", "I", "R"]),
                        "mic_value": round(random.uniform(0.5, 64.0), 2)
                    })

            records.append(MicrobialCultureRecord(
                patient_id=patient_id,
                patient_name=patient_name,
                culture_id=f"MC{random.randint(100000, 999999)}",
                specimen_type=specimen_type,
                specimen_collection_time=specimen_collection_time,
                lab_receive_time=lab_receive_time,
                report_time=report_time,
                pathogen_code=pathogen["code"] if is_positive else "",
                pathogen_name=pathogen["name"] if is_positive else "阴性",
                gram_stain=pathogen["gram"] if is_positive else "",
                is_positive=is_positive,
                colony_count=random.uniform(10, 1000) if is_positive and random.random() > 0.5 else None,
                colony_unit="CFU/mL" if is_positive else "",
                antibiotic_sensitivity=antibiotic_sensitivity,
                lab_code="LAB01",
                lab_name="检验科",
                performer=random.choice(self._doctors)
            ))
        return records

    def generate_clustered_data(
        self,
        pathogen_code: str,
        ward_code: str,
        n_patients: int,
        date_range: tuple
    ) -> tuple:
        """生成聚集性数据（用于模拟暴发场景）

        Args:
            pathogen_code: 病原菌代码
            ward_code: 病区代码
            n_patients: 患者数
            date_range: 日期范围 (start, end)

        Returns:
            (bed_records, abx_records, culture_records)
        """
        start_date, end_date = date_range
        ward = next((w for w in self._wards if w["code"] == ward_code), self._wards[0])
        pathogen = next((p for p in self._pathogens if p["code"] == pathogen_code), self._pathogens[0])

        bed_records = []
        culture_records = []
        abx_records = []

        base_time = start_date

        for i in range(n_patients):
            patient_id = f"P{random.randint(10000, 99999)}"
            patient_name = f"患者{i + 1:03d}"

            # 床位记录
            admission_date = base_time + timedelta(hours=i * random.randint(6, 24))
            bed_no = f"{random.randint(1, 20):02d}"

            bed_records.append(BedFlowRecord(
                patient_id=patient_id,
                patient_name=patient_name,
                admission_date=admission_date,
                discharge_date=end_date if i == n_patients - 1 else None,
                bed_no=bed_no,
                ward_code=ward["code"],
                ward_name=ward["name"],
                bed_status="occupied",
                admission_type="emergency",
                attending_doctor=random.choice(self._doctors),
                diagnosis=None
            ))

            # 微生物培养阳性记录
            specimen_time = admission_date + timedelta(days=random.randint(1, 3))
            culture_records.append(MicrobialCultureRecord(
                patient_id=patient_id,
                patient_name=patient_name,
                culture_id=f"MC{random.randint(100000, 999999)}",
                specimen_type="blood",
                specimen_collection_time=specimen_time,
                lab_receive_time=specimen_time + timedelta(hours=2),
                report_time=specimen_time + timedelta(hours=24),
                pathogen_code=pathogen["code"],
                pathogen_name=pathogen["name"],
                gram_stain=pathogen["gram"],
                is_positive=True,
                colony_count=random.uniform(100, 1000),
                colony_unit="CFU/mL",
                antibiotic_sensitivity=[],
                lab_code="LAB01",
                lab_name="检验科",
                performer=random.choice(self._doctors)
            ))

        return bed_records, abx_records, culture_records