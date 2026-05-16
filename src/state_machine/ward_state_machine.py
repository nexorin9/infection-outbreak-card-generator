"""
病房状态机模块
将床位流转、抗菌药物、微生物培养三源数据按患者ID+时间窗口串联，构建状态机
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from collections import defaultdict
import logging

from ..models import (
    BedFlowRecord,
    AntibioticOrderRecord,
    MicrobialCultureRecord,
    LinkedPatientRecord,
    OutbreakChain,
)


logger = logging.getLogger(__name__)


class WardStateMachine:
    """病房状态机

    将床位流转、抗菌药物、微生物培养三源数据按患者ID+时间窗口串联
    """

    def __init__(self, time_window_days: int = 7):
        """
        Args:
            time_window_days: 关联时间窗口天数，默认7天
        """
        self.time_window_days = time_window_days
        self.linked_records: Dict[str, LinkedPatientRecord] = {}

    def link_patient_records(
        self,
        bed_records: List[BedFlowRecord],
        abx_records: List[AntibioticOrderRecord],
        culture_records: List[MicrobialCultureRecord],
    ) -> List[LinkedPatientRecord]:
        """
        关联同一患者的床位流转、抗菌药物、微生物培养记录

        Args:
            bed_records: 床位流转记录列表
            abx_records: 抗菌药物医嘱记录列表
            culture_records: 微生物培养阳性记录列表

        Returns:
            LinkedPatientRecord列表
        """
        patient_ids = set()

        for rec in bed_records:
            patient_ids.add(rec.patient_id)
        for rec in abx_records:
            patient_ids.add(rec.patient_id)
        for rec in culture_records:
            patient_ids.add(rec.patient_id)

        self.linked_records = {}

        for pid in patient_ids:
            linked = LinkedPatientRecord(
                patient_id=pid,
                patient_name="",
            )

            linked.bed_records = [
                r for r in bed_records if r.patient_id == pid
            ]
            linked.antibiotic_records = [
                r for r in abx_records if r.patient_id == pid
            ]
            linked.culture_records = [
                r for r in culture_records if r.patient_id == pid
            ]

            if linked.bed_records:
                linked.patient_name = linked.bed_records[0].patient_name

            self.linked_records[pid] = linked

        logger.info(
            f"关联完成，共 {len(self.linked_records)} 名患者的记录"
        )
        return list(self.linked_records.values())

    def find_potential_outbreak_chain(
        self,
        linked_records: List[LinkedPatientRecord],
        pathogen: str,
        ward_code: str,
        time_window_hours: int = 48,
        min_cases: int = 2,
    ) -> List[OutbreakChain]:
        """
        从关联记录中查找可能的暴发链

        Args:
            linked_records: 关联后的患者记录列表
            pathogen: 目标病原菌
            ward_code: 病区代码
            time_window_hours: 时间窗口（小时）
            min_cases: 最小聚集病例数

        Returns:
            OutbreakChain列表
        """
        target_records = [
            r for r in linked_records
            if self._record_in_ward(r, ward_code)
            and self._record_has_pathogen(r, pathogen)
        ]

        if len(target_records) < min_cases:
            return []

        positive_times: List[datetime] = []
        for rec in target_records:
            for culture in rec.culture_records:
                if culture.pathogen_name == pathogen and culture.is_positive:
                    positive_times.append(culture.report_time)

        positive_times.sort()
        chains: List[OutbreakChain] = []

        i = 0
        while i < len(positive_times):
            window_start = positive_times[i]
            window_end = window_start + timedelta(hours=time_window_hours)

            window_cases = [
                rec for rec in target_records
                if self._has_positive_in_window(rec, pathogen, window_start, window_end)
            ]

            if len(window_cases) >= min_cases:
                involved_patients = [rec.patient_id for rec in window_cases]
                chain_id = f"OC-{pathogen[:4]}-{ward_code}-{window_start.strftime('%Y%m%d%H%M')}"

                chain = OutbreakChain(
                    chain_id=chain_id,
                    pathogen=pathogen,
                    ward_code=ward_code,
                    ward_name=window_cases[0].bed_records[0].ward_name if window_cases and window_cases[0].bed_records else ward_code,
                    time_window_start=window_start,
                    time_window_end=window_end,
                    involved_patients=involved_patients,
                    linked_records=window_cases,
                    cluster_size=len(window_cases),
                    risk_level=self._calculate_risk(window_cases),
                )
                chains.append(chain)

                for t in positive_times[i:]:
                    if window_start <= t <= window_end:
                        i += 1
                    else:
                        break
            else:
                i += 1

        logger.info(f"发现 {len(chains)} 条可能的暴发链")
        return chains

    def _record_in_ward(self, record: LinkedPatientRecord, ward_code: str) -> bool:
        """检查记录是否属于指定病区"""
        if not record.bed_records:
            return False
        return any(r.ward_code == ward_code for r in record.bed_records)

    def _record_has_pathogen(self, record: LinkedPatientRecord, pathogen: str) -> bool:
        """检查记录是否包含指定病原菌"""
        return any(
            c.pathogen_name == pathogen and c.is_positive
            for c in record.culture_records
        )

    def _has_positive_in_window(
        self,
        record: LinkedPatientRecord,
        pathogen: str,
        window_start: datetime,
        window_end: datetime,
    ) -> bool:
        """检查记录是否在时间窗口内有所选病原菌阳性"""
        for culture in record.culture_records:
            if (culture.pathogen_name == pathogen
                    and culture.is_positive
                    and window_start <= culture.report_time <= window_end):
                return True
        return False

    def _calculate_risk(self, records: List[LinkedPatientRecord]) -> str:
        """计算风险等级"""
        high_risk_abx = ["碳青霉烯", "万古霉素", "替加环素"]
        critical_count = 0

        for rec in records:
            for abx in rec.antibiotic_records:
                if any(drug in abx.drug_name for drug in high_risk_abx):
                    critical_count += 1
                    break

        ratio = critical_count / len(records) if records else 0

        if ratio >= 0.5:
            return "critical"
        elif ratio >= 0.3:
            return "high"
        elif ratio >= 0.15:
            return "medium"
        else:
            return "low"

    def build_state_timeline(
        self,
        record: LinkedPatientRecord,
    ) -> List[Dict]:
        """
        为单个患者构建状态时间线

        Args:
            record: 关联后的患者记录

        Returns:
            时间线事件列表，按时间排序
        """
        events = []

        for bed in record.bed_records:
            events.append({
                "time": bed.admission_date,
                "type": "admission",
                "description": f"入院，住 {bed.bed_no} 床（{bed.ward_name}）",
                "data": bed,
            })
            if bed.discharge_date:
                events.append({
                    "time": bed.discharge_date,
                    "type": "discharge",
                    "description": f"出院",
                    "data": bed,
                })
            if bed.bed_status:
                events.append({
                    "time": bed.admission_date,
                    "type": "bed_status",
                    "description": f"床位状态: {bed.bed_status}",
                    "data": bed,
                })

        for abx in record.antibiotic_records:
            events.append({
                "time": abx.start_time,
                "type": "abx_start",
                "description": f"开始 {abx.drug_name} {abx.dosage}{abx.dosage_unit}",
                "data": abx,
            })
            if abx.end_time:
                events.append({
                    "time": abx.end_time,
                    "type": "abx_end",
                    "description": f"停止 {abx.drug_name}",
                    "data": abx,
                })

        for culture in record.culture_records:
            result = "阳性" if culture.is_positive else "阴性"
            events.append({
                "time": culture.report_time,
                "type": "culture",
                "description": f"微生物培养: {culture.pathogen_name} {result}",
                "data": culture,
            })

        events.sort(key=lambda x: x["time"])
        return events


def link_patient_records(
    bed_records: List[BedFlowRecord],
    abx_records: List[AntibioticOrderRecord],
    culture_records: List[MicrobialCultureRecord],
    time_window_days: int = 7,
) -> List[LinkedPatientRecord]:
    """
    便捷函数：关联患者记录

    Args:
        bed_records: 床位流转记录列表
        abx_records: 抗菌药物医嘱记录列表
        culture_records: 微生物培养阳性记录列表
        time_window_days: 关联时间窗口天数

    Returns:
        LinkedPatientRecord列表
    """
    sm = WardStateMachine(time_window_days=time_window_days)
    return sm.link_patient_records(bed_records, abx_records, culture_records)


def find_potential_outbreak_chain(
    linked_records: List[LinkedPatientRecord],
    pathogen: str,
    ward_code: str,
    time_window_hours: int = 48,
    min_cases: int = 2,
) -> List[OutbreakChain]:
    """
    便捷函数：查找可能的暴发链

    Args:
        linked_records: 关联后的患者记录列表
        pathogen: 目标病原菌
        ward_code: 病区代码
        time_window_hours: 时间窗口（小时）
        min_cases: 最小聚集病例数

    Returns:
        OutbreakChain列表
    """
    sm = WardStateMachine()
    return sm.find_potential_outbreak_chain(
        linked_records, pathogen, ward_code,
        time_window_hours, min_cases,
    )