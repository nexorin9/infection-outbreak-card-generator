"""
时间窗规则引擎
实现院感暴发判断规则，支持自定义时间窗口和病例数阈值
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from collections import defaultdict

from ..models import (
    LinkedPatientRecord,
    OutbreakChain,
    MicrobialCultureRecord,
    BedFlowRecord,
    AntibioticOrderRecord
)


class TimeWindowEngine:
    """时间窗规则引擎

    用于检测院感暴发聚集事件，支持：
    - 自定义时间窗口（如48小时）
    - 病例数阈值（如≥2例同病原菌）
    - 按病区/病原菌多维度检测
    """

    def __init__(self, time_window_hours: int = 48, min_cases: int = 2):
        """初始化规则引擎

        Args:
            time_window_hours: 时间窗口大小（小时），默认48小时
            min_cases: 最小聚集病例数，默认2例
        """
        self.time_window_hours = time_window_hours
        self.min_cases = min_cases

    def check_outbreak_criteria(
        self,
        records: List[MicrobialCultureRecord],
        time_window_hours: Optional[int] = None,
        min_cases: Optional[int] = None
    ) -> Dict[str, any]:
        """检查是否符合暴发判断标准

        Args:
            records: 微生物培养记录列表
            time_window_hours: 时间窗口（小时），None则使用默认值
            min_cases: 最小病例数，None则使用默认值

        Returns:
            包含检测结果的字典：
            {
                "is_outbreak": bool,
                "total_positive_cases": int,
                "clusters": List[Dict],
                "time_window_used": int,
                "min_cases_used": int
            }
        """
        tw = time_window_hours or self.time_window_hours
        mc = min_cases or self.min_cases

        # 按病原菌分组
        pathogen_groups = defaultdict(list)
        for record in records:
            if record.is_positive:
                pathogen_groups[record.pathogen_name].append(record)

        clusters = []
        total_positive = sum(len(v) for v in pathogen_groups.values())

        # 对每个病原菌检测聚集
        for pathogen, culture_records in pathogen_groups.items():
            # 按病区分组
            ward_groups = defaultdict(list)
            for record in culture_records:
                ward_groups[record.lab_name].append(record)

            # 检测每个病区内的聚集
            for ward_name, ward_records in ward_groups.items():
                detected = self._detect_clusters_by_ward(
                    ward_records, pathogen, ward_name, tw
                )
                clusters.extend(detected)

        # 判断是否有暴发（至少有一个高风险聚集）
        has_outbreak = any(
            c.get("risk_level") in ("high", "critical") and c["case_count"] >= mc
            for c in clusters
        )

        return {
            "is_outbreak": has_outbreak,
            "total_positive_cases": total_positive,
            "clusters": clusters,
            "time_window_used": tw,
            "min_cases_used": mc
        }

    def _detect_clusters_by_ward(
        self,
        records: List[MicrobialCultureRecord],
        pathogen: str,
        ward_name: str,
        time_window_hours: int
    ) -> List[Dict]:
        """检测单个病区内的聚集

        Args:
            records: 某病区的阳性培养记录
            pathogen: 病原菌名称
            ward_name: 病区名称
            time_window_hours: 时间窗口（小时）

        Returns:
            聚集列表
        """
        if len(records) < self.min_cases:
            return []

        # 按时间排序
        sorted_records = sorted(records, key=lambda r: r.specimen_collection_time)

        clusters = []
        i = 0

        while i < len(sorted_records):
            current_record = sorted_records[i]
            cluster_patients = [current_record.patient_id]
            cluster_times = [current_record.specimen_collection_time]
            cluster_records = [current_record]

            j = i + 1
            while j < len(sorted_records):
                next_record = sorted_records[j]
                # 检查是否在时间窗口内
                time_diff = (
                    next_record.specimen_collection_time - current_record.specimen_collection_time
                ).total_seconds() / 3600

                if time_diff <= time_window_hours:
                    cluster_patients.append(next_record.patient_id)
                    cluster_times.append(next_record.specimen_collection_time)
                    cluster_records.append(next_record)
                    j += 1
                else:
                    break

            # 只保留病例数达到阈值的聚集
            if len(cluster_patients) >= self.min_cases:
                # 计算时间窗范围
                window_start = min(cluster_times)
                window_end = max(cluster_times)

                # 计算风险等级
                risk_level = self._calculate_risk_level(
                    len(cluster_patients), time_window_hours, window_end
                )

                cluster_id = f"CLUSTER-{pathogen[:4]}-{ward_name[:4]}-{window_start.strftime('%Y%m%d%H%M')}"
                clusters.append({
                    "cluster_id": cluster_id,
                    "pathogen": pathogen,
                    "ward_name": ward_name,
                    "case_count": len(cluster_patients),
                    "patient_ids": cluster_patients,
                    "time_window_start": window_start,
                    "time_window_end": window_end,
                    "time_span_hours": (window_end - window_start).total_seconds() / 3600,
                    "risk_level": risk_level,
                    "culture_records": cluster_records
                })

            i = j if j > i else i + 1

        return clusters

    def _calculate_risk_level(
        self,
        case_count: int,
        time_window_hours: int,
        latest_time: datetime
    ) -> str:
        """计算风险等级

        Args:
            case_count: 病例数
            time_window_hours: 时间窗口
            latest_time: 最近一例的时间

        Returns:
            风险等级：low/medium/high/critical
        """
        # 时间窗口内病例密度
        density = case_count / time_window_hours if time_window_hours > 0 else case_count

        # 超过时间阈值但未超过2倍：高
        if latest_time > datetime.now() - timedelta(hours=24):
            if case_count >= 5:
                return "critical"
            elif case_count >= 3:
                return "high"
            elif case_count >= 2:
                return "medium"
        else:
            if case_count >= 5:
                return "high"
            elif case_count >= 3:
                return "medium"

        return "low"

    def detect_cluster(
        self,
        records: List[MicrobialCultureRecord],
        pathogen: str,
        ward: str,
        time_window: Optional[int] = None
    ) -> List[Dict]:
        """检测特定病原菌在特定病区的聚集

        Args:
            records: 微生物培养记录列表
            pathogen: 病原菌名称（精确匹配）
            ward: 病区名称（精确匹配）
            time_window: 时间窗口（小时），None则使用默认值

        Returns:
            检测到的聚集列表
        """
        tw = time_window or self.time_window_hours

        # 筛选特定病原菌和病区的阳性记录
        filtered = [
            r for r in records
            if r.is_positive
            and r.pathogen_name == pathogen
            and r.lab_name == ward
        ]

        # 按时间排序
        sorted_records = sorted(filtered, key=lambda r: r.specimen_collection_time)

        clusters = []
        i = 0

        while i < len(sorted_records):
            current_record = sorted_records[i]
            cluster_patients = [current_record.patient_id]
            cluster_times = [current_record.specimen_collection_time]
            cluster_records = [current_record]

            j = i + 1
            while j < len(sorted_records):
                next_record = sorted_records[j]
                time_diff = (
                    next_record.specimen_collection_time - current_record.specimen_collection_time
                ).total_seconds() / 3600

                if time_diff <= tw:
                    cluster_patients.append(next_record.patient_id)
                    cluster_times.append(next_record.specimen_collection_time)
                    cluster_records.append(next_record)
                    j += 1
                else:
                    break

            if len(cluster_patients) >= self.min_cases:
                window_start = min(cluster_times)
                window_end = max(cluster_times)
                risk_level = self._calculate_risk_level(
                    len(cluster_patients), tw, window_end
                )

                cluster_id = f"CLUSTER-{pathogen[:4]}-{ward[:4]}-{window_start.strftime('%Y%m%d%H%M')}"
                clusters.append({
                    "cluster_id": cluster_id,
                    "pathogen": pathogen,
                    "ward_name": ward,
                    "case_count": len(cluster_patients),
                    "patient_ids": cluster_patients,
                    "time_window_start": window_start,
                    "time_window_end": window_end,
                    "time_span_hours": (window_end - window_start).total_seconds() / 3600,
                    "risk_level": risk_level,
                    "culture_records": cluster_records
                })

            i = j if j > i else i + 1

        return clusters

    def create_outbreak_chains(
        self,
        clusters: List[Dict],
        linked_records_map: Dict[str, LinkedPatientRecord]
    ) -> List[OutbreakChain]:
        """从检测到的聚集创建暴发链

        Args:
            clusters: 检测到的聚集列表
            linked_records_map: 患者ID到关联记录的映射

        Returns:
            暴发链列表
        """
        outbreak_chains = []

        for cluster in clusters:
            chain_id = cluster["cluster_id"]
            involved_patients = cluster["patient_ids"]

            # 收集每个患者的所有关联记录
            linked_records = []
            for patient_id in involved_patients:
                if patient_id in linked_records_map:
                    linked_records.append(linked_records_map[patient_id])

            chain = OutbreakChain(
                chain_id=chain_id,
                pathogen=cluster["pathogen"],
                ward_code=self._normalize_ward_code(cluster["ward_name"]),
                ward_name=cluster["ward_name"],
                time_window_start=cluster["time_window_start"],
                time_window_end=cluster["time_window_end"],
                involved_patients=involved_patients,
                linked_records=linked_records,
                cluster_size=cluster["case_count"],
                risk_level=cluster["risk_level"],
                notes=f"检测到{cluster['case_count']}例{cluster['pathogen']}感染聚集"
            )
            outbreak_chains.append(chain)

        return outbreak_chains

    def _normalize_ward_code(self, ward_name: str) -> str:
        """将病区名称规范化为病区代码

        Args:
            ward_name: 病区名称

        Returns:
            病区代码
        """
        # 简单实现：取拼音首字母或简化名称
        # 实际应用中应从配置或映射表获取
        return ward_name.replace("科", "").replace("病区", "").replace("室", "")[:8]