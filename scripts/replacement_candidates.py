#!/usr/bin/env python3
"""Reproduce frozen screening/selection, then propose reserves without swapping points.

Run from the project .venv: python scripts/replacement_candidates.py
No notebook is executed. Only the explicitly authorised original screening and
selection are reproduced. Native DSM/DTM reads and height proxies occur solely
inside that unchanged screening code. No resampling, candidate DSM comparisons,
delta-z, SVF, or candidate error statistics are calculated or exported.
"""
import argparse
import ast
import base64
from collections import Counter
from datetime import datetime
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import textwrap
from zoneinfo import ZoneInfo

import numpy as np
import rasterio
from rasterio.transform import rowcol, xy

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_RELATIVE = 'notebooks/01_dem_resample_compare.ipynb'
NOTEBOOK_SHA256 = '50fb465cf188dd434c8b5a72fbeefd743f1a44dc1ddb24a0b891d352e8669595'
COPIED_CELL_SHA256 = {'13': '9007cf704e6e349a986eb970cb4c7c181a3a90ae824d155cdf3abe3bf0b5b986', '14': '40cad8db6e78eff94d451c867f4fb261f5cda2274cd4ccdd592902fde20ced41'}
EXPECTED_A_POOLS = {'low':6169,'roof':529,'edge':12882}
EXPECTED_B_POOLS = {'open':13,'narrow':35,'contrast':68}

def source(cell):
    return ''.join(cell['source']) if isinstance(cell['source'],list) else cell['source']

def stdout(cell):
    return ''.join(''.join(o['text']) if isinstance(o['text'],list) else o['text']
                   for o in cell.get('outputs',[]) if o.get('name')=='stdout')

def sha256_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def section8_points(notebook):
    result=[]
    for line in stdout(notebook['cells'][16]).splitlines():
        a=[v.strip() for v in line.split('|')]
        if re.fullmatch(r'A_(?:low|roof|edge)_\d\d',a[0]) and len(a)==8:
            x,y=a[1].split(',');lon,lat=a[2].split(',')
            result.append(dict(point_id=a[0],group='A',category=a[3],x=x,y=y,lon=lon,lat=lat,route_id=''))
        if re.fullmatch(r'B_(?:open|narrow|contrast)_\d\d',a[0]) and len(a)==9:
            x,y=a[3].split(',');lon,lat=a[4].split(',')
            result.append(dict(point_id=a[0],group='B',category=a[0].split('_')[1],x=x,y=y,lon=lon,lat=lat,route_id=a[2]))
    assert len(result)==30,'Section 8 must contain all 30 published coordinate records'
    return result

