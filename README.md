# Multi-goal GBWM for Youth: NL Autoformulation × DP Solver

This project transforms messy, unstructured natural language (NL) financial queries from young adults into structured JSON schemas using a small local LLM (**Autoformulation**). The schemas are then evaluated by a deterministic **Goal-Based Wealth Management (GBWM) Dynamic Programming (DP) solver** to calculate precise goal achievement rates. 

The core experiment compares the Solving Accuracy (SA) and Execution Rate (ER) of:
- **Path A**: Pure LLM direct estimation (Baseline)
- **Path B**: LLM Autoformulation + Deterministic DP Solver + Self-correction loop (Proposed)

> For full architectural details, methodology, and design rationale, please refer to the formal report **`report.pdf`** and the standalone interactive web report **`index.html`**.

---

## 📂 Project Structure

Following the recent clean-up, the root directory is kept minimal to highlight the core deliverables:

- **`index.html`**: A fully standalone, interactive web report containing the experiment methodology, dynamic charts, and final results. Double-click to open in any browser!
- **`report.pdf`**: The formal academic report (compiled from LaTeX).
- **`code/`**: The main Python source code (`core`, `solver`, `dataset`, `experiment`). All pipeline artifacts are written under **`code/data/`** (inputs, generated schemas, LLM outputs, and results).
- **`scripts/`**: Setup scripts and requirements (`requirements.txt`, `run_tests.sh`).
- **`tests/`**: Unit tests and `pytest.ini`.

---

## 🚀 Quick Start Guide

This guide explains how a newcomer can clone this repository, set up the environment, and run the entire experimental pipeline from scratch.

### 1. Installation

Clone the repository and set up your Python environment:

```bash
git clone <repository_url>
cd TermProject

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies from the scripts directory
pip install -r scripts/requirements.txt
```

### 2. Running Tests

Before running the pipeline, ensure the core DP solver and parsers are functioning correctly:

```bash
# Run tests using the moved pytest.ini configuration
PYTHONPATH=code pytest -c tests/pytest.ini tests/
# Or simply use the provided shell script:
bash scripts/run_tests.sh
```

### 3. The Experiment Pipeline

The pipeline is designed to be **incremental and resumable**. You can stop the process at any time, and restarting the command will resume exactly where it left off.

#### Step 3.1: Market Calibration (Optional)
Extract real-world $\mu$ and $\Sigma$ parameters. If skipped, the system uses default placeholders.
```bash
PYTHONPATH=code python3 -m core.calibrate
```

#### Step 3.2: Dataset Generation (Schema Sampling & DP Solving)
This step samples realistic financial profiles, computes the Ground Truth (E_ratio, P_ful