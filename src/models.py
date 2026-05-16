"""
数据模型定义
定义床位流转、抗菌药物医嘱、微生物培养阳性数据的数据结构
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class LISVendor(Enum):
    """LIS厂商枚举"""
    RUIMEI = "ruimei"       # 瑞美
    RUIHE = "ruihe"         # 杏和(ruihe)
    DONGSOFT = "dongsoft"    # 东软
    UNKNOWN = "unknown"


@dataclass
class BedFlowRecord:
    """床位流转记录

    记录患者在院期间的床位变动情况，包括入院、转科、出院等事件
    """
    patient_id: str                    # 患者ID
    patient_name: str                   # 患者姓名（脱敏）
    admission_date: datetime           # 入院日期时间
    discharge_date: Optional[datetime] # 出院日期时间（若未出院为None）
    bed_no: str                         # 床位号
    ward_code: str                       # 病区代码
    ward_name: str                      # 病区名称
    bed_status: str                     # 床位状态：occupied/vacant/cleaning
    admission_type: str                 # 入院类型：emergency/planned/transfer
    attending_doctor: str              # 主诊医师（脱敏）
    diagnosis: Optional[str]            # 入出院诊断

    def __post_init__(self):
        """数据类型校验"""
        if isinstance(self.admission_date, str):
            self.admission_date = datetime.fromisoformat(self.admission_date)
        if isinstance(self.discharge_date, str):
            self.discharge_date = datetime.fromisoformat(self.discharge_date) if self.discharge_date else None


@dataclass
class AntibioticOrderRecord:
    """抗菌药物医嘱记录

    记录患者抗菌药物使用情况，包括药品名称、剂量、用法、开始/结束时间等
    """
    patient_id: str                    # 患者ID
    patient_name: str                  # 患者姓名（脱敏）
    order_id: str                       # 医嘱ID
    drug_code: str                      # 药品编码
    drug_name: str                      # 药品名称
    dosage: float                       # 剂量
    dosage_unit: str                    # 剂量单位（g/mg/ml等）
    administration_route: str            # 给药途径：iv/im/oral/topical等
    frequency: str                      # 用药频率：qd/bid/tid/qid/prn等
    start_time: datetime               # 医嘱开始时间
    end_time: Optional[datetime]       # 医嘱结束时间（若未停止为None）
    prescriber: str                     # 开具医师（脱敏）
    department: str                     # 开具科室
    antibiotic_category: str            # 抗菌药物类别：broad_spectrum/narrow_spectrum/carapenem等

    def __post_init__(self):
        """数据类型校验"""
        if isinstance(self.start_time, str):
            self.start_time = datetime.fromisoformat(self.start_time)
        if isinstance(self.end_time, str):
            self.end_time = datetime.fromisoformat(self.end_time) if self.end_time else None

    @property
    def duration_hours(self) -> Optional[float]:
        """计算用药时长（小时）"""
        if self.end_time:
            delta = self.end_time - self.start_time
            return delta.total_seconds() / 3600
        return None


@dataclass
class MicrobialCultureRecord:
    """微生物培养阳性记录

    记录患者微生物培养结果，包括送检标本、培养病原菌、阳性时间、药敏结果等
    """
    patient_id: str                     # 患者ID
    patient_name: str                   # 患者姓名（脱敏）
    culture_id: str                     # 培养单号
    specimen_type: str                  # 标本类型：blood/urine/sputum/wound/other
    specimen_collection_time: datetime  # 标本采集时间
    lab_receive_time: datetime         # 实验室接收时间
    report_time: datetime              # 报告时间
    pathogen_code: str                 # 病原菌编码
    pathogen_name: str                 # 病原菌名称
    gram_stain: str                    # 革兰氏染色：gram_positive/gram_negative/ fungus
    is_positive: bool                  # 是否阳性
    colony_count: Optional[float] = None      # 菌落计数（若适用）
    colony_unit: str = ""              # 菌落计数单位
    antibiotic_sensitivity: List[dict] = field(default_factory=list)  # 药敏结果列表
    lab_code: str = ""                 # 实验室编码
    lab_name: str = ""                 # 实验室/检验科名称
    performer: str = ""                # 检验者（脱敏）

    def __post_init__(self):
        """数据类型校验"""
        if isinstance(self.specimen_collection_time, str):
            self.specimen_collection_time = datetime.fromisoformat(self.specimen_collection_time)
        if isinstance(self.lab_receive_time, str):
            self.lab_receive_time = datetime.fromisoformat(self.lab_receive_time)
        if isinstance(self.report_time, str):
            self.report_time = datetime.fromisoformat(self.report_time)

    @property
    def time_to_positive_hours(self) -> float:
        """从采集到报告的时长（小时）"""
        delta = self.report_time - self.specimen_collection_time
        return delta.total_seconds() / 3600


@dataclass
class LinkedPatientRecord:
    """串联后的患者记录

    将同一患者的床位流转、抗菌药物、微生物培养记录按时间串联
    """
    patient_id: str
    patient_name: str
    bed_records: List[BedFlowRecord] = field(default_factory=list)
    antibiotic_records: List[AntibioticOrderRecord] = field(default_factory=list)
    culture_records: List[MicrobialCultureRecord] = field(default_factory=list)

    @property
    def earliest_admission(self) -> Optional[datetime]:
        """最早入院时间"""
        if not self.bed_records:
            return None
        return min(r.admission_date for r in self.bed_records)

    @property
    def latest_discharge(self) -> Optional[datetime]:
        """最晚出院时间"""
        if not self.bed_records:
            return None
        discharge_dates = [r.discharge_date for r in self.bed_records if r.discharge_date]
        return max(discharge_dates) if discharge_dates else None


@dataclass
class OutbreakChain:
    """暴发链记录

    记录可能构成院感暴发的病例链
    """
    chain_id: str                       # 链ID
    pathogen: str                       # 病原菌名称
    ward_code: str                      # 暴发病区代码
    ward_name: str                      # 暴发病区名称
    time_window_start: datetime        # 时间窗开始
    time_window_end: datetime          # 时间窗结束
    involved_patients: List[str] = field(default_factory=list)       # 涉及患者ID列表
    linked_records: List[LinkedPatientRecord] = field(default_factory=list)
    cluster_size: int = 0               # 聚集病例数
    risk_level: str = "low"             # 风险等级：low/medium/high/critical
    notes: str = ""                     # 备注


@dataclass
class ReasoningCard:
    """推理卡数据模型

    每张推理卡对应一个数据检查点，用于感控专员桌面推演培训
    """
    card_id: str                        # 卡片ID
    title: str                          # 卡片标题
    description: str                    # 卡片描述
    evidence_zone: dict                # 证据区数据
    check_options: List[dict]          # 判断选项列表
    score_area: dict                   # 评分填卡区
    related_chain: Optional[str] = None  # 关联的暴发链ID

    @classmethod
    def from_outbreak_chain(cls, chain: OutbreakChain, card_index: int) -> "ReasoningCard":
        """从暴发链生成单张推理卡"""
        return cls(
            card_id=f"RC-{chain.chain_id}-{card_index:03d}",
            title=f"【{chain.pathogen}】聚集病例核查",
            description=f"病区 {chain.ward_name} 在 {chain.time_window_start.strftime('%Y-%m-%d %H:%M')} "
                        f"至 {chain.time_window_end.strftime('%Y-%m-%d %H:%M')} 期间发现 "
                        f"{chain.cluster_size} 例{chain.pathogen}感染，请核查以下证据：",
            evidence_zone={
                "pathogen": chain.pathogen,
                "ward": chain.ward_name,
                "time_range": f"{chain.time_window_start.strftime('%Y-%m-%d %H:%M')} ~ {chain.time_window_end.strftime('%Y-%m-%d %H:%M')}",
                "patient_count": chain.cluster_size,
                "patient_ids": chain.involved_patients,
                "risk_level": chain.risk_level,
            },
            check_options=[
                {"option_id": "A", "text": "确认聚集，排除污染", "score_key": "confirm_positive"},
                {"option_id": "B", "text": "需进一步调查", "score_key": "need_investigation"},
                {"option_id": "C", "text": "排除聚集（散发）", "score_key": "exclude_cluster"},
                {"option_id": "D", "text": "上报院感科", "score_key": "report_to_ipc"},
            ],
            score_area={
                "total_score": 0,
                "max_score": 10,
                "evaluation_criteria": "根据选项正确性综合评分",
            },
            related_chain=chain.chain_id,
        )