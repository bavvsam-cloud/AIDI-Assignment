# Assignment 5 · Serve it: FastAPI, Docker, and data pipelines

Put the A4 model behind a FastAPI endpoint and build prediction-time data pipelines that reproduce A4 features exactly.

## Part 1 · Your spec

- Intent, scope, exclusions, and acceptance examples.
- Include one good request and exact responses for address-not-found, ambiguous address, and invalid date.
- List any change from A3 with a reason.

## Part 2 · Data pipeline

- Extract and load PLUTO lots and any sales needed for features.
- Define a schema and stable lot key.
- Reject bad records with a reason and keep rejects separate.
- Make imports rerunnable without duplicate rows.

## Part 3 · Inference feature pipeline

- Normalize an address and find zero, one, or several lots.
- Load imported lot data, not raw files.
- Reuse the exact A4 feature module.
- Predict with the saved model and metadata.

## Part 4 · Endpoint

- `/predict` accepts address and proposed sale date.
- Return probability, class, model version, PLUTO version, and lot BBL.
- Return clear errors for no lot, ambiguous lot, and invalid date.
- Serve through Docker.

## Part 5 · Tests

- Feature parity with the A4 saved example.
- Endpoint tests for good and problem requests.
- Data-contract and rerun tests.

## Marking table

- 30%: spec and decisions.
- 30%: verification.
- 20%: working implementation.
- 20%: explanation.
