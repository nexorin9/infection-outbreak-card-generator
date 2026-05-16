"""
推理卡数据模型模块
定义推理卡的数据结构，包含检查点描述、证据区、判断选项、评分填卡区
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime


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
    def from_outbreak_chain(cls, chain, card_index: int) -> "ReasoningCard":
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

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "card_id": self.card_id,
            "title": self.title,
            "description": self.description,
            "evidence_zone": self.evidence_zone,
            "check_options": self.check_options,
            "score_area": self.score_area,
            "related_chain": self.related_chain,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ReasoningCard":
        """从字典创建"""
        return cls(
            card_id=data["card_id"],
            title=data["title"],
            description=data["description"],
            evidence_zone=data["evidence_zone"],
            check_options=data["check_options"],
            score_area=data["score_area"],
            related_chain=data.get("related_chain"),
        )