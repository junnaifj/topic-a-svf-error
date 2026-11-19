"""Pilot v1 assembly and CSV tables; source rasters and P5 notebook stay read-only."""
from pathlib import Path
import csv
import io
import json
import subprocess
import numpy as np
import rasterio
from rasterio.transform import array_bounds, rowcol
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
import matplotlib.pyplot as plt
from .p5_block_mean import block_mean
from .svf_statistics import included, is_buried, summarise
from .svf_report import draw_svf_panel, save_svg
from .umep_core import sha256

# S records were historically compared to a local pre-publication revision
# (not part of public Git history). The published CSVs below are the frozen
# public baseline. See data/verification/PUBLIC_EXPORT_PROVENANCE.md.
PUBLIC_EXPORT_MANIFEST = Path('data/verification/public_export_manifest.json')
BASELINE_SVF_POINTS = Path('data/verification/svf_points.csv')
BASELINE_SVF_SUMMARY = Path('data/verification/svf_class_summary.csv')
RESOLUTIONS = (.5, 1, 5, 30)
COLOURS = {'low':'#7B3294','roof':'#E66101','edge':'#A6A600',
           'open':'#0072B2','narrow':'#D55E00','contrast':'#009E73'}


def read_csv(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def baseline_rows(root,path):
    """Read the published frozen CSV at path. This does not look up unpublished git objects."""
    return read_csv(root/path)


def verify_s(root,rows,summary):
    original=baseline_rows(root,'data/verification/svf_points.csv')
    assert [r for r in rows if r['scenario']=='S']==[r for r in original if r['scenario']=='S']
    # Every original point record, including audit-only buried F zeros, is preserved.
    assert rows==original
    before=baseline_rows(root,'data/verification/svf_class_summary.csv')
    index={(r['class'],float(r['res_m'])):r for r in before if r['scenario']=='S'}
    for row in summary:
        if row['scenario']=='S':
            previous=index[row['class'],row['res_m']]
            assert row['mean_dsvf']==float(previous['mean_dsvf']) and row['n']==int(previous['n'])


def dsm_inputs(root):
    path=root/'data/processed/cedd2020_dsm_core_0p5m.tif'
    before=sha256(path)
    with rasterio.Env(GDAL_PAM_ENABLED='NO'),rasterio.open(path) as src:
        assert src.crs.to_epsg()==2326 and src.res==(.5,.5)
        values=src.read(1,masked=True).astype('float64').filled(np.nan)
        transform=src.transform;bounds=tuple(src.bounds)
    scenarios={.5:dict(z=values,k=1,coverage=np.isfinite(values).astype(float),transform=transform)}
    for resolution in RESOLUTIONS[1:]:
        scenarios[resolution]=block_mean(values,transform,resolution)
    points=read_csv(root/'data/verification/checkpoints_verification.csv')
    assert len(points)==30 and sum(p['group']=='A' for p in points)==15
    assert sum(p['group']=='B' and p['final_decision']=='keep' for p in points)==15
    samples=[]
    for p in points:
        x,y=float(p['x_2326']),float(p['y_2326'])
        rr,cc=rowcol(transform,x,y);reference=float(values[rr,cc])
        for resolution,result in scenarios.items():
            row,col=rowcol(result['transform'],x,y)
            elevation=float(result['z'][row,col]);support=float(result['coverage'][row,col])
            assert support==1,'A checkpoint has partial support'
            samples.append(dict(point_id=p['point_id'],group=p['group'],category=p['class'],
                                x=x,y=y,res_m=resolution,row=int(row),col=int(col),
                                reference_m=reference,elevation_m=elevation,delta_z_m=elevation-reference,
                                support=support))
    notebook=json.loads((root/'notebooks/01_dem_resample_compare.ipynb').read_text())
    texts=[''.join(o.get('text',[])) for c in notebook['cells'] for o in c.get('outputs',[])]
    audit=next(t for t in texts if 'Full 120-row sampling audit:' in t)
    audit=audit.split('Full 120-row sampling audit:',1)[1].split('\n',1)[1]
    frozen={}
    for line in audit.splitlines():
        parts=[p.strip() for p in line.split('|')]
        if len(parts)==6 and parts[0].startswith(('A_','B_')):
            frozen[parts[0],float(parts[1])]=parts
    assert len(frozen)==120
    for sample in samples:
        parts=frozen[sample['point_id'],sample['res_m']]
        assert parts[2].replace(' ','')==f"{sample['row']},{sample['col']}"
        assert float(parts[3])==float(f"{sample['elevation_m']:.3f}")
        assert float(parts[4])==float(f"{sample['delta_z_m']:.3f}")
        assert float(parts[5])==sample['support']
    saved_text=next(t for t in texts if t.startswith('Full-core metrics on original 0.5 m support:'))
    saved=json.loads(saved_text[saved_text.index('['):])
    table1=[]
    for resolution,result in scenarios.items():
        reconstructed=np.repeat(np.repeat(result['z'],result['k'],0),result['k'],1)[:values.shape[0],:values.shape[1]]
        errors=(reconstructed-values)[np.isfinite(values)]
        metric=dict(population='full_core',sample_unit='native_0p5m_pixel',res_m=resolution,n=len(errors),
                    bias_m=float(errors.mean()),mae_m=float(np.abs(errors).mean()),rmse_m=float(np.sqrt(np.mean(errors**2))))
        if resolution!=.5:
            previous=next(p for p in saved if p['res_m']==resolution)
            assert metric['n']==previous['n']
            for key in ('bias_m','mae_m','rmse_m'):
                assert abs(metric[key]-previous[key])<1e-12
        table1.append(metric)
    for label in ('A_all','B_all','A_low','A_roof','A_edge','B_open','B_narrow','B_contrast'):
        group,category=label.split('_')
        for resolution in RESOLUTIONS:
            selected=[p for p in samples if p['group']==group and p['res_m']==resolution
                      and (category=='all' or p['category']==category)]
            errors=np.array([p['delta_z_m'] for p in selected])
            table1.append(dict(population=label,sample_unit='checkpoint',res_m=resolution,n=len(selected),
                               bias_m=float(errors.mean()),mae_m=float(np.abs(errors).mean()),
                               rmse_m=float(np.sqrt(np.mean(errors**2)))))
    assert before==sha256(path)
    return scenarios,points,samples,table1,bounds


def build(root):
    svf=read_csv(root/'data/verification/svf_points.csv');summary=summarise(svf)
    verify_s(root,svf,summary)
    stored=read_csv(root/'data/verification/svf_class_summary.csv')
    assert len(stored)==len(summary)==24
    for actual,expected in zip(stored,summary):
        assert actual['class']==expected['class'] and float(actual['res_m'])==expected['res_m'] and actual['scenario']==expected['scenario']
        assert int(actual['n'])==expected['n']
        assert (float(actual['mean_dsvf']) if actual['mean_dsvf'] else None)==expected['mean_dsvf']
    expected_counts={.5:{'open':5,'narrow':5,'contrast':5},1:{'open':4,'narrow':4,'contrast':4},
                     5:{'open':2,'narrow':1,'contrast':1},30:{'open':0,'narrow':0,'contrast':0}}
    for row in summary:
        if row['scenario']=='F':
            assert row['n']==expected_counts[row['res_m']][row['class']]
            valid=[p for p in svf if p['class']==row['class'] and float(p['res_m'])==row['res_m']
                   and p['scenario']=='F' and included(p)]
            assert not any(is_buried(p) for p in valid)
            assert len(valid)==row['n']
            assert (float(np.mean([float(p['dsvf_vs_0p5']) for p in valid])) if valid else None)==row['mean_dsvf']
    scenarios,points,samples,table1,bounds=dsm_inputs(root)
    write_csv(root/'data/verification/pilot_v1_dsm_points.csv',samples)
    write_csv(root/'tables/table_1_dsm_errors.csv',table1)
    table2=[]
    for cls in ('open','narrow','contrast'):
        for resolution in RESOLUTIONS:
            pair={s['scenario']:s for s in summary if s['class']==cls and s['res_m']==resolution}
            table2.append(dict(**{'class':cls},res_m=resolution,
                               S_mean_dsvf=pair['S']['mean_dsvf'],S_n=pair['S']['n'],
                               F_mean_dsvf=pair['F']['mean_dsvf'],F_n=pair['F']['n'],
                               F_buried_count=pair['F']['buried_count'],F_status=pair['F']['status']))
    write_csv(root/'tables/table_2_svf.csv',table2)
    fig=plt.figure(figsize=(19,12.4))
    outer=fig.add_gridspec(2,1,height_ratios=[1,.95],left=.065,right=.93,top=.88,bottom=.27,hspace=.43)
    top=outer[0].subgridspec(1,4,wspace=.18)
    norm=Normalize(float(np.nanmin(scenarios[.5]['z'])),float(np.nanmax(scenarios[.5]['z'])))
    axes=[]
    for j,resolution in enumerate(RESOLUTIONS):
        ax=fig.add_subplot(top[0,j]);axes.append(ax);result=scenarios[resolution]
        west,south,east,north=array_bounds(*result['z'].shape,result['transform'])
        im=ax.imshow(result['z'],extent=(west,east,south,north),origin='upper',cmap='viridis',norm=norm,interpolation='nearest')
        for group,marker,colour in [('A','^','#FDE725'),('B','o','#F7F7F7')]:
            selected=[p for p in points if p['group']==group]
            ax.scatter([float(p['x_2326']) for p in selected],[float(p['y_2326']) for p in selected],
                       marker=marker,s=27,facecolor=colour,edgecolor='#222222',linewidth=.65)
        ax.set_xlim(bounds[0],bounds[2]);ax.set_ylim(bounds[1],bounds[3]);ax.set_aspect('equal')
        ax.set_title(f"{'Reference' if resolution==.5 else 'Block mean'} {resolution:g} m",fontsize=11)
        ax.set_xlabel('Easting (m)',fontsize=9);ax.ticklabel_format(style='plain',useOffset=False)
        ax.tick_params(labelsize=8,axis='x',rotation=25)
        if j==0:ax.set_ylabel('Northing (m), EPSG:2326',fontsize=9)
        else:ax.tick_params(labelleft=False)
    fig.colorbar(im,ax=axes,label='DSM elevation (m; source datum)',fraction=.016,pad=.015)
    fig.text(.065,.94,'(a) Four DSM grids; fixed A/B checkpoints',fontsize=12,fontweight='bold')
    fig.legend(handles=[Line2D([],[],ls='',marker='^',mfc='#FDE725',mec='#222222',label='A: surface diagnostics (15)'),
                            Line2D([],[],ls='',marker='o',mfc='#F7F7F7',mec='#222222',label='B: footway candidates (15)')],
                   loc='upper left',bbox_to_anchor=(.40,.953),ncols=2,fontsize=9,frameon=False)
    bottom=outer[1].subgridspec(1,3,width_ratios=[1,1,2.15],wspace=.4)
    for j,group in enumerate(('A','B')):
        ax=fig.add_subplot(bottom[0,j])
        categories=('low','roof','edge') if group=='A' else ('open','narrow','contrast')
        for category in categories:
            selected=[p for p in samples if p['group']==group and p['category']==category]
            for pid in sorted({p['point_id'] for p in selected}):
                series=sorted([p for p in selected if p['point_id']==pid],key=lambda p:p['res_m'])
                ax.plot([p['res_m'] for p in series],[p['delta_z_m'] for p in series],color=COLOURS[category],lw=.6,alpha=.2)
            means=[next(p['bias_m'] for p in table1 if p['population']==group+'_'+category and p['res_m']==x) for x in RESOLUTIONS]
            ax.plot(RESOLUTIONS,means,color=COLOURS[category],marker='o',lw=1.9,label=category.capitalize()+' (n=5)')
        ax.axhline(0,color='.5',lw=.7);ax.set_xscale('log');ax.set_xticks(RESOLUTIONS,labels=['0.5','1','5','30'])
        ax.set(xlabel='DSM resolution (m)',ylabel='Δz vs native surface (m)',title=f'(b) {group}: '+('surface diagnostics' if group=='A' else 'footway candidates'))
        ax.legend(fontsize=8);ax.grid(alpha=.15)
    ax=fig.add_subplot(bottom[0,2]);draw_svf_panel(ax,svf,summary)
    ax.set_title('(c) ΔSVF by B class',fontsize=12)
    fig.suptitle('Mong Kok pilot: DSM aggregation and observer-dependent SVF',fontsize=17,y=.985)
    fig.text(.065,.035,'Maps and Δz: P5 core, direct valid-only block means; shared origin. SVF: unchanged external domain/windows.\n'
             'S uses all B points. F excludes buried points; 30 m F is undefined. Changing F samples limit cross-resolution comparisons.\n'
             'Thin curves: individual points. Thick curves: class means. Reference DSM is not ground truth; points are purposively selected.',fontsize=10,va='bottom')
    figure=root/'figures/pilot_figure_v1'
    fig.savefig(figure.with_suffix('.png'),dpi=180)
    save_svg(fig,figure.with_suffix('.svg'))
    fig.savefig(figure.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
    plt.close(fig)
    integrity=json.loads((root/'data/verification/svf_integrity.json').read_text())
    manifest_path=root/PUBLIC_EXPORT_MANIFEST
    if manifest_path.exists():
        # Frozen hashes in svf_integrity.json are historical evidence only.
        # Live checks use the public-export manifest for files present in this tree.
        manifest=json.loads(manifest_path.read_text())
        for path,expected in manifest['public_file_sha256'].items():
            assert sha256(root/path)==expected, path
    else:
        assert all(sha256(root/path)==expected for path,expected in integrity['protected_files'].items())
    qa={'public_export_notice':'Historical flags and hashes in data/verification/pilot_v1_qa.json are frozen private-original evidence; this function does not rewrite that historical record as a live public-tree assertion. See data/verification/PUBLIC_EXPORT_PROVENANCE.md.',
        'baseline_source':'published data/verification/svf_points.csv and svf_class_summary.csv (historically compared to a local pre-publication revision, not part of public Git history)',
        'S_point_records_exactly_unchanged':True,'S_summary_means_and_n_exactly_unchanged':True,
        'all_120_point_records_preserved':True,'buried_F_records_used_in_statistics':0,
        'F_n_by_resolution_and_class':expected_counts,'F_30m_is_undefined':True,
        'P5_120_samples_match_saved_audit_to_printed_precision':True,'full_core_metrics_match_saved_P5_to_1e_12':True,
        'protected_files_unchanged':len(integrity['protected_files']),'table_1_rows':len(table1),'table_2_rows':len(table2),
        'input_sha256':{path:sha256(root/path) for path in ('notebooks/01_dem_resample_compare.ipynb','notebooks/02_pre_svf_setup.ipynb',
                     'data/verification/checkpoints_verification.csv','data/verification/svf_points.csv',
                     'data/processed/cedd2020_dsm_core_0p5m.tif')},
        'figure_files':{p.name:{'bytes':p.stat().st_size,'sha256':sha256(p)} for p in [figure.with_suffix(ext) for ext in ('.png','.svg','.pdf')]}}
    qa_path=root/'data/verification/pilot_v1_qa.json'
    if manifest_path.exists():
        # Do not overwrite the frozen historical QA record in the public export.
        return table1,table2,qa
    qa_path.write_text(json.dumps(qa,indent=2)+'\n')
    return table1,table2,qa
