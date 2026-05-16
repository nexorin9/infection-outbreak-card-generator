# Infection-Outbreak-Card-Generator

Infection Outbreak Timeline Reasoning Card Generator

## Project Overview

Reads bed flow, antibiotic orders, and microbial culture positive data to construct an outbreak determination time-window rule base, generating printable timeline reasoning cards. Each card corresponds to a data checkpoint for use in infection control specialist tabletop drill training.

## Core Features

- **Data Loading**: Supports loading bed flow, antibiotic orders, and microbial culture positive data
- **Field Mapping**: Supports multi-vendor LIS field mapping (Ruimei / Xinghe / Neusoft)
- **Time Window Rule Engine**: Outbreak determination based on custom time windows (e.g., 48 hours) and case count thresholds (e.g., ≥2 cases with same pathogen)
- **State Machine Chaining**: Chains three-source data by patient ID + time window to construct a state machine
- **Reasoning Card Generation**: Generates printable reasoning card PDFs with multi-page support and evidence area highlighting
- **Scoring Engine**: Calculates training scores and outputs reports

## Tech Stack

- Python (rule engine + SimPy)
- CLI (click)
- reportlab (PDF generation)
- pandas (data processing)

## Directory Structure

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

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### 1. Load Data

```bash
python main.py load-data \
  --bed-flow data/sample/icu_bed_flow.csv \
  --antibiotic data/sample/icu_antibiotic.csv \
  --microbial data/sample/icu_microbial.csv \
  --output data/intermediate.json
```

### 2. Generate Reasoning Cards PDF

```bash
python main.py generate-cards \
  --input data/intermediate.json \
  --output output/reasoning_cards.pdf
```

### 3. Run Simulation Drill (Optional)

```bash
python main.py run-drill --sim-hours 72
```

### Complete Workflow Example

```bash
# Load data
python main.py load-data \
  --bed-flow data/sample/icu_bed_flow.csv \
  --antibiotic data/sample/icu_antibiotic.csv \
  --microbial data/sample/icu_microbial.csv \
  --output data/intermediate.json

# Generate reasoning cards
python main.py generate-cards \
  --input data/intermediate.json \
  --output output/reasoning_cards.pdf

# Scoring (if applicable)
python main.py score --input data/score_answers.json --output output/score_report.txt
```

## Module Description

### Data Models (`src/models.py`)

Defines three core data models:
- `BedFlowRecord`: Bed flow record
- `AntibioticOrderRecord`: Antibiotic order record
- `MicrobialCultureRecord`: Microbial culture positive record

### Field Mapping (`src/field_mappings.yaml`)

Configures field mappings for three LIS vendors: Ruimei, Xinghe, and Neusoft.

### Time Window Rule Engine (`src/rules/time_window_engine.py`)

Implements outbreak determination logic based on time windows.

### State Machine (`src/state_machine/ward_state_machine.py`)

Chains bed flow, antibiotic, and microbial culture three-source data by patient ID + time window to construct patient state machine.

### Reasoning Card (`src/cards/reasoning_card.py`)

Defines the data structure for reasoning cards, including checkpoint description, evidence area, judgment options, and scoring fill-in area.

### PDF Generator (`src/cards/pdf_generator.py`)

Generates printable reasoning card PDFs based on reportlab.

## Technical Architecture

```mermaid
graph TD
    A[Data Loading] --> B[Field Mapping]
    B --> C[State Machine Chaining]
    C --> D[Outbreak Chain Detection]
    D --> E[Reasoning Card Generation]
    E --> F[PDF Output]

    A1[Bed Flow CSV] --> A
    A2[Antibiotic CSV] --> A
    A3[Microbial Culture CSV] --> A

    G[Scoring Engine] --> H[Report Output]
    E --> G

    subgraph Data Layer
    A1
    A2
    A3
    end

    subgraph Processing Layer
    B
    C
    D
    end

    subgraph Output Layer
    E
    F
    G
    H
    end
```

## Data Format

See `data/sample/README.md`

## License

MIT License