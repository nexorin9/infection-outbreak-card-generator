# Infection-Outbreak-Card-Generator

院感暴发时间线推理卡生成器

## 项目简介

读取床位流转、抗菌药物医嘱、微生物培养阳性数据，构建暴发判断时间窗规则库，生成可打印的时间线推理卡，每卡对应一个数据检查点，用于感控专员桌面推演培训。

## 核心功能

- **数据加载**：支持床位流转、抗菌药物医嘱、微生物培养阳性数据加载
- **字段映射**：支持多厂商 LIS 字段映射（瑞美/杏和/东软）
- **时间窗规则引擎**：基于自定义时间窗口（如48小时）和病例数阈值（如≥2例同病原菌）的暴发判断
- **状态机串联**：将三源数据按患者ID+时间窗口串联，构建状态机
- **推理卡生成**：生成可打印的推理卡 PDF，支持多卡分页、证据区高亮
- **评分引擎**：计算培训评分并输出报告

## 技术栈

- Python（规则引擎 + SimPy）
- CLI（click）
- reportlab（PDF 生成）
- pandas（数据处理）

## 目录结构

```
infection-outbreak-card-generator/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── models.py
│   ├── field_mappings.yaml
│   ├── field_mapper.py
│   ├── data_loaders/
│   ├── rules/
│   ├── state_machine/
│   ├── cards/
│   ├── cli/
│   ├── scoring/
│   ├── simulation/
│   ├── adapters/
│   ├── validators/
│   ├── visualization/
│   ├── exporters/
│   └── utils/
├── config/
│   └── rules_config.yaml
├── tests/
├── data/
│   └── sample/
└── docs/
```

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 1. 加载数据

```bash
python main.py load-data \
  --bed-flow data/sample/icu_bed_flow.csv \
  --antibiotic data/sample/icu_antibiotic.csv \
  --microbial data/sample/icu_microbial.csv \
  --output data/intermediate.json
```

### 2. 生成推理卡 PDF

```bash
python main.py generate-cards \
  --input data/intermediate.json \
  --output output/reasoning_cards.pdf
```

### 3. 运行仿真预演（可选）

```bash
python main.py run-drill --sim-hours 72
```

### 完整工作流示例

```bash
# 加载数据
python main.py load-data \
  --bed-flow data/sample/icu_bed_flow.csv \
  --antibiotic data/sample/icu_antibiotic.csv \
  --microbial data/sample/icu_microbial.csv \
  --output data/intermediate.json

# 生成推理卡
python main.py generate-cards \
  --input data/intermediate.json \
  --output output/reasoning_cards.pdf

# 评分（如有）
python main.py score --input data/score_answers.json --output output/score_report.txt
```

## 模块说明

### 数据模型 (`src/models.py`)

定义了三类核心数据模型：
- `BedFlowRecord`：床位流转记录
- `AntibioticOrderRecord`：抗菌药物医嘱记录
- `MicrobialCultureRecord`：微生物培养阳性记录

### 字段映射 (`src/field_mappings.yaml`)

配置了瑞美、杏和、东软三家 LIS 厂商的字段映射。

### 时间窗规则引擎 (`src/rules/time_window_engine.py`)

实现了基于时间窗口的暴发判断逻辑。

### 状态机 (`src/state_machine/ward_state_machine.py`)

将床位流转、抗菌药物、微生物培养三源数据串联，构建患者状态机。

### 推理卡 (`src/cards/reasoning_card.py`)

定义了推理卡的数据结构，包含检查点描述、证据区、判断选项、评分填卡区。

### PDF 生成器 (`src/cards/pdf_generator.py`)

基于 reportlab 生成可打印的推理卡 PDF。

## 技术架构

```mermaid
graph TD
    A[数据加载] --> B[字段映射]
    B --> C[状态机串联]
    C --> D[暴发链检测]
    D --> E[推理卡生成]
    E --> F[PDF输出]

    A1[床位流转 CSV] --> A
    A2[抗菌药物 CSV] --> A
    A3[微生物培养 CSV] --> A

    G[评分引擎] --> H[报告输出]
    E --> G

    subgraph 数据层
    A1
    A2
    A3
    end

    subgraph 处理层
    B
    C
    D
    end

    subgraph 输出层
    E
    F
    G
    H
    end
```

## 数据格式

详见 `data/sample/README.md`

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |