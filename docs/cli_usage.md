# CLI 使用指南

## 概述

感染暴发时间线推理卡生成器（Infection-Outbreak-Card-Generator）提供命令行界面，用于生成和管理院感暴发时间线推理卡。

## 命令结构

```bash
python main.py <command> [options]
```

## 可用命令

### 1. load-data

加载床位流转、抗菌药物、微生物培养数据并保存为中间 JSON 格式。

```bash
python main.py load-data --bed <bed_csv> --abx <abx_csv> --culture <culture_csv> --output <output_dir>
```

**参数：**
- `--bed`, `-b`: 床位流转数据文件路径（CSV/Excel）
- `--abx`, `-a`: 抗菌药物医嘱数据文件路径（CSV/Excel）
- `--culture`, `-c`: 微生物培养数据文件路径（CSV/Excel）
- `--output`, `-o`: 输出目录（默认：data/output）

**示例：**
```bash
python main.py load-data -b data/sample/bed_flow.csv -a data/sample/abx_orders.csv -c data/sample/cultures.csv -o data/output
```

### 2. generate-cards

从中间数据生成推理卡 PDF 文件。

```bash
python main.py generate-cards --input <input_dir> --rules <rules_config> --output <output_pdf>
```

**参数：**
- `--input`, `-i`: 中间数据目录（由 load-data 生成）
- `--rules`, `-r`: 规则配置文件路径（YAML）
- `--output`, `-o`: 输出 PDF 文件路径
- `--vendor`, `-v`: LIS 厂商类型（ruimei/ruihe/dongsoft），自动检测若未指定

**示例：**
```bash
python main.py generate-cards -i data/output -r config/rules_config.yaml -o output/reasoning_cards.pdf
```

### 3. run-drill

运行 SimPy 仿真预演模式，预演未来床位占用情况。

```bash
python main.py run-drill --beds <bed_count> --arrival <arrival_rate> --discharge <discharge_rate> --hours <simulation_hours>
```

**参数：**
- `--beds`: 初始床位数（默认：20）
- `--arrival`: 患者到达率（人/小时，默认：1.5）
- `--discharge`: 患者转出率（人/小时，默认：0.8）
- `--hours`: 模拟时长（小时，默认：72）
- `--output`, `-o`: 输出目录（默认：data/output）

**示例：**
```bash
python main.py run-drill --beds 20 --arrival 1.5 --discharge 0.8 --hours 72 -o data/output
```

### 4. score

计算培训评分并输出报告。

```bash
python main.py score --answers <answers_json> --cards <cards_dir> --output <output_report>
```

**参数：**
- `--answers`, `-a`: 答案文件路径（JSON）
- `--cards`, `-c`: 推理卡目录
- `--output`, `-o`: 输出报告文件路径

**示例：**
```bash
python main.py score -a data/answers.json -c data/cards -o data/score_report.xlsx
```

## 完整工作流程

### 方式一：使用示例数据

```bash
# 1. 加载示例数据
python main.py load-data -b data/sample/bed_flow.csv -a data/sample/abx_orders.csv -c data/sample/cultures.csv

# 2. 生成推理卡
python main.py generate-cards -i data/output -r config/rules_config.yaml -o output/reasoning_cards.pdf

# 3. 运行仿真预演（可选）
python main.py run-drill --beds 20 --arrival 1.5 --discharge 0.8 --hours 72
```

### 方式二：使用内置示例生成

```bash
# 生成示例数据
python -c "
from src.utils.sample_data_generator import SampleDataGenerator
gen = SampleDataGenerator(seed=42)
print('生成床位数据...')
beds = gen.generate_bed_flow_samples(50)
print('生成抗菌药物数据...')
abx = gen.generate_antibiotic_samples(80, beds)
print('生成微生物数据...')
cultures = gen.generate_microbial_samples(40, beds, positive_rate=0.6)
print('完成！')
"
```

## 配置文件格式

### rules_config.yaml 示例

```yaml
time_window_hours: 48      # 时间窗口（小时）
min_cluster_cases: 2       # 最小聚集病例数
pathogen_whitelist:        # 病原菌白名单
  - 大肠埃希菌
  - 金黄色葡萄球菌
  - 肺炎克雷伯菌
  - 铜绿假单胞菌

risk_thresholds:
  low: 2
  medium: 4
  high: 6
  critical: 10
```

## 故障排除

### 数据加载失败

- 检查文件格式是否支持（CSV/Excel）
- 检查文件编码（推荐 UTF-8）
- 检查列名是否与字段映射配置匹配

### PDF 生成失败

- 检查 reportlab 库是否正确安装
- 检查输出目录是否存在
- 检查磁盘空间是否充足

### 仿真运行异常

- 检查 SimPy 库是否正确安装
- 确认床位数 > 0
- 确认到达率/转出率 > 0