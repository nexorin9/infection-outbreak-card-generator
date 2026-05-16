"""
评分引擎模块
基于推理卡答案键实现评分引擎，计算培训评分并输出报告
"""
from typing import Dict, List, Any
from dataclasses import dataclass


@dataclass
class ScoreResult:
    """评分结果"""
    card_id: str
    option_id: str
    score: float
    max_score: float
    evaluation: str


class ScoringEngine:
    """评分引擎"""

    # 选项正确性评分标准
    SCORE_KEYS = {
        'confirm_positive': {'A': 10, 'B': 7, 'C': 3, 'D': 8},
        'need_investigation': {'A': 5, 'B': 10, 'C': 6, 'D': 7},
        'exclude_cluster': {'A': 3, 'B': 6, 'C': 10, 'D': 5},
        'report_to_ipc': {'A': 6, 'B': 7, 'C': 5, 'D': 10},
    }

    # 评价等级阈值
    GRADE_THRESHOLDS = [
        (9, 'A', '优秀'),
        (7, 'B', '良好'),
        (5, 'C', '合格'),
        (0, 'D', '不合格'),
    ]

    def __init__(self):
        self.results: List[ScoreResult] = []

    def calculate_score(self, answers: Dict[str, str], card_key: str = None) -> float:
        """计算单张卡片得分

        Args:
            answers: 答案字典，格式 {card_id: option_id}
            card_key: 卡片对应的评分键

        Returns:
            得分
        """
        if card_key not in self.SCORE_KEYS:
            return 0.0

        option_id = answers.get('selected_option', '')
        score_map = self.SCORE_KEYS[card_key]
        return score_map.get(option_id, 0.0)

    def calculate_total_score(self, answers: List[Dict], cards: List) -> Dict[str, Any]:
        """计算总分

        Args:
            answers: 答案列表
            cards: 卡片列表

        Returns:
            总分结果
        """
        total = 0.0
        max_total = 0.0
        details = []

        for answer, card in zip(answers, cards):
            card_id = answer.get('card_id', card.card_id)
            score_key = self._get_score_key(card)
            max_score = 10.0

            score = self.calculate_score(answer, score_key)
            total += score
            max_total += max_score

            evaluation = self._get_evaluation(score, max_score)

            result = ScoreResult(
                card_id=card_id,
                option_id=answer.get('selected_option', ''),
                score=score,
                max_score=max_score,
                evaluation=evaluation,
            )
            details.append(result)

        percentage = (total / max_total * 100) if max_total > 0 else 0
        grade = self._get_final_grade(percentage)

        return {
            'total_score': total,
            'max_score': max_total,
            'percentage': percentage,
            'grade': grade,
            'details': details,
        }

    def generate_score_report(self, scores: Dict[str, Any]) -> str:
        """生成评分报告

        Args:
            scores: 分数数据

        Returns:
            格式化的报告文本
        """
        lines = []
        lines.append("=" * 50)
        lines.append("        感控桌面推演培训评分报告")
        lines.append("=" * 50)
        lines.append("")

        # 总体评分
        lines.append(f"总分: {scores.get('total_score', 0):.1f} / {scores.get('max_score', 0):.1f}")
        lines.append(f"得分率: {scores.get('percentage', 0):.1f}%")
        lines.append(f"评级: {scores.get('grade', 'N/A')}")
        lines.append("")

        # 详细评分
        lines.append("-" * 50)
        lines.append("详细评分:")
        lines.append("-" * 50)

        for detail in scores.get('details', []):
            lines.append(f"  {detail.card_id}: {detail.option_id} → {detail.score:.1f}分 ({detail.evaluation})")

        lines.append("")
        lines.append("-" * 50)
        lines.append("评价标准:")
        lines.append("  A (优秀): 90%以上")
        lines.append("  B (良好): 70%-89%")
        lines.append("  C (合格): 50%-69%")
        lines.append("  D (不合格): 50%以下")
        lines.append("=" * 50)

        return "\n".join(lines)

    def _get_score_key(self, card) -> str:
        """从卡片获取评分键"""
        for opt in card.check_options:
            if 'score_key' in opt:
                return opt['score_key']
        return 'need_investigation'

    def _get_evaluation(self, score: float, max_score: float) -> str:
        """获取评价"""
        percentage = (score / max_score * 100) if max_score > 0 else 0
        for threshold, grade, desc in self.GRADE_THRESHOLDS:
            if percentage >= threshold * 10:
                return desc
        return '不合格'

    def _get_final_grade(self, percentage: float) -> str:
        """获取最终评级"""
        for threshold, grade, desc in self.GRADE_THRESHOLDS:
            if percentage >= threshold * 10:
                return f"{grade} ({desc})"
        return "D (不合格)"


def calculate_score(answers: Dict[str, str], card_key: str) -> float:
    """计算评分的便捷函数"""
    engine = ScoringEngine()
    return engine.calculate_score(answers, card_key)


def generate_score_report(scores: Dict[str, Any]) -> str:
    """生成评分报告的便捷函数"""
    engine = ScoringEngine()
    return engine.generate_score_report(scores)