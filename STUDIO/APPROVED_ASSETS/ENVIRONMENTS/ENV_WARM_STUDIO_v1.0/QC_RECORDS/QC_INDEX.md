# ENV_WARM_STUDIO_v1.0 — QC Records Index

The QC evidence stays inside the locked release. This index only points to it and copies nothing.
All paths are relative to `releases/ENV_WARM_STUDIO_v1.0/`.

| Record | File | Result |
|---|---|---|
| Release QA report | `ENV_WARM_STUDIO_v1.0_QA_REPORT.md` | Released and locked, PASS with approved exception |
| Saturation policy 1.0.0 | `qc/stage5_1_saturation_policy_v1.json` | superseded by 1.1.0 |
| Saturation policy 1.1.0 (with EXC-S51-ACCENT-001) | `qc/stage5_1_saturation_policy_v1_1.json` | in force |
| QC v2 result under policy 1.0.0 | `qc/STAGE5_1_SATURATION_QC_v2_RESULT_policy1.0.0_FAIL.json` | **FAIL** (0.840 > 0.75), preserved |
| QC v2.1 result under policy 1.1.0 | `qc/STAGE5_1_SATURATION_QC_v2_1_RESULT.json` | PASS under exception; global 0.5625 PASS |
| Per-frame accent p99 | `qc/STAGE5_1_ACCENT_P99_PER_FRAME.json` | 126 frames > 0.75 (shots S02, S03, S05) |
| Accent masks + manifest | `qc/masks/accent_v1/` | 891 masks, 19 registered objects |
| Mask alignment preflight | `qc/STAGE5_1_MASK_ALIGNMENT_PREFLIGHT.{png,json}` | aligned |
| Accent diagnostic | `qc/STAGE5_1_ACCENT_GATE_DIAGNOSTIC.png` | shadowed faces of the treadmill rails |
| Asset integrity | `qc/STAGE5_1_ASSET_INTEGRITY_REPORT.json` | PASS |
| Final render technical QC | `qc/stage5_1_final_qc.json` | PASS (891 frames, no black frames or flicker, audio identical) |
| Visual and regression QA | `qc/stage5_1_qa.json` | PASS (motion, camera and timing identical to Stage 5) |
| Original saturation audit (history) | `qc/audit_history/STAGE5_1_SATURATION_AUDIT.md`, `STAGE5_1_SATURATION_METRICS.json`, `STAGE5_1_FINAL_QC_DECISION.md` | 0.51 vs 0.721 explained as a sampling inconsistency; whole-frame per-frame p99 max 0.740, 232 frames > 0.62 (diagnostic history) |
| Stage 5.1 reports (history) | `qc/stage5_1_reports/` | visual audit, QA, limitations, render completion |

**Recorded corrections:**
- The Stage 5.1 QA report once labelled a gate PASS without a numeric comparison. This is recorded in the audit.
- The Stage 5.1 render "external kill" note was later attributed to out-of-memory (see the Stage 6 recovery report).
