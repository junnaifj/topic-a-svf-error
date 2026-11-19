# Held-out targeted-upgrade test: analysis record

Record compiled on 30 Oct 2026 (Asia/Shanghai, UTC+8) at the review originally planned for Mon 2 Nov 2026. Every number below is read from the committed tables listed in §2; nothing has been re-estimated by hand. Times are UTC+8.

## 1. Question
Can a morphology-only rule select 5 m blocks for a 0.5 m DSM upgrade that improve street-level June shade decisions at held-out points? The rule uses only the 5 m DSM and 5 m DTM, with no checkpoint locations, no 0.5 m data and no shade output. The comparison is against (a) no upgrade and (b) random selection of the same number of blocks, i.e. equal area and equal illustrative cost.

## 2. Data provenance
**Reference surfaces.** CEDD 2020 airborne LiDAR, 0.5 m DSM/DTM, survey 2019-12-20 to 2020-02-02, EPSG:2326 (`data/acquisition_log.csv`). Raw ZIP/TIFF files stay local and outside git.

| Item | Provenance note | sha256 |
|---|---|---|
| data/processed/pre_svf/dsm_0p5m.tif (local only, gitignored) | n/a | b3e66fad77f5cd26bd353f751090d738d1af0dd9de12eaa6c1cd6fb7af95dde3 |
| data/processed/pre_svf/dtm_0p5m.tif (local only, gitignored) | n/a | 70f4b3f044ecc18fb58ee77b09df13e3c96ccd9e7c7c84e0c3184f1cefdba580 |
| data/processed/pre_svf/dsm_5m.tif (local only, gitignored) | n/a | bdcad4d589748dd975f07b544bc92f8e228ca43ad24c92ec553eb4eeeb7a8035 |
| config/hybrid_fair_config.json | local pre-publication revision (not part of public Git history); 29 Oct 15:36 | 38a22c96a44accede115cf3bffba611dd29535f2d973afcb0ee7afcc5faaef07 |
| config/shade_run_config.json | local pre-publication revision (not part of public Git history) | 1f67d27d4dafdda1c31782719b33c42747ecc9049e8ae025e061bc5ff5894e89 |
| config/domain_spec.json | local pre-publication revision (not part of public Git history) | 4ec28aaea584ff06dd2e6a70385abb5367e759aecf0f338ce3eb11ddc159e8d2 |
| scripts/fair_upgrade_test.py | local pre-publication revision (not part of public Git history) | cd37a70b61b23414b2d1300d4e3302fb96a81bd53342b49cebded7902bcd9f32 |
| scripts/shade_extract_metrics.py | local pre-publication revision (not part of public Git history) | a81f54c1fa1ab1ddedac53d9f61c484370853b1bc0a26642f633e94fd0b3d066 |
| scripts/umep_shadow_headless.py | local pre-publication revision (not part of public Git history) | 2f6d1318d73cf12f25acaf42f80e02651ef943e7e8caac3dee1348468a0eb732 |
| scripts/make_hybrid_dsm.py | local pre-publication revision (not part of public Git history) | 334813a4be2bd1d79b92ff265c2dfca4a10df7123e3a4528bb3d75a10438821a |
| src/p5_block_mean.py | local pre-publication revision (not part of public Git history) | 25a69ea3cc7564a2eab1bbbaa886cd426ef8be00b7f79fe9049651352c33387d |
| scripts/fair_upgrade_regret_ci.py | local pre-publication revision (not part of public Git history); 30 Oct 21:12 | 558c70886d2ff86a2b59764fd2c62d0b541db5d3103107200a01f9a916f43f07 |
| tables/hybrid_fair_eval_points.csv | local pre-publication revision (not part of public Git history); 29 Oct 16:40 | de888ca68f1f990aedac961487d705c32804dcbed873c89d0eb1387d253a7270 |
| tables/hybrid_fair_runs.csv | local pre-publication revision (not part of public Git history) | d624004813d8deccf458bd80647cfe7a4428c9d53dac4c1a7db86b916e46bdef |
| tables/hybrid_fair_metrics.csv | local pre-publication revision (not part of public Git history) | 77841606155da114fc210bf5ecc703deaa6e429ffb40d4297ec9a149044a7a17 |
| tables/hybrid_fair_ci.csv | local pre-publication revision (not part of public Git history) | 3c65217124fa8008eac345383f9c1525eb85a221bab00711233ccecb49ab0484 |
| tables/hybrid_fair_spatial.csv | local pre-publication revision (not part of public Git history) | e616bb1c5fb544886ad1aeebc5704d82b8473d2ebf4e3fb5a4c35ca78e99d331 |

