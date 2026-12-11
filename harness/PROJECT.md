---
type: project
id: queens-sales
title: Queens Home Sale Classification for A3–A5
---

# Project brief

## Intent

Use one Queens home-sale classification project across Assignments 3, 4, and 5.
The [assignment handout](../project/Assignment3.md) defines the task and
submission requirements. The student owns the answers and choices.

## Product behavior

- A request supplies a Queens address and proposed sale date.
- The project predicts whether the sale price will be above the median of
  recent comparable sales in the property's ZIP code.
- The handout owns the exact data, eligibility, comparison-window, and label
  rules. See the [glossary](GLOSSARY.md).

## Technical choices

- A3 is research and design; do not write model code or train models for it.
- A4 implements the training-data pipeline and trains and compares the models
  the student chose.
- A5 serves the model through FastAPI and builds prediction-time features from
  the address and date.
- Do not select the user, models, benchmark, features, validation strategy,
  tuning, metrics, or other A3 answers for the student. Record their choices
  only after they state them.

## Acceptance and proof

- The [A3 answer file](../project/A3.md) remains student-owned.
- Each stage names what to read, do, produce, and verify.
- The student completes the A3 walk test before claiming it passed.

## Open questions

The student's A3 answers and modeling choices are student-owned. Ask before
changing a real decision. Use the questions in the assignment handouts and ask
one at a time.

## Links

- [Assignment 3 handout](../project/Assignment3.md)
- [Assignment 4 handout](https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment4.md)
- [Student answers](../project/A3.md)
- [Decisions](DECISIONS.md)
- [Glossary](GLOSSARY.md)
- [Stages](stages/)
