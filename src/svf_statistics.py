"""SVF reporting policy: buried F records are audit-only, never observations."""
from collections import defaultdict
import numpy as np


def is_buried(row):
    return str(row['buried']).lower() == 'true'


def included(row):
    return row['scenario'] != 'F' or not is_buried(row)


def summarise(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['class'], float(row['res_m']), row['scenario']].append(row)
    summaries = []
    for (cls, resolution, scenario), records in sorted(groups.items()):
        valid = [r for r in records if included(r)]
        summaries.append(dict(
            **{'class': cls}, res_m=resolution, scenario=scenario,
            n=len(valid), n_total=len(records),
            buried_count=sum(is_buried(r) for r in records),
            n_excluded=len(records)-len(valid),
            mean_dsvf=float(np.mean([float(r['dsvf_vs_0p5']) for r in valid])) if valid else None,
            status='defined' if valid else 'undefined'))
    return summaries
