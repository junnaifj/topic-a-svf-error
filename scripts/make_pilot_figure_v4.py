#!/usr/bin/env python3
"""Two readable pilot result figures, using v3's unchanged data loaders.

Run: .venv/bin/python scripts/make_pilot_figure_v4.py
Writes only four v4 figure files. Existing CSVs, rasters, scripts and v1-v3
exports remain read-only. Atlas colours are imported, never redefined.
"""
from __future__ import annotations
import sys, re, json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import make_pilot_figure_v3 as v3
from make_context_maps import PALETTE
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.ticker import NullLocator, NullFormatter
from rasterio.transform import array_bounds
from PIL import Image
from pypdf import PdfReader

loaders=v3.v2
ROOT=v3.ROOT
RES=loaders.RESOLUTIONS
CLASSES=tuple(PALETTE)
STYLE={'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':9,
       'axes.titlesize':10,'axes.titleweight':'bold','xtick.labelsize':8,
       'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,
       'axes.linewidth':.65,'savefig.facecolor':'white','figure.facecolor':'white'}
OUTPUT_STEMS=('pilot_fig3a_dsm_grids_v4','pilot_fig3b_line_charts_v4')


def axes_cm(fig,x,y,w,h):
    width,height=fig.get_size_inches()*2.54
    return fig.add_axes([x/width,y/height,w/width,h/height])


def class_handles():
    return [Line2D([],[],color=colour,lw=2,marker='^' if name.startswith('A') else 'o',
                   markersize=4.2,markerfacecolor=colour,markeredgecolor='#333333',
                   markeredgewidth=.5,label=name) for name,colour in PALETTE.items()]


def clean_axis(ax,native=True):
    ax.set_xscale('log')
    values=RES if native else RES[1:]
    ax.set_xticks(values,labels=[f'{x:g}' for x in values])
    ax.xaxis.set_minor_locator(NullLocator());ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlim((.4,40) if native else (.8,40))
    ax.set_xlabel('Resolution (m)',fontsize=9,labelpad=3)
    ax.tick_params(labelsize=8,pad=2,length=3)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.18,lw=.5)


