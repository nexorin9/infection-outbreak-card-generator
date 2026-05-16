# 示例数据使用指南

## 概述

本目录包含用于测试和演示的脱敏示例数据。示例数据均采用随机生成方式，不包含任何真实患者信息。

## 数据生成方式

### 使用 SampleDataGenerator

```python
from src.utils.sample_data_generator import SampleDataGenerator

# 初始化生成器（可选：设置随机种子以便复现）
gen = SampleDataGenerator(seed=42)

# 生成床位流转数据
beds = gen.generate_bed_flow_samples(n=50)

# 生成抗菌药物数据（可关联已生成的床位数据）
abx = gen.generate_antibiotic_samples(n=80, patients=beds)

# 生成微生物培养数据
cultures = gen.generate_microbial_samples(n=40, patients=beds, positive_rate=0.6)
```

## 生成聚集性数据（模拟暴发场景）

```python
from datetime import datetime, timedelta

# 生成特定病原菌在特定病区的聚集性数据
start_date = datetime.now() - timedelta(days=7)
end_date = datetime.now()

beds, abx, cultures = gen.generate_clustered_data(
    pathogen_code="ECOLI",   # 大肠埃希菌
    ward_code="ICU01",         # 重症医学科
    n_patients=5,             # 5例聚集
    date_range=(start_date, end_date)
)
```

## 示例数据格式

### 床位流转数据 (bed_flow)

| 字段 | 类型 | 说明 |
|------|------|------|
| patient_id | string | 患者ID |
| patient_name | string | 患者姓名（脱敏） |
| admission_date | datetime | 入院时间 |
| discharge_date | datetime | 出院时间（可为null） |
| bed_no | string | 床位号 |
| ward_code | string | 病区代码 |
| ward_name | string | 病区名称 |
| bed_status | string | 床位状态 |
| admission_type | string | 入院类型 |
| attending_doctor | string | 主诊医师 |

### 抗菌药物数据 (antibiotic_orders)

| 字段 | 类型 | 说明 |
|------|------|------|
| patient_id | string | 患者ID |
| patient_name | string | 患者姓名（脱敏） |
| order_id | string | 医嘱ID |
| drug_code | string | 药品编码 |
| drug_name | string | 药品名称 |
| dosage | float | 剂量 |
| dosage_unit | string | 剂量单位 |
| administration_route | string | 给药途径 |
| frequency | string | 用药频率 |
| start_time | datetime | 开始时间 |
| end_time | datetime | 结束时间 |
| prescriber | string | 开具医师 |

### 微生物培养数据 (microbial_cultures)

| 字段 | 类型 | 说明 |
|------|------|------|
| patient_id | string | 患者ID |
| patient_name | string | 患者姓名（脱敏） |
| culture_id | string | 培养单号 |
| specimen_type | string | 标本类型 |
| specimen_collection_time | datetime | 采集时间 |
| lab_receive_time | datetime | 接收时间 |
| report_time | datetime | 报告时间 |
| pathogen_code | string | 病原菌编码 |
| pathogen_name | string | 病原菌名称 |
| gram_stain | string | 革兰氏染色 |
| is_positive | boolean | 是否阳性 |
| antibiotic_sensitivity | list | 药敏结果 |

## 保存示例数据

```python
import json
from datetime import datetime

def save_records_to_json(records, output_path):
    """保存记录到 JSON 文件"""
    data = []
    for r in records:
        record_dict = {}
        for key, value in vars(r).items():
            if isinstance(value, datetime):
                record_dict[key] = value.isoformat()
            elif isinstance(value, list):
                record_dict[key] = [
                    v.isoformat() if isinstance(v, datetime) else v
                    for v in value
                ]
            else:
                record_dict[key] = value
        data.append(record_dict)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# 保存床位数据
save_records_to_json(beds, 'data/sample/bed_flow.json')

# 保存抗菌药物数据
save_records_to_json(abx, 'data/sample/abx_orders.json')

# 保存微生物数据
save_records_to_json(cultures, 'data/sample/cultures.json')
```

## 数据质量注意事项

1. **脱敏处理**：所有示例数据均为随机生成，不包含任何真实患者信息
2. **时间范围**：示例数据的时间范围为最近30天
3. **阳性率**：默认微生物培养阳性率为60%
4. **随机性**：使用相同的随机种子可复现相同的数据集