- **Shade rasters and masks** are listed in `docs/heldout_upgrade_test_manifest.sha256` (277 files: the three DSM/DTM rasters above, `data/processed/shade/{0p5m,5m,hybrid_00pct}/*`, and `mask5.npy`, `sunlit_0900_1700_f64.npy` and `run_meta.json` for each of the 63 runs). These files are local only and gitignored. Check them with `shasum -a 256 -c docs/heldout_upgrade_test_manifest.sha256`.
- **UMEP.** The shade model is the installed processing_umep plugin (version 3.0) at `~/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins/processing_umep`. Its functions were executed unchanged through `scripts/umep_shadow_headless.py`, and the per-function sha256 values are stored in each `run_meta.json`.
- **Environment** (`.venv`, macOS 26.5.1 arm64): Python 3.12.14, numpy 2.3.5, pandas 2.2.3, rasterio 1.5.2 (GDAL 3.12.2), matplotlib 3.10.9; scipy is not installed. Declared requirements: `requirements-svf.txt` (sha256 c9258143458188cfab9481217cef3d661072140aad58c57e33cd30fffec339c1).

## 3. Selection rule (fixed in config/hybrid_fair_config.json, sha256 `38a22c96a44accede115cf3bffba611dd29535f2d973afcb0ee7afcc5faaef07`, before any result)
- **Score.** nDSM5 = DSM5 − DTM5, where DTM5 is the valid-only block mean of the 0.5 m DTM.
  - Window: 5 × 5 blocks (25 m × 25 m), truncated at the domain edge.
  - H = max(P90 of nDSM5 in the window − nDSM5 of the block, 0).
  - W = max(25 m × n_open/25, 5 m), with n_open = number of window blocks where nDSM5 ≤ 3.0 m.
  - S = H/W.
- **Ranking.** Blocks are ranked by S in descending order, with ties broken stably in row-major order.
- **Upgrade.** The top 5%, 10% and 20% of the 39,204 domain blocks (1,960, 3,920 and 7,841 blocks) take 0.5 m values; all other blocks keep the 5 m surface on the 0.5 m grid.
- **Random baseline.** 20 seeds (20261100–20261119). Each seed draws the same number of blocks uniformly at random from the whole domain, without replacement.
- **Upgraded area and illustrative cost.** 0.049, 0.098 and 0.196 km², i.e. €8.7, €17.4 and €34.9 at the Vexcel/UP42 5.5 cm price (`tables/hybrid_fair_metrics.csv`, `cost_eur_vexcel_up42_5p5cm`).
- **Shade run.** 21 June 2026, UTC+8, 09:00–17:00 inclusive, 30 min step, 17 steps, no vegetation and no wall shadows (`config/shade_run_config.json`). The score is the sunlit fraction averaged over the window.

## 4. Evaluation sets
- **B15.** The 15 B checkpoints (`data/verification/observers_pre_svf.csv`). These checkpoints were not used in selection, but they were used in the earlier pilot.
- **R200.** 200 random outdoor 0.5 m cells inside the reporting core (DSM05 − DTM05 ≤ 1.5 m), drawn with seed 20261029 without replacement (`tables/hybrid_fair_eval_points.csv`, R000–R199). The observer stands at the cell centre at z = DTM05 + 1.5 m.
- **Policies.** `all_points` (primary) keeps observers that lie below a model DSM. `nan_buried` drops a point for a model when the observer lies below that model's DSM. For example, 66 of the 200 R200 points are buried in the 5 m surface.

## 5. Metrics
In plain terms, regret is the percentage of shade benefit lost when a decision — for example selecting the 20 most shaded of 200 points for a shelter — is made on coarser data rather than on the 0.5 m reference: that is, information loss measured as decision loss.

