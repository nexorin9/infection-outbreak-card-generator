"""
CLI命令模块
基于 click 实现 CLI 入口，支持 load-data、generate-cards、run-drill 命令
"""
import click
import json
import os
import yaml
from datetime import datetime
from pathlib import Path

from ..data_loaders import BedFlowLoader, AntibioticLoader, MicrobialLoader
from ..field_mapper import FieldMapper
from ..state_machine import WardStateMachine
from ..rules import TimeWindowEngine
from ..cards import ReasoningCard
from ..cards.pdf_generator import generate_cards_pdf
from ..scoring.engine import ScoringEngine
from ..models import OutbreakChain


def load_config():
    """加载规则配置"""
    config_path = Path(__file__).parent.parent.parent / "config" / "rules_config.yaml"
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return {
        "time_window_hours": 48,
        "min_cluster_cases": 2,
        "pathogen_whitelist": [],
    }


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """院感暴发时间线推理卡生成器 CLI

    用于感控专员的桌面推演培训工具，支持数据加载、推理卡生成和仿真预演
    """
    pass


@cli.command("load-data")
@click.option('--bed-flow', required=True, type=click.Path(exists=True), help='床位流转数据文件路径')
@click.option('--antibiotic', required=True, type=click.Path(exists=True), help='抗菌药物医嘱数据文件路径')
@click.option('--microbial', required=True, type=click.Path(exists=True), help='微生物培养数据文件路径')
@click.option('--output', default='data/intermediate.json', help='中间数据输出路径')
@click.option('--vendor', type=click.Choice(['ruimei', 'ruihe', 'dongsoft', 'auto']), default='auto', help='LIS厂商')
def load_data(bed_flow, antibiotic, microbial, output, vendor):
    """加载数据并保存为中间 JSON

    从 CSV/Excel 文件加载床位流转、抗菌药物、微生物培养数据，
    并保存为中间格式供后续 generate-cards 命令使用。
    """
    click.echo("开始加载数据...")

    # 加载字段映射配置
    field_mapper = FieldMapper()

    # 加载数据
    bed_loader = BedFlowLoader(field_mapper)
    abx_loader = AntibioticLoader(field_mapper)
    microbial_loader = MicrobialLoader(field_mapper)

    try:
        bed_records = bed_loader.load(bed_flow)
        click.echo(f"✓ 床位流转数据加载完成: {len(bed_records)} 条记录")

        abx_records = abx_loader.load(antibiotic)
        click.echo(f"✓ 抗菌药物数据加载完成: {len(abx_records)} 条记录")

        culture_records = microbial_loader.load(microbial)
        click.echo(f"✓ 微生物培养数据加载完成: {len(culture_records)} 条记录")

        # 构建数据结构
        data = {
            "loaded_at": datetime.now().isoformat(),
            "vendor": vendor,
            "bed_flow_count": len(bed_records),
            "antibiotic_count": len(abx_records),
            "microbial_count": len(culture_records),
            "bed_flow": [r.__dict__ for r in bed_records],
            "antibiotic": [r.__dict__ for r in abx_records],
            "microbial": [r.__dict__ for r in culture_records],
        }

        # 确保输出目录存在
        os.makedirs(os.path.dirname(output) or '.', exist_ok=True)

        # 保存中间数据
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)

        click.echo(f"✓ 中间数据已保存到: {output}")
        click.echo("数据加载完成！可以使用 generate-cards 命令生成推理卡。")

    except Exception as e:
        click.echo(f"✗ 数据加载失败: {str(e)}", err=True)
        raise click.Abort()