def reproduce(ped_snapshot,building_snapshot,source_hashes):
    SOURCE=ROOT/'data/processed/cedd2020_dsm_core_0p5m.tif'
    source_hash_before=sha256_file(SOURCE)
    for relative,expected in source_hashes.items():
        assert sha256_file(ROOT/relative)==expected,relative
    with rasterio.open(SOURCE) as reader:
        assert reader.crs.to_epsg()==2326 and reader.count==1
        transform=reader.transform; bounds=reader.bounds
        assert transform.a==0.5 and transform.e==-0.5 and transform.b==transform.d==0
        z=reader.read(1,masked=True).astype('float64').filled(np.nan)
        assert z.shape==(998,1003)
    # BEGIN COPIED CELL 13
    from rasterio.features import rasterize
    from matplotlib.path import Path as MplPath
    from rasterio.windows import from_bounds
    import pyproj
    from pyproj import Transformer

    INPUT_HASHES = {str(SOURCE.relative_to(ROOT)): source_hash_before}
    for name in ['cedd2020_dtm_core_0p5m.tif', 'cedd2020_dsm_acq_0p5m.tif', 'cedd2020_dtm_acq_0p5m.tif']:
        path = ROOT / 'data/processed' / name
        INPUT_HASHES[str(path.relative_to(ROOT))] = sha256_file(path)
    EXPECTED_INPUT_SHA256 = {'data/processed/cedd2020_dsm_core_0p5m.tif': '8878268e4829e751aa2ef72747ce613fc19eecbb2195f03385889c9d0dba899c', 'data/processed/cedd2020_dtm_core_0p5m.tif': '59da4f8a184e5f5d4080855172216214902c750676ce9929561a9d0d02238814', 'data/processed/cedd2020_dsm_acq_0p5m.tif': '2fb7e93e018db6b3da660856b9102bc75a3b606b2a69abff30ccd3582ac14a8c', 'data/processed/cedd2020_dtm_acq_0p5m.tif': '5a1ef46191bec91c2cd41f02fd844de47c400e8940b04c28c5395266bd847e96'}
    assert INPUT_HASHES == EXPECTED_INPUT_SHA256, 'Frozen CEDD inputs differ; establish a new experiment version'
    with rasterio.open(ROOT/'data/processed/cedd2020_dtm_core_0p5m.tif') as s:
        assert s.transform == transform and s.shape == z.shape and s.crs.to_epsg() == 2326
        dtm_core = s.read(1, masked=True).astype(float).filled(np.nan)

    def esri_polygon(rings):
        groups=[]; holes=[]
        for ring in rings:
            a=np.asarray(ring)[:,:2]
            signed=np.sum(a[:-1,0]*a[1:,1]-a[1:,0]*a[:-1,1])/2
            if signed<0: groups.append([a.tolist()])
            else: holes.append(a.tolist())
        for ring in holes:
            match=next((g for g in groups if MplPath(g[0]).contains_point(ring[0])),None)
            if match is None: raise ValueError('Unassigned polygon hole')
            match.append(ring)
        return dict(type='MultiPolygon',coordinates=groups)

    with rasterio.open(ROOT/'data/processed/cedd2020_dsm_acq_0p5m.tif') as s:
        assert s.crs.to_epsg()==2326 and s.nodata is not None
        az=s.read(1,masked=True).astype(float).filled(np.nan); at=s.transform
    with rasterio.open(ROOT/'data/processed/cedd2020_dtm_acq_0p5m.tif') as s:
        assert s.crs.to_epsg()==2326 and s.transform==at and s.shape==az.shape and s.nodata is not None
        ad=s.read(1,masked=True).astype(float).filled(np.nan)
    an=az-ad
    cb=bounds; cz=z; ct=transform
    geoms=[esri_polygon(f['geometry']['rings']) for f in building_snapshot['features']]
    priority={'Podium':0,'Temporary Structure':1,'Open-sided Structure':1,'Tower':2}
    draw_order=sorted(range(len(geoms)),key=lambda i:(priority.get(building_snapshot['features'][i]['attributes']['BuildingBlockType'],1),i))
    bm=rasterize([(geoms[i],i+1) for i in draw_order],out_shape=az.shape,transform=at,fill=0,dtype='int32')
    bheight={}
    for label in np.unique(bm):
        if label:
            a=an[bm==label]; a=a[np.isfinite(a)&(a>=0)]
            bheight[int(label)]=float(np.percentile(a,90)) if len(a) else float('nan')
    def av(a,x,y):
        r,c=rowcol(at,x,y)
        return a[r,c] if 0<=r<a.shape[0] and 0<=c<a.shape[1] else np.nan
    def ray(x,y,nx,ny):
        for dist in np.arange(0.5,50.01,0.5):
            px,py=x+nx*dist,y+ny*dist
            label=int(av(bm,px,py))
            if label>0 and building_snapshot['features'][label-1]['attributes']['BuildingBlockType'] in ['Tower','Podium'] and bheight.get(label,0)>=3:
                return float(dist),label,bheight[label]
        return np.nan,0,np.nan

    audit=Counter(); candidates=[]
    for f in sorted(ped_snapshot['features'],key=lambda f:f['attributes']['PedestrianRouteID']):
        a=f['attributes']; audit['all_routes']+=1
        if not (a['Location']==1 and a['FeatureType']==1 and a['WeatherProof']==2 and a['Enabled']==1
                and a['PositionCertainty']==1 and a['AccessTimeID'] is None and a['FloorID'] is None):
            audit['attribute_excluded']+=1;continue
        audit['attribute_pass_routes']+=1
        for pathi,path in enumerate(f['geometry']['paths']):
            p=np.asarray(path,float); lengths=np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)
            cum=np.r_[0,np.cumsum(lengths)]
            for distance in np.arange(5,cum[-1]-2,10):
                i=min(np.searchsorted(cum,distance,side='right')-1,len(lengths)-1)
                if lengths[i]<=0: continue
                frac=(distance-cum[i])/lengths[i]; pos=p[i]+frac*(p[i+1]-p[i]); x,y=pos[:2]
                audit['sampled_route_positions']+=1
                if not (cb.left+10<x<cb.right-10 and cb.bottom+10<y<cb.top-10):
                    audit['outside_interior']+=1;continue
                candidate_z,d,h=float(av(az,x,y)),float(av(ad,x,y)),float(av(an,x,y))
                if not np.isfinite([candidate_z,d,h,pos[2]]).all() or not (-0.3<=h<=1 and abs(pos[2]-d)<=1) or av(bm,x,y)>0:
                    audit['ground_geometry_excluded']+=1;continue
                dx,dy=(p[i+1,:2]-p[i,:2])/lengths[i]
                left=ray(x,y,-dy,dx);right=ray(x,y,dy,-dx)
                if not np.isfinite([*left,*right]).all():
                    audit['no_bilateral_facades_within_50m']+=1;continue
                width=left[0]+right[0]; height=(left[2]+right[2])/2
                candidates.append(dict(x=float(x),y=float(y),route_z=float(pos[2]),dtm=d,ndsm=h,
                    route_id=a['PedestrianRouteID'],path=pathi,chainage_m=float(distance),
                    street=a['StreetNameEN'] or a['AliasNameEN'] or '(unnamed)',
                    nx=float(-dy),ny=float(dx),left_distance=left[0],right_distance=right[0],
                    left_label=left[1],right_label=right[1],left_height=left[2],right_height=right[2],
                    gap_m=width,h_proxy=height,aspect_proxy=height/width,
                    height_difference=abs(left[2]-right[2]),
                    height_ratio=max(left[2],right[2])/min(left[2],right[2]),attributes=a))
    audit['eligible_candidates']=len(candidates)

    assert az.shape == ad.shape
    assert at.a == 0.5 and at.e == -0.5
    # Exclude partial-support edge blocks using geometry only, before computing any Δz.
    full_rows = z.shape[0] // 60 * 60
    full_cols = z.shape[1] // 60 * 60
    before_support_filter = len(candidates)
    candidates = [p for p in candidates if (lambda rc: 0 <= rc[0] < full_rows and 0 <= rc[1] < full_cols)(rowcol(transform,p['x'],p['y']))]
    audit['partial_support_positions_excluded'] = before_support_filter - len(candidates)
    audit['eligible_candidates'] = len(candidates)
    print('B exclusion audit:', json.dumps(dict(audit), indent=2))
    print('Method note: only raw DSM-DTM differences used for screening; no source values clamped or edited.')
    # END COPIED CELL 13
    # BEGIN COPIED CELL 14
    # A: vectorised local windows; thresholds set before examining resampling errors.
    window = from_bounds(*bounds, transform=at).round_offsets().round_lengths()
    r0, c0 = int(window.row_off), int(window.col_off)
    bm_core = bm[r0:r0+z.shape[0], c0:c0+z.shape[1]]
    ndsm_core = z - dtm_core

    def window_stat(a, size, operation):
        w = np.lib.stride_tricks.sliding_window_view(np.pad(a, size//2, mode='edge'), (size, size))
        return getattr(np, operation)(w, axis=(-2, -1))

    range7 = window_stat(z, 7, 'max') - window_stat(z, 7, 'min')
    range11 = window_stat(z, 11, 'max') - window_stat(z, 11, 'min')
    min7 = window_stat(ndsm_core, 7, 'min'); max7 = window_stat(ndsm_core, 7, 'max')
    min11 = window_stat(ndsm_core, 11, 'min'); max11 = window_stat(ndsm_core, 11, 'max')
    label_min11 = window_stat(bm_core, 11, 'min'); label_max11 = window_stat(bm_core, 11, 'max')
    low_mask = (min7 >= -0.3) & (max7 <= 1) & (range7 <= 1) & (window_stat(bm_core, 7, 'max') == 0)
    tower_labels = [i+1 for i,f in enumerate(building_snapshot['features'])
                    if f['attributes']['BuildingBlockType'] == 'Tower']
    roof_mask = np.isin(bm_core, tower_labels) & (label_min11 == label_max11) & (range11 <= 2) & (ndsm_core >= 10)
    edge_mask = (label_min11 == 0) & (label_max11 > 0) & (min11 <= 1) & (max11 >= 10) & (range11 >= 10)

    def choose_spread(pool, n, forbidden=(), min_distance=30, unique_key=None):
        pool = sorted(pool, key=lambda p: (p['y'], p['x'], p.get('route_id', 0)))
        selected=[]; used={p[unique_key] for p in forbidden if unique_key in p} if unique_key is not None else set()
        center=np.mean([[p['x'], p['y']] for p in pool], axis=0) if pool else np.zeros(2)
        for _ in range(n):
            eligible=[]
            for p in pool:
                if unique_key is not None and p[unique_key] in used: continue
                existing=list(forbidden)+selected
                distances=[(p['x']-q['x'])**2+(p['y']-q['y'])**2 for q in existing]
                if distances and min(distances)<min_distance**2: continue
                score=min(distances) if distances else -((p['x']-center[0])**2+(p['y']-center[1])**2)
                eligible.append((score,p))
            if not eligible: raise ValueError('Insufficient points under frozen rules; do not silently relax thresholds')
            best=max(eligible,key=lambda pair:pair[0])[1]
            selected.append(best)
            if unique_key is not None: used.add(best[unique_key])
        return selected

    A=[]; A_POOL_COUNTS={}
    for category, mask in [('low', low_mask), ('roof', roof_mask), ('edge', edge_mask)]:
        pool=[]
        for row in range(20, min(z.shape[0]-20,full_rows), 4):
            for col in range(20, min(z.shape[1]-20,full_cols), 4):
                if not mask[row,col]: continue
                x,y=xy(transform,row,col,offset='center')
                label=int(bm_core[row,col])
                pool.append(dict(x=float(x),y=float(y),category=category,label=label,
                    ref_row=row,ref_col=col,ndsm=float(ndsm_core[row,col]),
                    local_range_m=float(range11[row,col]),group='A'))
        A_POOL_COUNTS[category]=len(pool)
        chosen=choose_spread(pool,5,forbidden=A,unique_key='label' if category=='roof' else None)
        for j,p in enumerate(chosen,1):
            p['point_id']=f'A_{category}_{j:02d}'
            p['evidence_status']='raster_rule_checked; footprint_supported_if_roof; historical_imagery_pending'
        A.extend(chosen)

    def is_open(p): return p['gap_m'] >= 20 and p['aspect_proxy'] <= 1
    def is_narrow(p): return p['gap_m'] <= 15 and p['aspect_proxy'] >= 1
    def is_contrast(p): return p['height_difference'] >= 20 and p['height_ratio'] >= 2
    B=[]; B_POOL_COUNTS={}
    for category, predicate in [('open',is_open), ('narrow',is_narrow),
                               ('contrast',lambda p:is_contrast(p) and not is_open(p) and not is_narrow(p))]:
        pool=[p for p in candidates if predicate(p)]
        B_POOL_COUNTS[category]=len(pool)
        chosen=choose_spread(pool,5,forbidden=B,unique_key='route_id')
        for j,p in enumerate(chosen,1):
            p.update(group='B',category=category,point_id=f'B_{category}_{j:02d}',
                     evidence_status='official_network_and_raster_screened; imagery_field_and_2020_temporal_match_pending')
        B.extend(chosen)

    checkpoints=A+B
    checkpoint_kind='A15_surface_diagnostics_and_B15_desktop_screened_pedestrian_candidates'
    wgs84=Transformer.from_crs(2326,4326,always_xy=True)
    for point in checkpoints:
        point['longitude'],point['latitude']=map(float,wgs84.transform(point['x'],point['y']))
    for group in [A,B]:
        assert len(group)==15 and len({p['point_id'] for p in group})==15
        distances=[np.hypot(p['x']-q['x'],p['y']-q['y']) for i,p in enumerate(group) for q in group[i+1:]]
        assert min(distances)>=30
    assert len({p['route_id'] for p in B})==15
    print('A candidate pools:', A_POOL_COUNTS)
    print('B candidate pools:', B_POOL_COUNTS)
    print('Selected A=15, B=15; minimum within-group spacing >=30 m; B route IDs unique: PASS')
    near_pairs=[(a['point_id'],b['point_id'],round(float(np.hypot(a['x']-b['x'],a['y']-b['y'])),2))
                for a in A for b in B if np.hypot(a['x']-b['x'],a['y']-b['y'])<30]
    print('A/B cross-group pairs <30 m (not independent replicates):',near_pairs)
    # END COPIED CELL 14

    return A,B,candidates,choose_spread,A_POOL_COUNTS,B_POOL_COUNTS,wgs84

def run(args,log):
    notebook_path=ROOT/NOTEBOOK_RELATIVE
    assert sha256_file(notebook_path)==NOTEBOOK_SHA256,'Notebook changed from the frozen review baseline'
    notebook=json.loads(notebook_path.read_text())
    script_text=Path(__file__).read_text()
    for index,expected in COPIED_CELL_SHA256.items():
        original=source(notebook['cells'][int(index)])
        copied=script_text.split('    # BEGIN COPIED CELL '+index+'\n',1)[1].split('    # END COPIED CELL '+index,1)[0]
        copied=textwrap.dedent(copied)
        assert copied==original,'Screening/selection copy differs at cell '+index
        assert hashlib.sha256(original.encode()).hexdigest()==expected
    text=stdout(notebook['cells'][27])
    section14=json.JSONDecoder().raw_decode(text[text.index('{'):])[0]
    assignments={}
    for node in ast.parse(source(notebook['cells'][11])).body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('PAYLOAD','SNAPSHOT_SHA256'):
            assignments[node.targets[0].id]=ast.literal_eval(node.value)
    decoded={};snapshot_hashes={}
    for name,payload in assignments['PAYLOAD'].items():
        raw=gzip.decompress(base64.b64decode(payload))
        actual=hashlib.sha256(raw).hexdigest()
        assert actual==assignments['SNAPSHOT_SHA256'][name]==section14['snapshot_hashes'][name],name
        snapshot_hashes[name]=actual;decoded[name]=json.loads(raw)
    log.update(notebook_sha256=NOTEBOOK_SHA256,copied_cell_sha256=COPIED_CELL_SHA256,
               source_hashes=section14['source_hashes'],snapshot_hashes=snapshot_hashes)
    A,B,candidates,choose_spread,apools,bpools,wgs84=reproduce(decoded['ped_snapshot'],decoded['building_snapshot'],section14['source_hashes'])
    log.update(expected_A_pools=EXPECTED_A_POOLS,observed_A_pools=apools,
               expected_B_pools=EXPECTED_B_POOLS,observed_B_pools=bpools)
    assert apools==EXPECTED_A_POOLS and bpools==EXPECTED_B_POOLS,'Candidate pool sizes changed'
    published=section8_points(notebook)
    matches=[]
    for expected,actual in zip(published,A+B):
        precision=2 if expected['group']=='A' else 3
        observed=dict(point_id=actual['point_id'],group=actual['group'],category=actual['category'],
                      x=format(actual['x'],'.'+str(precision)+'f'),y=format(actual['y'],'.'+str(precision)+'f'),
                      lon=format(actual['longitude'],'.7f'),lat=format(actual['latitude'],'.7f'),
                      route_id=str(actual.get('route_id','')))
        assert observed==expected,dict(expected=expected,observed=observed)
        matches.append(dict(**observed,match='PASS'))
    assert len(matches)==30
    log.update(selection_gate='PASS',selected_count=30,selected_matches=matches,
               coordinate_comparison='Exact Section 8 published precision: A x/y 2 dp, B x/y 3 dp; WGS84 7 dp. No rounding changes or coordinate transforms are applied to the frozen point set.')
    with args.verification_csv.open(newline='',encoding='utf-8') as f:
        reviewed=list(csv.DictReader(f))
    assert {p['point_id'] for p in reviewed}=={p['point_id'] for p in published}
    excluded_ids=[p['point_id'] for p in reviewed if p['group']=='B' and p['decision']=='exclude']
    assert all(p['group']=='B' for p in reviewed if p['decision']=='exclude'),'This reserve protocol is for B only'
    retained=[p for p in B if p['point_id'] not in excluded_ids]
    original_keys={(p['x'],p['y'],p['route_id'],p['path'],p['chainage_m']) for p in B}
    proposals=[];reserved=[];exhaustion=[]
    predicates=dict(open=lambda p:p['gap_m']>=20 and p['aspect_proxy']<=1,
                    narrow=lambda p:p['gap_m']<=15 and p['aspect_proxy']>=1)
    predicates['contrast']=lambda p:p['height_difference']>=20 and p['height_ratio']>=2 and not predicates['open'](p) and not predicates['narrow'](p)
    for excluded_id in excluded_ids:
        category=excluded_id.split('_')[1]
        pool=[p for p in candidates if predicates[category](p) and
              (p['x'],p['y'],p['route_id'],p['path'],p['chainage_m']) not in original_keys]
        for rank in (1,2):
            try:
                # The unchanged selector chooses one maximin continuation at a time.
                candidate=choose_spread(pool,1,forbidden=retained+reserved,min_distance=30,unique_key='route_id')[0]
            except ValueError:
                exhaustion.append(dict(excluded_id=excluded_id,next_rank=rank,reason='No further reserve satisfies the frozen class, spacing and route-uniqueness rules. Thresholds not relaxed.'))
                break
            longitude,latitude=map(float,wgs84.transform(candidate['x'],candidate['y']))
            spacing=min(float(np.hypot(candidate['x']-p['x'],candidate['y']-p['y'])) for p in retained+reserved)
            assert spacing>=30
            assert candidate['route_id'] not in {p['route_id'] for p in retained+reserved}
            candidate_id=f"B_{category}_route{candidate['route_id']}_path{candidate['path']}_chainage{candidate['chainage_m']:g}"
            proposals.append(dict(excluded_id=excluded_id,rank=rank,candidate_id=candidate_id,
                **{'class':category},x_2326=repr(candidate['x']),y_2326=repr(candidate['y']),
                lon=repr(longitude),lat=repr(latitude),route_id=candidate['route_id'],
                min_spacing_m=repr(spacing),status='needs_verification'))
            reserved.append(candidate)
    for relative,expected in section14['source_hashes'].items():assert sha256_file(ROOT/relative)==expected
    assert sha256_file(notebook_path)==NOTEBOOK_SHA256
    log.update(gate='PASS',excluded_ids=excluded_ids,retained_B_ids=[p['point_id'] for p in retained],
               reserve_count=len(proposals),reserve_ids=[p['candidate_id'] for p in proposals],
               exhaustion=exhaustion,
               reserve_order='CSV excluded-point order, then ranks 1 and 2; all original non-excluded B points including pending points are retained constraints. Earlier reserves also constrain later reserves. A/B cross-group spacing is not imposed, matching the original within-group rule.',
               candidate_elevation_values_exported=False,resampling_executed=False,
               delta_z_or_error_statistics_executed=False,svf_executed=False,point_swaps_applied=False,
               interpretation='Proposals only. Reserves have not been imagery-checked and require user approval before any substitution.')
    args.output_dir.mkdir(parents=True,exist_ok=True)
    fields=['excluded_id','rank','candidate_id','class','x_2326','y_2326','lon','lat','route_id','min_spacing_m','status']
    with (args.output_dir/'replacement_candidates.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(proposals)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verification-csv',type=Path,default=ROOT/'data/verification/checkpoints_verification.csv')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'data/verification')
    args=parser.parse_args()
    log=dict(gate='FAIL',checked_at_HKT=datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(),
             scope='Only authorised frozen screening/selection reproduction and reserve proposals; no notebook execution.')
    try:
        run(args,log)
    except Exception as error:
        log.update(gate='FAIL',error=repr(error),replacement_proposals_allowed=False)
        args.output_dir.mkdir(parents=True,exist_ok=True)
        (args.output_dir/'replacement_gate_check.json').write_text(json.dumps(log,indent=2)+'\n')
        raise
    (args.output_dir/'replacement_gate_check.json').write_text(json.dumps(log,indent=2)+'\n')
    print('Reproduction gate: PASS; all six pool sizes and all 30 published coordinate records match.')
    print('Reserve proposals:',log['reserve_count'],'; no points swapped; no candidate elevation/error analysis.')

if __name__=='__main__':
    main()