- **Reference.** The full 0.5 m run.
- **Spearman ρ** between model and reference sunlit fraction, using average ranks for ties.
- **Regret (most-shaded, k).** The benefit of a point is 1 − reference sunlit fraction.
  - Regret = 100 × (benefit of the reference top-k − reference benefit of the model's top-k) / benefit of the reference top-k.
  - Top-k is taken by ascending sunlit fraction, with ties in input (point-ID) order.
  - k = 5 for B15 and k = 20 for R200 (`hybrid_fair_config.json`, key `k`).
- **Intervals** (`scripts/fair_upgrade_regret_ci.py`). Percentile 95% intervals from B = 2000 point resamples (seed 20261030).
  - The same resample indices are used for every model, so all comparisons are paired.
  - For the random baseline, the point estimate is the mean over the 20 seeds, and the interval is taken from the pooled seed × resample distribution.
- **Paired comparison.** Δ = regret(morph) − regret(comparator), and P(morph lower) is the share of resamples with Δ < 0.
  - Differences smaller than 1e-9 count as ties, not wins.
- **Spatial re-score.** All models are re-scored on two subsets of R200 points: (i) points whose own 5 m block is not upgraded by the morph mask of that share; (ii) points with no morph-upgraded block within 2 blocks (10 m, a 5 × 5 block window) of their own block.

## 6. Pass rules (set post hoc on 30 Oct 2026)
**Disclosure.** Both readings below were written on 30 Oct 2026, after the point estimates in `tables/hybrid_fair_metrics.csv` (sha256 `77841606155da114fc210bf5ecc703deaa6e429ffb40d4297ec9a149044a7a17`, 29 Oct 2026) had been seen. Neither was pre-registered. The narrative on the RP, Pilot and Methods Log pages now treats the stricter reading as the binding verdict and the paired reading as evidence of direction only.

### 6.1 Paired-probability rule
A share “passes” under this rule if P1 and P2 both hold (policy `all_points`, R200, k = 20):
- **P1.** Morph regret is lower than both hybrid_00pct (the 5 m surface on the 0.5 m grid) and native 5 m, with P(morph lower) ≥ 0.95 against each.
- **P2.** Morph is strictly better than at least 18 of the 20 random seeds (point estimate), and the median P(morph lower) over seeds is ≥ 0.90.

Under this rule only the 20% share passes (P vs hybrid_00pct = 0.99; 20 of 20 seeds beaten).

### 6.2 Stricter non-overlapping-interval rule (binding in the narrative)
A share passes only if the morphology regret 95% CI lies wholly below the no-upgrade (hybrid_00pct) 95% CI. At 20%, the intervals are 1.6% [0.3, 3.7] against 4.3% [2.1, 8.6] and still overlap, so **no share passes**. This is the same idea as the earlier draft criterion in the planning notes (ρ ≥ 0.8, regret at least 1 point below the 5 m surface with non-overlapping intervals), under which no share would pass either.

**Reading adopted for the PhD write-up.** The pilot shows a consistent direction of improvement (paired P = 0.99; 20 of 20 seeds) but not hard evidence under the stricter rule. More points, more areas and a criterion fixed in advance are required in the PhD.

## 7. Results (from tables/hybrid_fair_ci.csv, tables/hybrid_fair_spatial.csv, tables/hybrid_fair_metrics.csv)

**Reading.** Numbers below are unchanged. Under §6.1 (paired) only 20% passes; under §6.2 (stricter, binding in the write-up) no share passes.

**R200, policy `all_points`: Spearman ρ and regret (k = 20), 95% percentile bootstrap CI (B = 2000)**

| Model | n valid | ρ [95% CI] | Regret % [95% CI] |
|---|---|---|---|
| native_5m | 200 | 0.791 [0.704, 0.864] | 6.6 [3.7, 10.9] |
| hybrid_00pct | 200 | 0.821 [0.738, 0.889] | 4.3 [2.1, 8.6] |
| morph_05pct | 200 | 0.831 [0.749, 0.897] | 4.6 [1.7, 6.2] |
| morph_10pct | 200 | 0.830 [0.750, 0.898] | 3.6 [1.3, 5.4] |
| morph_20pct | 200 | 0.875 [0.806, 0.929] | 1.6 [0.3, 3.7] |
| random_05pct (pooled 20 seeds) | 200 | 0.830 [0.744, 0.897] | 4.4 [2.0, 8.4] |
| random_10pct (pooled 20 seeds) | 200 | 0.836 [0.751, 0.903] | 4.5 [1.7, 8.3] |
| random_20pct (pooled 20 seeds) | 200 | 0.846 [0.757, 0.912] | 4.6 [1.3, 8.2] |

**Paired comparisons and criterion, policy `all_points`** (Δ = morph − comparator, regret points)

| Share | Δ vs hybrid_00pct [95% CI] | P(morph lower) vs hybrid_00pct | Δ vs native 5 m [95% CI] | P vs native 5 m | Seeds strictly beaten (of 20) | Median P vs seeds | P1 | P2 | Passes paired |
|---|---|---|---|---|---|---|---|---|---|
| 5% | +0.33 [-4.56, 0.69] | 0.7865 | -1.97 [-6.69, -0.34] | 0.9855 | 3 | 0.757 | No | No | No |
| 10% | -0.66 [-5.25, 0.34] | 0.9035 | -2.96 [-7.52, -0.67] | 0.993 | 19 | 0.881 | No | No | No |
| 20% | -2.63 [-7.10, -0.67] | 0.99 | -4.93 [-8.94, -2.01] | 0.999 | 20 | 0.97 | Yes | Yes | Yes* |

\*Under the paired rule only. Under the stricter non-overlapping-interval rule (§6.2) the 20% intervals still overlap, so that share does not pass; the narrative treats this as direction of improvement, not hard evidence.

**R200, policy `nan_buried`: Spearman ρ and regret (k = 20), 95% percentile bootstrap CI (B = 2000)**

| Model | n valid | ρ [95% CI] | Regret % [95% CI] |
|---|---|---|---|
| native_5m | 134 | 0.928 [0.890, 0.955] | 1.4 [0.4, 5.2] |
| hybrid_00pct | 134 | 0.949 [0.919, 0.971] | 1.1 [0.0, 3.9] |
| morph_05pct | 140 | 0.954 [0.927, 0.974] | 0.7 [0.0, 2.8] |
| morph_10pct | 143 | 0.954 [0.927, 0.972] | 1.4 [0.0, 2.7] |
| morph_20pct | 158 | 0.968 [0.948, 0.982] | 0.0 [0.0, 0.7] |
| random_05pct (pooled 20 seeds) | 137 | 0.951 [0.920, 0.973] | 1.1 [0.0, 3.9] |
| random_10pct (pooled 20 seeds) | 139 | 0.954 [0.924, 0.974] | 1.1 [0.0, 3.9] |
| random_20pct (pooled 20 seeds) | 146 | 0.955 [0.921, 0.976] | 1.0 [0.0, 4.5] |

**Paired comparisons and criterion, policy `nan_buried`** (Δ = morph − comparator, regret points)

| Share | Δ vs hybrid_00pct [95% CI] | P(morph lower) vs hybrid_00pct | Δ vs native 5 m [95% CI] | P vs native 5 m | Seeds strictly beaten (of 20) | Median P vs seeds | P1 | P2 | Passes paired |
|---|---|---|---|---|---|---|---|---|---|
| 5% | -0.39 [-2.18, 1.02] | 0.788 | -0.75 [-3.94, 0.64] | 0.9345 | 19 | 0.726 | No | No | No |
| 10% | +0.28 [-2.20, 1.31] | 0.74 | -0.08 [-3.97, 0.65] | 0.9215 | 3 | 0.623 | No | No | No |
| 20% | -1.07 [-3.65, 0.34] | 0.889 | -1.43 [-4.98, -0.08] | 0.986 | 19 | 0.83 | No | No | No |

**Spatial re-score, policy `all_points` (regret %, k = 20)**

| Share | Subset | n points | native 5 m | hybrid_00pct | morph | random mean (20 seeds) | Seeds morph strictly beats |
|---|---|---|---|---|---|---|---|
| 5% | outside_upgraded_block | 194 | 5.7 | 3.7 | 3.4 | 3.6 | 12 |
| 5% | ge10m_from_upgraded_block | 167 | 5.1 | 3.4 | 3.1 | 3.2 | 12 |
| 10% | outside_upgraded_block | 183 | 5.9 | 5.5 | 5.5 | 4.9 | 2 |
| 10% | ge10m_from_upgraded_block | 124 | 3.6 | 4.3 | 4.3 | 3.8 | 3 |
| 20% | outside_upgraded_block | 158 | 5.6 | 4.2 | 4.6 | 3.7 | 2 |
| 20% | ge10m_from_upgraded_block | 64 | 8.1 | 3.3 | 4.3 | 4.1 | 8 |

**B15 (15 checkpoints), policy `all_points`, regret k = 5 (%)**

| Share | morph | random mean [min, max] | Seeds morph strictly beats |
|---|---|---|---|
| 5% | 13.9 | 27.4 [22.2, 40.3] | 20 |
| 10% | 13.9 | 27.8 [11.1, 40.3] | 19 |
| 20% | 13.9 | 30.0 [20.8, 41.7] | 20 |

B15 native_5m: regret k5 = 27.8%

B15 hybrid_00pct: regret k5 = 23.6%


## 8. Deviations from the plan and from the config
1. **Post-hoc additions.** The pass criterion (§6), the paired comparisons and the spatial re-score were added on 30 Oct 2026, after the first results.
2. **Different interval settings.** `config/hybrid_fair_config.json` specifies bootstrap n_boot = 10000 and seed 20260621, used for the single-model ρ CIs in `hybrid_fair_metrics.csv`. The regret intervals and paired comparisons in this record use B = 2000 and seed 20261030 (`fair_upgrade_regret_ci.py`).
3. **Shade source.** Shade for the 63 runs was computed in memory through the unchanged UMEP functions (`fair_upgrade_test.py --run`). This wrapper was validated as identical to saved step rasters (`--validate`). No QGIS GUI run was made for these runs.
4. **Code fix before the final tables.** During development of `fair_upgrade_regret_ci.py` (30 Oct), regrets equal to within floating-point rounding had been counted as wins. A tolerance of 1e-9 was added before the final tables were written. With it, the counts of seeds beaten equal those in `hybrid_fair_metrics.csv`.
5. **Two post hoc readings, and an earlier draft.** A draft criterion was written in local planning notes after the 29 Oct results (a superseded "Mon 2 Nov" plan, step 1; the notes are not in this repository). It was never committed to the repo. It required three things: held-out ρ ≥ 0.8; regret at least 1 percentage point below all-5 m, with non-overlapping bootstrap CIs; and better performance than most random seeds.
   - Under that draft, and under the stricter non-overlapping-interval rule of §6.2, no share passes. At 20%, regret is 1.6 [0.3, 3.7] vs 4.3 [2.1, 8.6], so the CIs overlap. At 10%, the gap is 0.7 points, and 5% is no better than no upgrade.
   - The paired-probability rule of §6.1 passes only at 20%. The PhD write-up now treats §6.2 as binding and §6.1 as evidence of direction only. Both rules are post hoc, and both are reported here.

## 9. Limitations
1. **Core concentration of the morphology selection.** The R200 points lie in the reporting core, and the morphology rule upgrades more core blocks than random selection does.
   - Core blocks are the 5 m blocks that overlap `core_bounds` in `config/domain_spec.json`: 10,100 of 39,204.
   - Share of core blocks upgraded, morph vs mean of 20 seeds: 5.4% vs 5.0% at 5%, 11.2% vs 10.1% at 10%, and 25.2% vs 20.2% at 20%. The morph value exceeds every seed at every share (maximum seed: 5.2%, 10.5% and 20.7%).
   - Part of the advantage at 20% may therefore come from upgrading more of the area where the points lie, rather than from better block choice. A redesigned baseline (random selection matched to the core or stratified by region, at equal core cost) is noted as possible future work within the PhD (Aim 4); it has not been run here.
2. **Ties in the reference top-20.** The 200 reference sunlit fractions take only 18 distinct values. 18 points lie below the 20th-lowest value (3/17 ≈ 0.176) and 18 points are tied at it, so input (point-ID) order decides which 2 of the 18 tied points enter the reference top-20. Model top-20 lists are also tie-broken in point-ID order.
3. **Spatial overlap.** R200 is not spatially separated from the upgraded blocks: 6, 17 and 42 points lie inside morph-upgraded blocks at 5%, 10% and 20%. On points outside those blocks, the 20% advantage over hybrid_00pct and random selection does not remain (§7, spatial table).
4. **Burial.** Under `nan_buried` no share passes, and ρ is 0.93–0.97 for every model, so the result depends on how buried observers are treated.
5. **Scope.** One district (Mong Kok), one day (21 June), one window (09:00–17:00), no vegetation, and illustrative costs only.

## 10. Reproducibility
```bash
cd /path/to/phd-topic-a-svf-error   # repository root
shasum -a 256 -c docs/heldout_upgrade_test_manifest.sha256        # local rasters, masks and sunlit grids
.venv/bin/python scripts/fair_upgrade_test.py --selftest            # PASS (re-run 30 Oct 2026)
.venv/bin/python scripts/fair_upgrade_regret_ci.py --selftest       # PASS (re-run 30 Oct 2026)
.venv/bin/python scripts/fair_upgrade_regret_ci.py --run            # about 26 s; rewrites tables/hybrid_fair_ci.csv and tables/hybrid_fair_spatial.csv
shasum -a 256 tables/hybrid_fair_ci.csv tables/hybrid_fair_spatial.csv
# full re-run of the 63 shade runs (e.g. 320 s for morph_10pct, run_meta.json "seconds"): fair_upgrade_test.py --run --workers 5, then --score
```
- **Re-run on 30 Oct 2026.** Re-running `fair_upgrade_regret_ci.py --run` reproduced both output tables byte for byte (sha256 as in §2). It also reproduced all 130 R200 rows of `tables/hybrid_fair_runs.csv` exactly, and each rebuilt mask matched the stored `mask5.npy`.
- **Core shares and ties (§9).** These were recomputed on 30 Oct 2026 from the stored `mask5.npy` files, `dsm_5m.tif` and the 0.5 m reference run. No new shade run was made.
