"""
PDF推理卡生成器
基于 reportlab 生成可打印的推理卡 PDF，支持多卡分页、证据区高亮
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from typing import List
import os


class PDFCardGenerator:
    """PDF推理卡生成器"""

    def __init__(self):
        self.page_width, self.page_height = A4
        self.margin = 15 * mm
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _setup_styles(self):
        """设置样式"""
        # 标题样式
        self.title_style = ParagraphStyle(
            'CardTitle',
            parent=self.styles['Heading1'],
            fontSize=14,
            textColor=colors.HexColor('#1a365d'),
            spaceAfter=6 * mm,
            alignment=TA_CENTER,
        )

        # 描述样式
        self.desc_style = ParagraphStyle(
            'CardDesc',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            spaceAfter=6 * mm,
            leading=14,
        )

        # 证据区标题样式
        self.evidence_title_style = ParagraphStyle(
            'EvidenceTitle',
            parent=self.styles['Heading2'],
            fontSize=11,
            textColor=colors.HexColor('#2d3748'),
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
        )

        # 证据区内容样式
        self.evidence_style = ParagraphStyle(
            'EvidenceContent',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#4a5568'),
            spaceAfter=2 * mm,
            leading=12,
        )

        # 选项样式
        self.option_style = ParagraphStyle(
            'Option',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            spaceAfter=3 * mm,
            leftIndent=10 * mm,
        )

        # 评分区样式
        self.score_style = ParagraphStyle(
            'Score',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#718096'),
            spaceBefore=6 * mm,
        )

        # 页脚样式
        self.footer_style = ParagraphStyle(
            'Footer',
            parent=self.styles['Normal'],
            fontSize=8,
            textColor=colors.HexColor('#a0aec0'),
            alignment=TA_CENTER,
        )

    def generate_cards_pdf(self, cards: List, output_path: str) -> bool:
        """生成推理卡 PDF

        Args:
            cards: ReasoningCard 列表
            output_path: 输出路径

        Returns:
            是否成功
        """
        if not cards:
            return False

        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=self.margin,
            rightMargin=self.margin,
            topMargin=self.margin,
            bottomMargin=self.margin,
        )

        story = []
        card_count = len(cards)

        for idx, card in enumerate(cards):
            # 渲染单卡内容
            self._render_card(story, card, idx + 1, card_count)

            # 非最后一页添加分页
            if idx < card_count - 1:
                story.append(PageBreak())

        # 添加页脚
        self._add_footer(story)

        doc.build(story)
        return True

    def _render_card(self, story, card, card_num: int, total: int):
        """渲染单卡内容

        Args:
            story: reportlab story 列表
            card: ReasoningCard 实例
            card_num: 当前卡号
            total: 总卡数
        """
        # 卡片标题
        title_text = f"{card.title} <font size='9' color='#718096'>[第 {card_num}/{total} 张]</font>"
        story.append(Paragraph(title_text, self.title_style))
        story.append(Spacer(1, 3 * mm))

        # 分割线
        story.append(self._create_divider())

        # 描述
        story.append(Paragraph(card.description, self.desc_style))
        story.append(Spacer(1, 4 * mm))

        # 证据区
        story.append(Paragraph("📋 证据区", self.evidence_title_style))
        evidence_data = self._build_evidence_table(card.evidence_zone)
        story.append(evidence_data)
        story.append(Spacer(1, 4 * mm))

        # 判断选项区
        story.append(Paragraph("🔍 判断选项", self.evidence_title_style))
        for opt in card.check_options:
            opt_text = f"<b>{opt.get('option_id', '')}.</b> {opt.get('text', '')}"
            story.append(Paragraph(opt_text, self.option_style))
        story.append(Spacer(1, 4 * mm))

        # 评分填卡区
        story.append(self._create_score_area(card.score_area))

        # 底部分割线
        story.append(Spacer(1, 3 * mm))
        story.append(self._create_divider())

    def _build_evidence_table(self, evidence_zone: dict) -> Table:
        """构建证据区表格

        Args:
            evidence_zone: 证据区数据

        Returns:
            reportlab Table
        """
        data = []

        # 病原菌
        if 'pathogen' in evidence_zone:
            data.append(['病原菌', evidence_zone['pathogen']])

        # 病区
        if 'ward' in evidence_zone:
            data.append(['病区', evidence_zone['ward']])

        # 时间范围
        if 'time_range' in evidence_zone:
            data.append(['时间范围', evidence_zone['time_range']])

        # 病例数
        if 'patient_count' in evidence_zone:
            data.append(['病例数', str(evidence_zone['patient_count'])])

        # 患者ID
        if 'patient_ids' in evidence_zone:
            patient_ids = ', '.join(evidence_zone['patient_ids']) if isinstance(evidence_zone['patient_ids'], list) else str(evidence_zone['patient_ids'])
            data.append(['涉及患者', patient_ids])

        # 风险等级
        if 'risk_level' in evidence_zone:
            risk = evidence_zone['risk_level']
            risk_color = {
                'low': '#38a169',
                'medium': '#d69e2e',
                'high': '#dd6b20',
                'critical': '#e53e3e',
            }.get(risk, '#718096')
            data.append(['风险等级', f'<font color="{risk_color}"><b>{risk.upper()}</b></font>'])

        if not data:
            return Table([['暂无证据数据']], colWidths=[150 * mm])

        table = Table(data, colWidths=[40 * mm, 110 * mm])

        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#4a5568')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#2d3748')),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3 * mm),
            ('TOPPADDING', (0, 0), (-1, -1), 3 * mm),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#f7fafc')]),
        ]))

        return table

    def _create_score_area(self, score_area: dict) -> Table:
        """创建评分区

        Args:
            score_area: 评分区数据

        Returns:
            reportlab Table
        """
        max_score = score_area.get('max_score', 10)
        criteria = score_area.get('evaluation_criteria', '根据选项正确性综合评分')

        data = [
            ['📊 评分区'],
            [f'总分: _____ / {max_score}'],
            [f'评价标准: {criteria}'],
            ['签名: _____________    日期: ____________'],
        ]

        table = Table(data, colWidths=[150 * mm])

        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (0, 0), 11),
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#2d3748')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2 * mm),
            ('TOPPADDING', (0, 0), (-1, -1), 2 * mm),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e0')),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#edf2f7')),
        ]))

        return table

    def _create_divider(self) -> Table:
        """创建分割线"""
        data = [['']]
        table = Table(data, colWidths=[170 * mm], rowHeights=[0.5 * mm])
        table.setStyle(TableStyle([
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        return table

    def _add_footer(self, story):
        """添加页脚"""
        story.append(Spacer(1, 5 * mm))
        footer_text = "感控桌面推演培训推理卡 | Infection Outbreak Card Generator | 请妥善保管"
        story.append(Paragraph(footer_text, self.footer_style))


def generate_cards_pdf(cards: List, output_path: str) -> bool:
    """生成推理卡 PDF 的便捷函数

    Args:
        cards: ReasoningCard 列表
        output_path: 输出路径

    Returns:
        是否成功
    """
    generator = PDFCardGenerator()
    return generator.generate_cards_pdf(cards, output_path)