"""报告导出模块 - 支持推理卡和评分报告导出为Excel格式"""
from typing import List, Dict, Any
import pandas as pd
from datetime import datetime


class ReportExporter:
    """报告导出器"""

    def __init__(self):
        self.supported_formats = ['xlsx', 'csv']

    def export_cards_to_excel(self, cards: List[Any], output_path: str) -> bool:
        """导出推理卡到Excel文件

        Args:
            cards: ReasoningCard对象列表
            output_path: 输出文件路径

        Returns:
            bool: 导出是否成功
        """
        try:
            data = []
            for card in cards:
                card_data = {
                    '卡ID': getattr(card, 'card_id', ''),
                    '标题': getattr(card, 'title', ''),
                    '描述': getattr(card, 'description', ''),
                    '证据区': getattr(card, 'evidence_zone', ''),
                    '检查选项': '; '.join(getattr(card, 'check_options', [])) if hasattr(card, 'check_options') and isinstance(card.check_options, list) else str(getattr(card, 'check_options', '')),
                    '评分区': getattr(card, 'score_area', ''),
                }
                data.append(card_data)

            df = pd.DataFrame(data)

            # 添加汇总sheet
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # 推理卡详情
                df.to_excel(writer, sheet_name='推理卡详情', index=False)

                # 汇总统计
                summary = {
                    '统计项': ['总卡数', '生成时间'],
                    '数值': [len(cards), datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
                }
                summary_df = pd.DataFrame(summary)
                summary_df.to_excel(writer, sheet_name='汇总', index=False)

            return True

        except Exception as e:
            print(f"导出推理卡失败: {e}")
            return False

    def export_cards_to_csv(self, cards: List[Any], output_path: str) -> bool:
        """导出推理卡到CSV文件

        Args:
            cards: ReasoningCard对象列表
            output_path: 输出文件路径

        Returns:
            bool: 导出是否成功
        """
        try:
            data = []
            for card in cards:
                card_data = {
                    '卡ID': getattr(card, 'card_id', ''),
                    '标题': getattr(card, 'title', ''),
                    '描述': getattr(card, 'description', ''),
                    '证据区': getattr(card, 'evidence_zone', ''),
                    '检查选项': '; '.join(getattr(card, 'check_options', [])) if hasattr(card, 'check_options') and isinstance(card.check_options, list) else str(getattr(card, 'check_options', '')),
                    '评分区': getattr(card, 'score_area', ''),
                }
                data.append(card_data)

            df = pd.DataFrame(data)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            return True

        except Exception as e:
            print(f"导出推理卡CSV失败: {e}")
            return False

    def export_score_report_to_excel(self, scores: Dict[str, Any], output_path: str) -> bool:
        """导出评分报告到Excel文件

        Args:
            scores: 评分数据字典
            output_path: 输出文件路径

        Returns:
            bool: 导出是否成功
        """
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # 总览
                overview_data = [
                    ['评估维度', '分数'],
                    ['检测准确度', scores.get('detection_accuracy', 0)],
                    ['时间线正确性', scores.get('timeline_correctness', 0)],
                    ['风险评估', scores.get('risk_assessment', 0)],
                    ['总分', scores.get('total_score', 0)],
                ]
                overview_df = pd.DataFrame(overview_data[1:], columns=overview_data[0])
                overview_df.to_excel(writer, sheet_name='评分总览', index=False)

                # 详细评分（如果存在）
                if 'details' in scores:
                    details_data = []
                    for detail in scores.get('details', []):
                        details_data.append([
                            detail.get('card_id', ''),
                            detail.get('dimension', ''),
                            detail.get('score', 0),
                            detail.get('comment', ''),
                        ])
                    if details_data:
                        details_df = pd.DataFrame(details_data, columns=['卡ID', '维度', '分数', '评语'])
                        details_df.to_excel(writer, sheet_name='详细评分', index=False)

                # 建议（如果存在）
                if 'recommendations' in scores:
                    rec_data = []
                    for rec in scores.get('recommendations', []):
                        rec_data.append([rec])
                    if rec_data:
                        rec_df = pd.DataFrame(rec_data, columns=['改进建议'])
                        rec_df.to_excel(writer, sheet_name='改进建议', index=False)

            return True

        except Exception as e:
            print(f"导出评分报告失败: {e}")
            return False

    def export_score_report_to_csv(self, scores: Dict[str, Any], output_path: str) -> bool:
        """导出评分报告到CSV文件

        Args:
            scores: 评分数据字典
            output_path: 输出文件路径

        Returns:
            bool: 导出是否成功
        """
        try:
            rows = []
            rows.append(['评估维度', '分数'])
            rows.append(['检测准确度', scores.get('detection_accuracy', 0)])
            rows.append(['时间线正确性', scores.get('timeline_correctness', 0)])
            rows.append(['风险评估', scores.get('risk_assessment', 0)])
            rows.append(['总分', scores.get('total_score', 0)])

            df = pd.DataFrame(rows[1:], columns=rows[0])
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            return True

        except Exception as e:
            print(f"导出评分报告CSV失败: {e}")
            return False


def export_cards(cards: List[Any], output_path: str, format: str = 'xlsx') -> bool:
    """便捷导出函数

    Args:
        cards: ReasoningCard对象列表
        output_path: 输出文件路径
        format: 导出格式 ('xlsx' 或 'csv')

    Returns:
        bool: 导出是否成功
    """
    exporter = ReportExporter()
    if format == 'csv':
        return exporter.export_cards_to_csv(cards, output_path)
    return exporter.export_cards_to_excel(cards, output_path)


def export_score_report(scores: Dict[str, Any], output_path: str, format: str = 'xlsx') -> bool:
    """便捷评分报告导出函数

    Args:
        scores: 评分数据字典
        output_path: 输出文件路径
        format: 导出格式 ('xlsx' 或 'csv')

    Returns:
        bool: 导出是否成功
    """
    exporter = ReportExporter()
    if format == 'csv':
        return exporter.export_score_report_to_csv(scores, output_path)
    return exporter.export_score_report_to_excel(scores, output_path)