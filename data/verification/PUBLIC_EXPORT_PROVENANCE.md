# Public export provenance

This note describes how the published verification and documentation files in this
repository relate to the frozen private originals. It does not report a new analysis
run. Original computations were not rerun for this export.

## What changed in the public export

The private frozen original of `data/verification/checkpoints_verification.csv`
includes a `checked_by` identity field. That field is omitted here. No other CSV
column was changed: coordinates, imagery URLs and dates, first-pass review
judgements, `check_datetime_HKT`, `second_check` and `final_decision` are
unaltered. The first-pass review was an automated first-pass imagery review; the
omitted identity field must not be read as a human or applicant authorship claim.
Junnai's user-reported second check covers five rows only and is recorded in
`second_check`. It is not an independent re-validation of the first pass.

Documentation was edited so that wording matches that distinction, so that stale
"SVF has not yet been calculated" text does not contradict the completed pilot,
so that newly introduced machine-specific paths are portable, and so that
unpublished local git identifiers are not presented as public commit links.
A later documentation revision rewrote `README.md` for supervisor review and
updated stale status notes. None of those edits recalculates a numeric result.

The full original CSV and the private git history remain only on the local
`main` branch and its backup. They are not part of this public export.

## Historical QA records are frozen evidence

`data/verification/svf_integrity.json` and `data/verification/pilot_v1_qa.json`
keep their original hash values and true/false flags. Those values are frozen
evidence from the private original audit. They are not a live assertion that
every listed file in this public tree is byte-identical to those originals, and
they were not recalculated for this export.

In particular:

- `all_protected_sha256_unchanged` and `protected_files_unchanged` record the
  historical private check. The public export's sanitized CSV and README files
  necessarily differ, and local raw rasters listed in `protected_files` are
  absent from the public tree by design.
- `input_sha256` for `data/verification/checkpoints_verification.csv` in
  `pilot_v1_qa.json` is the frozen private original
  `77fbd2cbf49aa73a4da9847cb6be37f30af82a1ae91d268882014707a79d27b0`.
- `baseline_commit` in `pilot_v1_qa.json` names a local pre-publication
  revision that is not part of public Git history. It is retained only as
  historical evidence. The published baseline for S-record agreement is
  `data/verification/svf_points.csv` (sha256
  `9997db9a454f1900bf21744e5a426fe26f45bc8a9055f844e884afab29b8d19b`) and
  `data/verification/svf_class_summary.csv`.

Stored outputs in `notebooks/02_pre_svf_setup.ipynb` and
`notebooks/03_svf_S_F.ipynb` also quote the frozen private CSV hash. Those
cells are historical run output, not a live check of this export, and were not
rewritten.

Current sha256 values of the published files are listed in
`data/verification/public_export_manifest.json`. Compare the public tree
against that manifest, not against the frozen private hashes, unless you have
the private originals.

## Frozen private original vs public export (sanitized files)

| File | Frozen private original sha256 | Public export sha256 |
|---|---|---|
| `data/verification/checkpoints_verification.csv` | `77fbd2cbf49aa73a4da9847cb6be37f30af82a1ae91d268882014707a79d27b0` | `e96d4110f60ed41a84b0bf2853a02a0864eeca36c58132ce14811e4ade4ecc15` |
| `data/verification/README.md` | `03786d368a6a0baff31cb4e84ca34ef9a0ade2df0bce5a2504f34aeed2132ccf` | `23090c09ea345d3bc0fa9171178c86fb167b9dbdcebc9433d5ca7b0b448cdae2` |
| `README.md` | `e84079801f9c5d8433d1e1de22983054f72b00cfdf647bb9373b6e10806b7956` | `bf63789219fda50282d86b6116a0cb1a618a8d9f23ba4a5bf0b0d645953279cc` |

The public `scripts/make_figure2_pilot_v1.py` docstring was edited only to
remove unpublished git identifiers. Frozen private original sha256:
`d89be2ef06f318766e9313b305d18a4db8a353df399baf0aa17da2de6b47037f`. Public
export sha256: `cf8067999f9a51287f9d759d6469312972bded625089e4bb877239a14332abe0`.
