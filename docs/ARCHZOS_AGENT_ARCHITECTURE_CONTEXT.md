# ArchzOS Agent Architecture Context

`passk-reliability` is the measurement layer for agent reliability inside the
ArchzOS OSS suite.

## 1) Reliability instrumentation over orchestration

This repo does not replace existing agent stacks. It instruments any compatible
agent (LangGraph, MCP-style, custom) and measures repeated-run degradation.

## 2) CI-gateable risk control

By exposing pass^k and flakiness thresholds as a CLI gate, this repo turns
reliability from a dashboard-only concern into a deploy-time control.

## 3) Cohesion with ArchzOS OSS stack

- `trifecta-guard`: runtime security policy enforcement.
- `abstain-bench`: confident-error and calibrated abstention scoring.
- `passk-reliability`: repeated-run reliability and variance measurement.

Together, they provide safety, truthfulness, and reliability evaluation layers.
