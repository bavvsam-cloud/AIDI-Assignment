# Assignment 4 · Implement it: training pipeline and experiments

You designed the project in Assignment 3. Now build it: the **training data pipeline**, then the **models and experiments** your A3 research decided on. A5 will serve the model you select here, so write code it can reuse.

Use your harness and your coding agent. You make the decisions and check the agent's work.

## What you submit

1. A link to your **public course GitHub repo** with your code, your experiment configs and results, and **`A4.md`** (or PDF) for Parts 1 and 4.
2. **A separate recording, 10 minutes or less**, with your **screen, voice and face**. Run your pipeline, show the checks passing, walk through your experiments, and explain the model you chose.

## Rules

- I don't need definitions. I need a why.
- Jot notes only. Redundant or padded answers lose marks.
- Don't read your recording from a script.

## Part 1 · Your spec for the coding agent

- Intent: what you are building in A4.
- Scope: what it must do.
- Exclusions: what it must not do, including no API and no peeking at July-December.
- Acceptance checks: exact results that prove it works.
- List any changed A3 decision with a reason.

## Part 2 · Training data pipeline

- Raw files -> eligible sales -> PLUTO join -> labels -> A3 features.
- One rerunnable command rebuilds the labelled table.
- Put feature code in a standalone importable module used by A5.
- Verify counts: 7,908 eligible joined rows; 7,894 labelled rows; Jan-Jun 3,750 at 54.1%; Jul-Dec 4,144 at 53.1%.
- Explain deliberate count differences in `A4.md`; unexplained differences are bugs.

## Part 3 · Experiments

- Benchmark first, then at least two models.
- Run 3-5 post-benchmark comparisons, each changing one factor.
- Record expectations before each run.
- Save JSON or YAML configs and rerun results next to them.
- Use Jan-Jun only for development, tuning, preprocessing, and cross-validation.
- Score Jul-Dec exactly once after choosing the model.

## Part 4 · Results

1. Results table: config name, cross-validation primary metric, and what it showed.
2. Each comparison: expected, happened, and why.
3. Chosen model, why, and holdout score.
4. Explainability: what drives predictions and whether it makes sense for Queens.
5. Splits: class share and PSI or similar drift checks and what they mean for A5.
6. Changes from A3: any decision evidence changed.

## Part 5 · Hand-off to A5

- Trained model.
- Metadata: model version, training date range, PLUTO version, ordered feature list, and threshold if used.
- Standalone feature module.
- One exact raw-input-to-feature-to-prediction example.

## Marking table

- 30%: spec and decisions.
- 30%: verification.
- 20%: working implementation.
- 20%: explanation.
