cd ~/Projects/MoneyMule

mkdir -p docs

cat > docs/research_requirements.md <<'EOF'
# MoneyMule 2.0 — Research Requirements Specification

Version: 0.1
Status: Draft
Date: December 2026

## 1. Research Direction

MoneyMule investigates an evidence-grounded framework integrating behavioral
anomaly detection and temporal transaction-network analysis to support
explainable financial investigations and prioritization.

Detection and investigation utility will be evaluated as distinct outcomes.

## 2. Research Questions

### RQ1 — Detection
How effectively can behavioral anomaly detection identify potentially
suspicious account activity compared with transparent rule-based baselines?

### RQ2 — Integration
Does integrating temporal and transaction-network evidence improve detection
prioritization and investigative context compared with account-level anomaly
detection alone?

### RQ3 — Explainability
Can structured evidence aggregation produce traceable and useful investigative
explanations compared with isolated anomaly scores?

## 3. Research Hypotheses

H1: Account-level behavioral features can identify deviations from normal
synthetic transaction behavior better than simple threshold rules.

H2: Temporal and graph context can improve prioritization for selected
suspicious-pattern scenarios beyond account-level anomaly scores.

H3: Structured evidence aggregation improves traceability and interpretability.

H4: Including legitimate high-volume and complex benign scenarios reduces
dependence on transaction volume as a suspiciousness proxy.

These hypotheses are unverified and require empirical evaluation.

## 4. Functional Requirements

FR-01: Ingest transaction data from documented schemas.
FR-02: Validate data integrity and report malformed records.
FR-03: Generate reproducible behavioral features.
FR-04: Detect behavioral anomalies using configurable methods.
FR-05: Analyze temporal transaction patterns.
FR-06: Construct and analyze transaction networks.
FR-07: Identify candidate multi-hop transaction sequences.
FR-08: Aggregate findings into structured evidence records.
FR-09: Generate cautious behavioral role hypotheses.
FR-10: Associate claims with source transactions and computed metrics.
FR-11: Represent counter-evidence and uncertainty.
FR-12: Evaluate models against ground truth and baselines.
FR-13: Present findings through an interactive interface.
FR-14: Generate evidence-grounded summaries for human review.

## 5. Non-Functional Requirements

- Reproducibility through recorded configurations and random seeds.
- Independently testable analytical components.
- Traceable evidence provenance.
- Maintainable architecture and typed interfaces.
- Explicit validation and error handling.
- Responsible interpretation of model outputs.
- Privacy-preserving data handling.
- Clear separation of anomaly scores, heuristic scores, and probabilities.

## 6. Evaluation

Detection:
- Precision
- Recall
- F1
- PR-AUC where applicable
- Precision at K
- False-positive analysis

Integration:
- Rules-only baseline
- Account-level anomaly baseline
- Temporal analysis
- Graph analysis
- Combined analysis
- Ablation studies

Explainability:
- Evidence traceability
- Observation correctness
- Unsupported-claim rate
- Counter-evidence coverage

Robustness:
- Multiple random seeds
- Scenario variation
- Legitimate high-volume accounts
- Noise and missing data
- Behavior changes

Synthetic results must not be presented as proof of real-world AML effectiveness.

## 7. Scope

In scope:
- Transaction ingestion and validation
- Synthetic and suitable public datasets
- Behavioral feature engineering
- Anomaly detection
- Temporal analysis
- Graph analytics
- Candidate flow reconstruction
- Evidence provenance
- Role hypotheses
- Evaluation
- Investigation dashboard
- Evidence-grounded assistance

Out of scope:
- Automated criminal classification
- Automated account freezing or regulatory decisions
- Unsupported exact fund provenance
- Unauthorized real financial data
- Claims of real-world effectiveness based solely on synthetic evaluation

## 8. Responsible Interpretation

MoneyMule is an investigative decision-support system.

An anomaly is not proof of fraud.
A behavioral role is a hypothesis.
A transaction path is not necessarily proof of fund provenance.
Human review remains essential.

## 9. Candidate Research Contribution

A unified evidence-grounded workflow integrating account-baseline deviations,
temporal behavior, network context, and behavioral hypotheses, evaluated for
detection and investigative utility against isolated analytical baselines.

Novelty remains to be verified through literature review.
EOF