def export(fig,stem,size,expected_labels):
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    texts=[t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    minimum=min(t.get_fontsize() for t in texts);assert minimum>=8,minimum
    labels=[m for t in texts for m in re.findall(r'^\(([a-d])\)',t.get_text())]
    assert sorted(labels)==expected_labels,labels
    outside=[]
    for text in texts:
        b=text.get_window_extent(renderer)
        if b.x0<-.5 or b.y0<-.5 or b.x1>fig.bbox.width+.5 or b.y1>fig.bbox.height+.5:
            outside.append(text.get_text())
    assert not outside,('Clipped text',outside)
    target=ROOT/'figures'/stem
    fig.savefig(target.with_suffix('.png'),dpi=300,metadata={'Software':'Matplotlib; pilot v4'})
    fig.savefig(target.with_suffix('.pdf'),metadata={'Title':stem,'CreationDate':None,'ModDate':None})
    plt.close(fig)
    page=PdfReader(target.with_suffix('.pdf')).pages[0]
    actual=[float(page.mediabox.width)/72*2.54,float(page.mediabox.height)/72*2.54]
    assert np.allclose(actual,size,rtol=0,atol=1e-6)
    pdf_fonts=[]
    page.extract_text(visitor_text=lambda t,cm,tm,font,fs:pdf_fonts.append(fs) if t.strip() else None)
    assert min(pdf_fonts)>=8
    im=Image.open(target.with_suffix('.png'));assert all(abs(d-300)<.01 for d in im.info['dpi'])
    print(f'PASS {stem}: {actual[0]:g} x {actual[1]:g} cm; minimum text {minimum:g} pt; {im.size} px; 300 dpi')


def dsm_figure(grids,bounds,points):
    fig=plt.figure(figsize=(16/2.54,5.5/2.54),dpi=300)
    norm=Normalize(float(np.nanmin(grids[.5]['z'])),float(np.nanmax(grids[.5]['z'])))
    maps=[]
    for j,resolution in enumerate(RES):
        ax=axes_cm(fig,1.3+j*3.1,1.1,2.95,2.95);maps.append(ax)
        grid=grids[resolution];west,south,east,north=array_bounds(*grid['z'].shape,grid['transform'])
        image=ax.imshow(grid['z'],extent=(west,east,south,north),origin='upper',cmap='viridis',norm=norm,interpolation='nearest')
        for category,colour in PALETTE.items():
            selected=[p for p in points if p['group']+'_'+p['class']==category]
            xy=([float(p['x_2326']) for p in selected],[float(p['y_2326']) for p in selected])
            marker='^' if category.startswith('A') else 'o'
            # White underlay separates muted atlas colours from the dark DSM.
            ax.scatter(*xy,marker=marker,s=22,c='white',edgecolors='white',lw=.5,zorder=3)
            artist=ax.scatter(*xy,marker=marker,s=13,facecolors=colour,edgecolors='#333333',lw=.35,zorder=4)
            assert np.allclose(artist.get_facecolors()[0],plt.matplotlib.colors.to_rgba(colour))
        ax.set_xlim(bounds[0],bounds[2]);ax.set_ylim(bounds[1],bounds[3]);ax.set_aspect('equal')
        ax.set_title(f'{resolution:g} m',fontsize=10,fontweight='bold',pad=3)
        if j==0:
            ax.set_xticks([835400,835600]);ax.set_yticks([819800,820200])
            ax.ticklabel_format(style='plain',useOffset=False)
            ax.set_yticklabels(['819800','820200'],rotation=90,va='center')
            ax.tick_params(labelsize=8,length=2,pad=1.5)
            ax.set_xlabel('Easting (m)',fontsize=9,labelpad=2)
            ax.set_ylabel('Northing (m)',fontsize=9,labelpad=2)
        else:
            ax.set_xticks([]);ax.set_yticks([])
    cax=axes_cm(fig,13.85,1.1,.15,2.95)
    cb=fig.colorbar(image,cax=cax);cb.set_ticks([0,100,200]);cb.ax.tick_params(labelsize=8,pad=1,length=2)
    cb.set_label('DSM elevation (m)',fontsize=9,labelpad=3)
    fig.legend(handles=class_handles(),loc='upper center',bbox_to_anchor=(.52,.998),ncol=3,
               frameon=False,fontsize=8,handlelength=1.3,columnspacing=1.5,handletextpad=.4,
               borderpad=0,labelspacing=.35)
    fig.text(.98,.11,'EPSG:2326 | direct block means; fixed checkpoints',ha='right',fontsize=8)
    fig.text(.98,.025,'Reference DSM is not ground truth.',ha='right',fontsize=8)
    fig.canvas.draw()
    assert max(ax.get_position().height for ax in maps)-min(ax.get_position().height for ax in maps)<1e-10
    position=cax.get_position();map_position=maps[0].get_position()
    cax.set_position([position.x0,map_position.y0,position.width,map_position.height])
    assert abs(cax.get_position().height-map_position.height)<1e-10
    export(fig,OUTPUT_STEMS[0],[16,5.5],[])


def elevation(ax,group,samples,table1):
    categories=('low','roof','edge') if group=='A' else ('open','narrow','contrast')
    for cls in categories:
        colour=PALETTE[group+'_'+cls]
        selected=[p for p in samples if p['group']==group and p['category']==cls]
        for pid in sorted({p['point_id'] for p in selected}):
            series=sorted([p for p in selected if p['point_id']==pid],key=lambda p:float(p['res_m']))
            ax.plot([float(p['res_m']) for p in series],[float(p['delta_z_m']) for p in series],color=colour,lw=.65,alpha=.25)
        means=[float(next(p['bias_m'] for p in table1 if p['population']==group+'_'+cls and float(p['res_m'])==res)) for res in RES]
        ax.plot(RES,means,color=colour,lw=2,marker='o',ms=3.5)
    clean_axis(ax);ax.axhline(0,color='#888888',lw=.6)
    ax.set_ylabel('Δz vs 0.5 m (m)',fontsize=9,labelpad=3)


def svf(ax,raw,table2):
    for cls in ('open','narrow','contrast'):
        colour=PALETTE['B_'+cls]
        for scenario,style in [('S','-'),('F','--')]:
            selected=[p for p in raw if p['class']==cls and p['scenario']==scenario]
            for pid in sorted({p['point_id'] for p in selected}):
                lookup={float(p['res_m']):p for p in selected if p['point_id']==pid}
                valid=lambda p:scenario=='S' or p['buried']=='False'
                delta=[float(lookup[res]['dsvf_vs_0p5']) if valid(lookup[res]) else np.nan for res in RES]
                ax.plot(RES,delta,style,color=colour,lw=.65,alpha=.25)
                if scenario=='S':
                    buried=[p for p in lookup.values() if p['buried']=='True']
                    ax.scatter([float(p['res_m']) for p in buried],[float(p['dsvf_vs_0p5']) for p in buried],marker='x',s=21,color=colour,lw=.8,zorder=4)
            y=[]
            for res in RES:
                stored=next(p for p in table2 if p['class']==cls and float(p['res_m'])==res)
                n=int(stored[scenario+'_n']);value=float(stored[scenario+'_mean_dsvf']) if n else np.nan
                included=[p for p in selected if float(p['res_m'])==res and (scenario=='S' or p['buried']=='False')]
                assert len(included)==n
                if n:assert np.isclose(np.mean([float(p['dsvf_vs_0p5']) for p in included]),value,atol=1e-14,rtol=0)
                y.append(value)
            ax.plot(RES,y,style,color=colour,lw=2,marker='o',ms=3.5)
    clean_axis(ax);ax.axhline(0,color='#888888',lw=.6)
    ax.set_ylabel('Mean ΔSVF vs 0.5 m',fontsize=9,labelpad=3)
    ax.set_yticks([0,.4,.8])


def ranks(ax,ranking,reference):
    check={(p['scenario'],float(p['res_m'])):p for p in reference};printed=[]
    for scenario,colour,style,marker in [('S','#333333','-','o'),('F','#6D6D6D','--','s')]:
        selected={float(p['res_m']):p for p in ranking if p['scenario']==scenario};values=[]
        for res in RES[1:]:
            p=selected[res];rho=float(p['spearman_rho']) if p['spearman_rho'] else np.nan;n=int(p['n'])
            original=check[scenario,res]
            if n:assert f'{rho:.2f}'==f'{float(original["spearman_rho"]):.2f}'
            else:assert not original['spearman_rho']
            values.append(rho);printed.append((scenario,res,n,rho))
            if scenario=='F' and n:
                ax.annotate(f'F n={n}',(res,rho),xytext=(0,7),textcoords='offset points',ha='center',va='bottom',fontsize=8,color=colour)
        ax.plot(RES[1:],values,style,color=colour,lw=2,marker=marker,ms=4)
    for value in [.8,0]:ax.axhline(value,color='#999999',ls='--',lw=.8)
    clean_axis(ax,native=False);ax.set_ylim(-.3,1.28);ax.set_yticks([0,.4,.8,1])
    ax.set_ylabel('Spearman ρ vs 0.5 m',fontsize=9,labelpad=3)
    ax.text(30,1.05,'F n=0\nundefined',ha='center',va='center',fontsize=8,color='#6D6D6D')
    return printed


def line_figure(samples,table1,raw,table2,ranking,reference):
    fig=plt.figure(figsize=(16/2.54,14/2.54),dpi=300)
    # Equal landscape panels; wider gutters accommodate the 9 pt y labels.
    axes=[axes_cm(fig,x,y,6.45,4.8) for y in (8.4,2.2) for x in (1.35,9.2)]
    elevation(axes[0],'A',samples,table1);elevation(axes[1],'B',samples,table1)
    svf(axes[2],raw,table2);printed=ranks(axes[3],ranking,reference)
    titles=['(a) A points: Δz','(b) B points: Δz','(c) B points: ΔSVF','(d) SVF rank stability']
    for ax,title in zip(axes,titles):ax.set_title(title,fontsize=10,fontweight='bold',loc='left',pad=5)
    axes[0].set_yticks([-40,0,40,80]);axes[1].set_yticks([0,40,80,120])
    handles=class_handles()+[
        Line2D([],[],color='#333333',lw=2,ls='-',label='S: surface'),
        Line2D([],[],color='#6D6D6D',lw=2,ls='--',label='F: non-buried'),
        Line2D([],[],color='#333333',marker='x',ls='',ms=5,label='Buried (on S)'),
    ]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.51,.008),ncol=5,fontsize=8,frameon=False,
               columnspacing=.9,handletextpad=.4,handlelength=1.2,borderpad=0,labelspacing=.4)
    fig.canvas.draw()
    legend=fig.legends[0].get_window_extent(fig.canvas.get_renderer())
    lowest_label=min(ax.xaxis.label.get_window_extent(fig.canvas.get_renderer()).y0 for ax in axes)
    assert legend.y1<lowest_label-2,'Shared legend overlaps x-axis labels'
    export(fig,OUTPUT_STEMS[1],[16,14],list('abcd'))
    return printed


