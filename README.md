# Soil-Moisture Scientific Python Workflow

A compact and reproducible Python project for cleaning, calibrating,
quality-checking, aggregating, and visualizing soil-moisture sensor data.

The workflow demonstrates scientific programming skills developed through
environmental and soil-hydraulic data work. To protect research confidentiality,
the repository contains a **synthetic demonstration dataset** rather than
institutional or proprietary measurements.

## What the workflow does

- parses and validates time-series sensor data;
- detects missing values and removes the `4094` sensor sentinel;
- applies sensor-specific calibration equations;
- removes physically implausible volumetric water-content values;
- calculates shallow, deep, and all-depth soil-moisture summaries;
- produces daily and monthly statistics;
- calculates selected Pearson correlations;
- exports quality-assurance tables and publication-ready figures.

## Repository structure

```text
soil-moisture-scientific-python/
├── data/
│   └── sample_soil_moisture.csv
├── figures/
│   ├── daily_moisture_rainfall.png
│   ├── monthly_soil_moisture_summary.png
│   └── soil_moisture_timeseries.png
├── notebooks/
│   └── soil_moisture_analysis.ipynb
├── outputs/
│   ├── cleaned_soil_moisture.csv
│   ├── correlation_summary.csv
│   ├── daily_summary.csv
│   ├── monthly_summary.csv
│   └── quality_report.csv
├── src/
│   └── soil_moisture_workflow.py
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Quick start

```bash
git clone https://github.com/YOUR-USERNAME/soil-moisture-scientific-python.git
cd soil-moisture-scientific-python
python -m venv .venv
```

Activate the environment:

```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

Install packages and open the notebook:

```bash
pip install -r requirements.txt
jupyter notebook notebooks/soil_moisture_analysis.ipynb
```

## Main technologies

- Python
- pandas
- NumPy
- Matplotlib
- Jupyter Notebook

## Data and confidentiality

The sample dataset in this public repository is synthetic. It reproduces typical
soil-moisture, rainfall, temperature, missing-value, and calibration behaviour
without exposing confidential research data or company information.

## Author

**Kiana Abbasian Esferjani**  
M.Sc. Candidate in Water Resources Engineering and Management  
University of Stuttgart

## Suggested citation

Abbasian Esferjani, K. (2026). *Soil-Moisture Scientific Python Workflow*
[Computer software].
