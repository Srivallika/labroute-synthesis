# Phase 1 plan: foundation, data, baselines

**Status: planned. Nothing in this plan has been built or run yet.** Target: v0.1 by the end of February 2027
(see `ROADMAP.md`). Dates are planning targets, not guarantees.

## Goal

A reproducible benchmark on public high-throughput experimentation (HTE) data that shows how well simple
baselines predict whether a reaction meets an explicit success criterion, with calibration diagnostics and a
shuffled-label control. This phase tests the evaluation pipeline. It does not test the final method.

## What this phase cannot show

- It cannot show improved real-world synthesis success. That needs prospective laboratory validation.
- HTE yields are assay-based measurements (for example, UV peak-area percent), not isolated yields, and each
  dataset covers only a few reaction classes. Results are benchmark results, not evidence of general laboratory
  performance.

## Steps

1. **Pick one dataset first.** Candidates named in the endeavor statement: HiTEA (King-Smith et al., 2024), the
   Buchwald-Hartwig and Suzuki-Miyaura sets in `rxn4chemistry/rxn_yields`, and the Tarricone et al. (2026) files
   in SURF format. Before using any of them, confirm (a) the license of the data itself, not only of the code
   repository, (b) how the yield was measured, and (c) that zero-yield and low-yield reactions are present. Use
   the full files, not "positive-only" subsets.
2. **Write a loader.** Convert each row to an `Outcome` with `source="public"`, `yield_pct`, and the plate or
   batch identifier, where the data has one, stored in `conditions`. Define the success criterion explicitly (for example, yield at or
   above a threshold) and report results at more than one threshold. Run `labroute check-data` and report how
   many records were excluded and why.
3. **Split by plate or date, not at random.** Train on some plates and test on held-out plates. Report how the
   success rate varies between plates. Where the file carries no plate or date column, hold out a reagent axis
   instead, say which axis and why, and do not describe the result as a plate-based split (see Dataset notes).
4. **Run baselines.** (a) The global success rate. (b) The per-reaction-class success rate. (c)
   `BetaSuccessEstimator`. Note that with a coarse class key (c) is close to (b), so the first real experiment is
   a finer key, such as ligand or base, chosen before looking at test results.
5. **Evaluate.** Brier score, reliability table and expected calibration error (`evaluate.py`), plus
   `label_randomization_control`. Credit a model only where it clearly beats the shuffled-label control.
6. **Write results.** A script, `scripts/run_phase1.py`, writes `results/phase1_<dataset>.json` and a short
   `results/PHASE1_REPORT.md` that records the dataset version, the date it was obtained, the commit hash, the
   random seeds, the numbers, and the limitations above.
7. **Release v0.1.** Tag the release, update the README status, and confirm that the continuous-integration
   run is passing.

## Dataset notes

Facts confirmed under step 1, recorded as they are checked. Each one constrains what the report may claim.

### Buchwald-Hartwig (Ahneman et al., *Science* 360 (2018) 186-190)

Read from `data/Buchwald-Hartwig/Dreher_and_Doyle_input_data.xlsx` in `rxn4chemistry/rxn_yields`; loader in
`src/labroute/datasets/buchwald_hartwig.py`. Checked against the file on 2027-01-01.

- **Licence.** The `rxn4chemistry/rxn_yields` repository is MIT licensed, which covers the code. The terms of
  the screen data itself are not stated there, so confirm them before redistributing any of it. No dataset file
  is stored in this repository.
- **Yield measurement.** `Output` is a **GC assay yield in percent**, not an isolated yield. Any success label
  built on it is a label about an assay measurement.
- **Zero and low yields are present.** 3,955 rows, 236 of them at exactly 0% and 412 below 1%, so this is not a
  positive-only subset. The grid is 4 ligands x 22 additives x 3 bases x 15 aryl halides (3,960 combinations,
  5 absent), each combination appearing once.
- **No plate identifier.** All 16 sheets (`FullCV_01`-`FullCV_10`, `Test1`-`Test4`, `Plates1-3`, `Plate2_new`)
  hold the same 3,955 rows in a different order; sheet choice changes row order only. The step 3 split is
  therefore by isoxazole additive, the axis the source paper held out, which gives 22 groups. Say this in the
  report rather than calling it a plate split.

## Done when

- One command reproduces the report from a clean clone.
- Tests pass in continuous integration.
- The report states its limitations and does not claim more than the data can show.