def main():
    source_names=set(loaders.INPUTS)|{'scripts/make_pilot_figure_v2.py','scripts/make_pilot_figure_v3.py','scripts/make_context_maps.py'}
    before={p:loaders.sha256(ROOT/p) for p in source_names}
    frozen={p:loaders.sha256(p) for i in (1,2,3) for p in (ROOT/'figures').glob(f'pilot_figure_v{i}.*')}
    points=loaders.read_csv('data/verification/checkpoints_verification.csv')
    samples=loaders.read_csv('data/verification/pilot_v1_dsm_points.csv')
    table1=loaders.read_csv('tables/table_1_dsm_errors.csv');table2=loaders.read_csv('tables/table_2_svf.csv')
    raw=loaders.read_csv('data/verification/svf_points.csv')
    ranking=loaders.read_csv('tables/table_3_check.csv');reference=loaders.read_csv('tables/table_3_svf_screening.csv')
    assert len(points)==30 and len({p['point_id'] for p in points})==30
    grids,bounds=loaders.map_inputs(points,samples)
    with plt.rc_context(STYLE):
        dsm_figure(grids,bounds,points)
        printed=line_figure(samples,table1,raw,table2,ranking,reference)
    assert all(loaders.sha256(ROOT/p)==h for p,h in before.items())
    assert all(loaders.sha256(p)==h for p,h in frozen.items())
    print('Atlas -> v4 class colours (identical):')
    for category,colour in PALETTE.items():print(f'  {category}: atlas={colour}; v4={colour}')
    print('Spearman rho from existing results (unchanged from v3):')
    for scenario,res,n,rho in printed:
        print(f'  {scenario} {res:g} m: rho='+ (f'{rho:.2f}' if np.isfinite(rho) else 'undefined')+f'; n={n}')
    print('PASS: existing data, other scripts and v1-v3 figure hashes unchanged')

if __name__=='__main__':main()
