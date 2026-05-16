"""
床位仿真模块
基于 SimPy 实现可选的仿真预演模式，输入当前床位状态和手术排程，预演未来72小时床位占用
"""
import simpy
import random
from typing import Dict, Any, Optional
import os


def run_simulation(
    current_beds: int = 20,
    surgery_schedule: Optional[Dict] = None,
    hours: int = 72,
    arrival_rate: float = 2.5,
    transfer_rate: float = 0.3,
) -> Dict[str, Any]:
    """运行床位占用仿真

    Args:
        current_beds: ICU 床位数
        surgery_schedule: 手术排程（预留，当前版本暂未使用）
        hours: 仿真时长（小时）
        arrival_rate: 患者到达率（人/天）
        transfer_rate: 转出率（每天）

    Returns:
        仿真结果字典
    """
    env = simpy.Environment()
    bed_resource = simpy.Resource(env, capacity=current_beds)
    peak_beds = 0
    total_occupancy = 0
    alert_count = 0
    events_log = []

    def patient_process(env, bed_resource, patient_id, stay_hours):
        """患者住院流程"""
        nonlocal peak_beds, total_occupancy, alert_count

        with bed_resource.request() as request:
            arrival_time = env.now
            yield request

            current_occupancy = bed_resource.count
            if current_occupancy > peak_beds:
                peak_beds = current_occupancy

            occupancy_ratio = current_occupancy / current_beds
            total_occupancy += occupancy_ratio

            # 预警逻辑：占用率超过 80%
            if occupancy_ratio > 0.8:
                alert_count += 1
                events_log.append({
                    'time': env.now,
                    'event': 'ALERT',
                    'message': f'床位占用率超过80%: {occupancy_ratio:.1%}',
                    'patient_id': patient_id,
                })

            events_log.append({
                'time': env.now,
                'event': 'ADMIT',
                'message': f'患者 {patient_id} 入科，当前占用: {current_occupancy}/{current_beds}',
                'patient_id': patient_id,
            })

            # 住院时长（指数分布）
            yield env.timeout(stay_hours)

            events_log.append({
                'time': env.now,
                'event': 'DISCHARGE',
                'message': f'患者 {patient_id} 转出，住院时长: {stay_hours:.1f}h',
                'patient_id': patient_id,
            })

    def generate_arrivals(env, bed_resource, arrival_rate):
        """生成患者到达"""
        patient_id = 0
        while True:
            # 到达间隔（指数分布）
            inter_arrival = random.expovariate(arrival_rate / 24)  # 转换为每小时到达率
            yield env.timeout(inter_arrival)

            # 住院时长（log-normal 分布，模拟实际住院时长）
            stay_hours = max(4, random.lognormvariate(2.5, 1.0))

            patient_id += 1
            env.process(patient_process(env, bed_resource, f'P{patient_id:04d}', stay_hours))

    # 启动到达生成过程
    env.process(generate_arrivals(env, bed_resource, arrival_rate))

    # 运行仿真
    env.run(until=hours)

    avg_occupancy = total_occupancy / hours if hours > 0 else 0
    occupancy_rate = avg_occupancy * 100

    # 生成甘特图（如果 matplotlib 可用）
    gantt_path = None
    try:
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches

        fig, ax = plt.subplots(figsize=(12, 6))

        # 绘制甘特图
        for event in events_log:
            if event['event'] == 'ADMIT':
                ax.barh(event['patient_id'], event['time'], height=0.8,
                       left=event['time'], color='#48bb78', alpha=0.7)

        ax.set_xlabel('时间 (小时)')
        ax.set_ylabel('患者')
        ax.set_title(f'ICU 床位占用仿真 ({hours}小时)')
        ax.set_xlim(0, hours)

        plt.tight_layout()
        os.makedirs('output', exist_ok=True)
        gantt_path = 'output/simulation.png'
        plt.savefig(gantt_path, dpi=150)
        plt.close()

    except ImportError:
        pass

    return {
        'peak_beds': peak_beds,
        'avg_occupancy': f'{occupancy_rate:.1f}%',
        'alert_count': alert_count,
        'gantt_path': gantt_path,
        'events': events_log,
    }


if __name__ == '__main__':
    result = run_simulation(current_beds=20, hours=72)
    print(f"峰值床位: {result['peak_beds']}")
    print(f"平均占用率: {result['avg_occupancy']}")
    print(f"预警次数: {result['alert_count']}")