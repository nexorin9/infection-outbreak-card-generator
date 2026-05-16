"""可视化甘特图模块 - 基于 matplotlib 生成床位占用和病原菌时间线可视化"""
from typing import List, Dict, Any, Optional
import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from datetime import datetime, timedelta


class GanttChartGenerator:
    """甘特图生成器"""

    def __init__(self, figsize=(12, 8), style='default'):
        self.figsize = figsize
        self.style = style

    def plot_bed_gantt(
        self,
        simulation_result: Dict[str, Any],
        output_path: str,
        title: str = "床位占用甘特图"
    ) -> bool:
        """生成床位占用甘特图

        Args:
            simulation_result: SimPy仿真结果，包含 bed_events 或 similar
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            bool: 是否成功
        """
        try:
            fig, ax = plt.subplots(figsize=self.figsize)

            # 从仿真结果提取床位事件
            bed_events = simulation_result.get('bed_events', [])
            if not bed_events:
                # 模拟数据
                bed_events = self._generate_sample_bed_events()

            # 按床位分组
            bed_ids = sorted(set(e.get('bed_id', f'Bed-{i}') for e in bed_events))
            y_labels = {bed_id: i for i, bed_id in enumerate(bed_ids)}

            colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6', '#1abc9c']
            color_map = {bed_id: colors[i % len(colors)] for i, bed_id in enumerate(bed_ids)}

            for event in bed_events:
                bed_id = event.get('bed_id', 'Unknown')
                start_time = event.get('start_time', 0)
                end_time = event.get('end_time', start_time + 1)
                patient_id = event.get('patient_id', '')

                y_pos = y_labels.get(bed_id, 0)
                duration = end_time - start_time

                bar = ax.barh(
                    y_pos,
                    duration,
                    left=start_time,
                    height=0.6,
                    color=color_map.get(bed_id, '#3498db'),
                    edgecolor='white',
                    alpha=0.8
                )

                # 添加患者ID标注
                if duration > 2:
                    ax.text(
                        start_time + duration / 2,
                        y_pos,
                        f"P{patient_id}"[:6],
                        ha='center',
                        va='center',
                        fontsize=8,
                        color='white',
                        fontweight='bold'
                    )

            ax.set_yticks(list(y_labels.values()))
            ax.set_yticklabels(list(y_labels.keys()))
            ax.set_xlabel('时间 (小时)')
            ax.set_ylabel('床位')
            ax.set_title(title)

            # 添加图例
            legend_patches = [mpatches.Patch(color=color_map[bed], label=bed)
                            for bed in list(y_labels.keys())[:5]]
            ax.legend(handles=legend_patches, loc='upper right', fontsize=8)

            ax.grid(axis='x', alpha=0.3)
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()

            return True

        except Exception as e:
            print(f"生成床位甘特图失败: {e}")
            return False

    def plot_pathogen_timeline(
        self,
        culture_records: List[Dict[str, Any]],
        output_path: str,
        title: str = "病原菌阳性时间线"
    ) -> bool:
        """生成病原菌阳性时间线图

        Args:
            culture_records: 微生物培养记录列表
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            bool: 是否成功
        """
        try:
            fig, ax = plt.subplots(figsize=self.figsize)

            if not culture_records:
                culture_records = self._generate_sample_culture_records()

            # 按病原菌分组
            pathogens = sorted(set(r.get('pathogen', 'Unknown') for r in culture_records))
            y_labels = {pathogen: i for i, pathogen in enumerate(pathogens)}

            # 病原菌颜色映射
            colors = {
                'MRSA': '#e74c3c',
                '金黄色葡萄球菌': '#e74c3c',
                '铜绿假单胞菌': '#3498db',
                '鲍曼不动杆菌': '#9b59b6',
                '肺炎克雷伯菌': '#2ecc71',
                '大肠埃希菌': '#f39c12',
            }
            default_color = '#95a5a6'

            for record in culture_records:
                pathogen = record.get('pathogen', 'Unknown')
                patient_id = record.get('patient_id', '')
                culture_date = record.get('culture_date', datetime.now())

                # 处理日期格式
                if isinstance(culture_date, str):
                    try:
                        culture_date = datetime.strptime(culture_date, "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        try:
                            culture_date = datetime.strptime(culture_date, "%Y-%m-%d")
                        except ValueError:
                            culture_date = datetime.now()

                y_pos = y_labels.get(pathogen, 0)
                color = colors.get(pathogen, default_color)

                ax.scatter(
                    culture_date,
                    y_pos,
                    s=100,
                    c=color,
                    alpha=0.7,
                    edgecolors='white',
                    linewidth=1.5,
                    zorder=3
                )

                # 添加患者ID标注
                ax.annotate(
                    f"P{patient_id}"[:6],
                    (culture_date, y_pos),
                    xytext=(5, 5),
                    textcoords='offset points',
                    fontsize=7,
                    alpha=0.8
                )

            ax.set_yticks(list(y_labels.values()))
            ax.set_yticklabels(list(y_labels.keys()))
            ax.set_xlabel('日期')
            ax.set_ylabel('病原菌')
            ax.set_title(title)

            # 添加网格
            ax.grid(alpha=0.3, linestyle='--')
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()

            return True

        except Exception as e:
            print(f"生成病原菌时间线失败: {e}")
            return False

    def plot_outbreak_timeline(
        self,
        outbreak_chain: Dict[str, Any],
        output_path: str,
        title: str = "暴发链时间线"
    ) -> bool:
        """生成暴发链时间线图

        Args:
            outbreak_chain: 暴发链数据
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            bool: 是否成功
        """
        try:
            fig, ax = plt.subplots(figsize=self.figsize)

            events = outbreak_chain.get('events', [])
            if not events:
                events = []

            # 按时间排序
            events.sort(key=lambda x: x.get('time', 0))

            y_pos = 0
            for i, event in enumerate(events):
                time = event.get('time', i)
                event_type = event.get('type', 'unknown')
                description = event.get('description', '')

                # 绘制事件节点
                color = '#3498db' if event_type == 'bed' else '#2ecc71' if event_type == 'abx' else '#e74c3c'
                ax.scatter(time, y_pos, s=150, c=color, alpha=0.8, edgecolors='black', linewidth=1)

                # 添加描述
                ax.annotate(
                    description[:20],
                    (time, y_pos),
                    xytext=(10, 10),
                    textcoords='offset points',
                    fontsize=8,
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7)
                )

                # 连接线
                if i > 0:
                    ax.plot([events[i-1].get('time', i-1), time], [y_pos, y_pos], 'k--', alpha=0.3)

            ax.set_xlabel('时间 (小时)')
            ax.set_title(title)
            ax.grid(alpha=0.3, linestyle='--')

            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close()

            return True

        except Exception as e:
            print(f"生成暴发链时间线失败: {e}")
            return False

    def _generate_sample_bed_events(self) -> List[Dict[str, Any]]:
        """生成示例床位事件数据"""
        return [
            {'bed_id': 'ICU-1', 'patient_id': 'P001', 'start_time': 0, 'end_time': 12},
            {'bed_id': 'ICU-1', 'patient_id': 'P002', 'start_time': 14, 'end_time': 26},
            {'bed_id': 'ICU-2', 'patient_id': 'P003', 'start_time': 2, 'end_time': 18},
            {'bed_id': 'ICU-3', 'patient_id': 'P004', 'start_time': 0, 'end_time': 8},
            {'bed_id': 'ICU-3', 'patient_id': 'P005', 'start_time': 10, 'end_time': 24},
        ]

    def _generate_sample_culture_records(self) -> List[Dict[str, Any]]:
        """生成示例微生物培养记录"""
        base_date = datetime.now() - timedelta(days=7)
        return [
            {'pathogen': 'MRSA', 'patient_id': 'P001', 'culture_date': base_date},
            {'pathogen': 'MRSA', 'patient_id': 'P002', 'culture_date': base_date + timedelta(hours=36)},
            {'pathogen': '铜绿假单胞菌', 'patient_id': 'P003', 'culture_date': base_date + timedelta(hours=12)},
            {'pathogen': '鲍曼不动杆菌', 'patient_id': 'P004', 'culture_date': base_date + timedelta(hours=48)},
            {'pathogen': '肺炎克雷伯菌', 'patient_id': 'P005', 'culture_date': base_date + timedelta(hours=60)},
        ]


def plot_bed_gantt(simulation_result: Dict[str, Any], output_path: str) -> bool:
    """便捷甘特图生成函数"""
    generator = GanttChartGenerator()
    return generator.plot_bed_gantt(simulation_result, output_path)


def plot_pathogen_timeline(culture_records: List[Dict[str, Any]], output_path: str) -> bool:
    """便捷病原菌时间线生成函数"""
    generator = GanttChartGenerator()
    return generator.plot_pathogen_timeline(culture_records, output_path)