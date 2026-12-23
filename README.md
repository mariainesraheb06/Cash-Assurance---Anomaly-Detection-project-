# Anomaly detection in insurance policies

Student data-mining project ([ENSIA], [2026-2027]). It flags **unusual policies for a person to review**. There are no claims and no fraud labels, so a flag means "check", not "fraud".

**Team:** [Maria Ines RAHEB, Thiziri Kheddaoui, Ghada Zaioune] · **Supervisor:** [Mr.Medjber]

## Data is not included

## Method in short
1. **Cleaning** (`src/clean_data.py`): reads the 22 product sections of the accounting report into one policy table and derives the cover length and a "linked policy" flag.
2. **Exploration** (notebook): descriptive statistics, charts and PCA.
3. **Detection** (`src/detection.py`): [7] business rules, plus an Isolation Forest on the three largest products. Each policy gets a risk score from 0 to 100 and a list of reasons.
4. **Evaluation**: [describe how you evaluated: manual review of the top 20, tests with injected anomalies, or both].

## Setup and Run
to be added asap

## Limitations
- No fraud labels, so accuracy cannot be measured. Scores are for ranking, not proof.
- [Several products have too few policies to be analysed separately.]
- The score weights and thresholds are our own choices.

## Project layout