@cli.command("generate-cards")
@click.option('--input', default='data/intermediate.json', help='中间数据输入路径')
@click.option('--config', default='config/rules_config.yaml', help='规则配置文件路径')
@click.option('--output', default='output/reasoning_cards.pdf', help='推理卡 PDF 输出路径')
@click.option('--time-window', type=int, default=None, help='时间窗口（小时），覆盖配置文件')
@click.option('--min-cases', type=int, default=None, help='最小聚集病例数，覆盖配置文件')
def generate_cards(input, config, output, time_window, min_cases):
    """生成推理卡 PDF

    读取中间数据+规则配置，生成暴发判断推理卡 PDF。
    """
    click.echo("开始生成推理卡...")

    try:
        # 加载中间数据
        if not os.path.exists(input):
            click.echo(f"✗ 中间数据文件不存在: {input}", err=True)
            click.echo("请先运行 load-data 命令加载数据。")
            raise click.Abort()

        with open(input, 'r', encoding='utf-8') as f:
            data = json.load(f)

        click.echo(f"✓ 已加载中间数据")

        # 加载规则配置
        if os.path.exists(config):
            with open(config, 'r', encoding='utf-8') as f:
                rules_config = yaml.safe_load(f)
        else:
            rules_config = load_config()

        time_window_hours = time_window or rules_config.get('time_window_hours', 48)
        min_cluster_cases = min_cases or rules_config.get('min_cluster_cases', 2)

        click.echo(f"✓ 规则配置: 时间窗口={time_window_hours}h, 最小聚集={min_cluster_cases}例")

        # 重建数据对象（简化处理，直接使用字典）
        from ..models import BedFlowRecord, AntibioticOrderRecord, MicrobialCultureRecord

        bed_records = [BedFlowRecord(**r) for r in data['bed_flow']]
        abx_records = [AntibioticOrderRecord(**r) for r in data['antibiotic']]
        culture_records = [MicrobialCultureRecord(**r) for r in data['microbial']]

        click.echo(f"✓ 重建数据对象: {len(bed_records)} 床位, {len(abx_records)} 抗菌, {len(culture_records)} 培养")

        # 执行状态机串联
        state_machine = WardStateMachine()
        linked_records = state_machine.link_patient_records(
            bed_records, abx_records, culture_records
        )
        click.echo(f"✓ 状态机串联完成: {len(linked_records)} 条关联记录")

        # 检测暴发链 - 为每个病原菌+病区组合查找
        outbreak_chains = []
        # 获取唯一的病原菌和病区组合
        pathogen_wards = set()
        for culture in culture_records:
            if culture.pathogen_name and culture.pathogen_name != 'unknown':
                pathogen_wards.add((culture.pathogen_name, culture.lab_name or culture.lab_code or 'UNKNOWN'))

        click.echo(f"✓ 检测到 {len(pathogen_wards)} 个病原菌/病区组合")

        for pathogen, ward_code in pathogen_wards:
            chains = state_machine.find_potential_outbreak_chain(
                linked_records,
                pathogen=pathogen,
                ward_code=ward_code,
                time_window_hours=time_window_hours,
                min_cases=min_cluster_cases
            )
            outbreak_chains.extend(chains)

        click.echo(f"✓ 暴发链检测完成: {len(outbreak_chains)} 条链")

        if not outbreak_chains:
            click.echo("未检测到暴发链，生成空卡片或退出")
            # 生成一个空白卡片
            empty_card = ReasoningCard(
                card_id="RC-EMPTY-001",
                title="【无聚集病例】",
                description="在指定时间窗口内未检测到聚集病例，请确认数据时间范围。",
                evidence_zone={},
                check_options=[],
                score_area={"total_score": 0, "max_score": 10, "evaluation_criteria": "N/A"},
            )
            outbreak_chains = [empty_card]
        else:
            # 生成推理卡
            reasoning_cards = []
            for chain in outbreak_chains:
                if isinstance(chain, ReasoningCard):
                    reasoning_cards.append(chain)
                else:
                    card = ReasoningCard.from_outbreak_chain(chain, 1)
                    reasoning_cards.append(card)

            outbreak_chains = reasoning_cards

        # 生成 PDF
        os.makedirs(os.path.dirname(output) or '.', exist_ok=True)
        success = generate_cards_pdf(outbreak_chains, output)

        if success:
            click.echo(f"✓ 推理卡 PDF 已生成: {output}")
            click.echo("推理卡生成完成！")
        else:
            click.echo("✗ PDF 生成失败", err=True)
            raise click.Abort()

    except Exception as e:
        click.echo(f"✗ 生成推理卡失败: {str(e)}", err=True)
        import traceback
        traceback.print_exc()
        raise click.Abort()


@cli.command("run-drill")
@click.option('--sim-hours', type=int, default=72, help='仿真时长（小时）')
@click.option('--bed-count', type=int, default=20, help='ICU 床位数')
@click.option('--arrival-rate', type=float, default=2.5, help='患者到达率（人/天）')
@click.option('--transfer-rate', type=float, default=0.3, help='转出率（每天）')
@click.option('--output', default='output/simulation.png', help='甘特图输出路径')
def run_drill(sim_hours, bed_count, arrival_rate, transfer_rate, output):
    """运行仿真预演模式（基于 SimPy）

    输入当前床位状态和手术排程，预演未来指定小时数的床位占用情况。
    """
    click.echo(f"开始仿真预演: {sim_hours}小时, {bed_count}床, 到达率{arrival_rate}人/天...")

    try:
        from ..simulation.bed_simulator import run_simulation

        result = run_simulation(
            current_beds=bed_count,
            surgery_schedule={},
            hours=sim_hours,
            arrival_rate=arrival_rate,
            transfer_rate=transfer_rate,
        )

        click.echo(f"✓ 仿真完成")
        click.echo(f"  峰值床位占用: {result.get('peak_beds', 'N/A')}")
        click.echo(f"  平均占用率: {result.get('avg_occupancy', 'N/A')}")
        click.echo(f"  预警次数: {result.get('alert_count', 'N/A')}")

        if output and result.get('gantt_path'):
            click.echo(f"✓ 甘特图已保存: {result.get('gantt_path')}")

    except ImportError as e:
        click.echo(f"✗ SimPy 模块未安装: {str(e)}", err=True)
        click.echo("请运行: pip install simpy")
        raise click.Abort()
    except Exception as e:
        click.echo(f"✗ 仿真失败: {str(e)}", err=True)
        import traceback
        traceback.print_exc()
        raise click.Abort()


@cli.command("score")
@click.option('--input', required=True, type=click.Path(exists=True), help='评分数据文件路径（JSON）')
@click.option('--output', default='output/score_report.txt', help='评分报告输出路径')
def score(input, output):
    """计算培训评分并输出报告

    基于推理卡答案键计算培训评分并输出报告。
    """
    click.echo("开始评分...")

    try:
        with open(input, 'r', encoding='utf-8') as f:
            answers = json.load(f)

        engine = ScoringEngine()
        report = engine.generate_score_report(answers)

        os.makedirs(os.path.dirname(output) or '.', exist_ok=True)
        with open(output, 'w', encoding='utf-8') as f:
            f.write(report)

        click.echo(f"✓ 评分报告已生成: {output}")
        click.echo("\n" + report)

    except Exception as e:
        click.echo(f"✗ 评分失败: {str(e)}", err=True)
        raise click.Abort()


def main():
    """CLI入口"""
    cli()


if __name__ == '__main__':
    main()