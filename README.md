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
This step samples realistic financial profiles, computes the Ground Truth (E_ratio, P_full) via the DP solver, and balances the feasibility buckets.
```bash
PYTHONPATH=code python3 -m dataset.make --per-bucket 3
```

#### Step 3.3: Natural Language (NL) Synthesis
Convert the generated schemas into messy natural language prompts for the experimental LLM.
```bash
# Emits NL prompts that haven't been generated yet
PYTHONPATH=code python3 -m dataset.batches
# -> Feed `code/data/render/batch_*.txt` to your LLM (e.g., Gemini, Claude, or local Gemma)
# -> Save the responses as `code/data/nl_in/<model_name>.jsonl`
#    (the committed nl_in/ files let you skip this manual step and reproduce our dataset)

# Ingest the generated NL back into the dataset
PYTHONPATH=code python3 -m dataset.ingest
```

#### Step 3.4: Experiment Execution (A vs B)
Run the experiment to evaluate Path A (Pure LLM) and Path B (LLM Schema + DP). The system utilizes self-correction loops for invalid schemas in Path B.
```bash
# Replace 'gemma4:12b' with your configured local/remote model
PYTHONPATH=code python3 -m experiment.run --model gemma4:12b
```
*(Note: You can use `PYTHONPATH=code python3 -m experiment.run --mock` to test the pipeline flow without an actual LLM.)*
