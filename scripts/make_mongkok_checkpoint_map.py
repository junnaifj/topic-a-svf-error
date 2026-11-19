#!/usr/bin/env python3
"""Map the official Mong Kok planning boundary and the 30 frozen checkpoints.

Run: .venv/bin/python scripts/make_mongkok_checkpoint_map.py
Existing inputs are read-only. Boundary responses/provenance and PNG previews
remain under ignored materials_local/; the map PDF/SVG can be committed.
The boundary is the statutory planning scheme, not an inferred neighbourhood.
"""
from __future__ import annotations
import csv, hashlib, json, os, sys, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
sys.dont_write_bytecode=True
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/mongkok-boundary-map-mpl')
os.environ['GDAL_PAM_ENABLED']='NO'
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as PolygonPath
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.lines import Line2D
from matplotlib.colors import LightSource
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from pypdf import PdfReader
from make_context_maps import PALETTE, frame, north, scale, box

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'materials_local'
CACHE=LOCAL/'sources/mongkok_ozp_boundary_2326.json'
OUT=ROOT/'figures/context/05_mongkok_boundary'
SERVICE='https://www.ozp.tpb.gov.hk/arcgis2/rest/services/DATA/OZP_PLAN_CSDI/FeatureServer/0'
QUERY=SERVICE+'/query?'+urllib.parse.urlencode({'where':"NAME_ENG LIKE '%MONG KOK%'",'outFields':'*','returnGeometry':'true','outSR':2326,'f':'json'})
OFFICIAL_PLANS='https://www.tpb.gov.hk/en/list_of_plans/plan_schd_ozp.html'
MAP_NAME='M5_mongkok_boundary_checkpoints'


def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
 return h.hexdigest()

def read_points():
 with (ROOT/'data/verification/checkpoints_verification.csv').open(newline='',encoding='utf-8') as f:
  points=list(csv.DictReader(f))
 assert len(points)==len({p['point_id'] for p in points})==30
 for p in points:
  p['x_2326']=float(p['x_2326']);p['y_2326']=float(p['y_2326'])
 assert all(sum(p['group']+'_'+p['class']==cls for p in points)==5 for cls in PALETTE)
 return points

def boundary():
 CACHE.parent.mkdir(parents=True,exist_ok=True)
 if not CACHE.exists():
  with urllib.request.urlopen(QUERY,timeout=60) as response:CACHE.write_bytes(response.read())
 data=json.loads(CACHE.read_text());assert 'error' not in data
 assert len(data['features'])==1 and not data.get('exceededTransferLimit',False)
 assert data['spatialReference'].get('latestWkid',data['spatialReference'].get('wkid'))==2326
 feature=data['features'][0];assert feature['attributes']['NAME_ENG'].lower()=='mong kok'
 rings=[np.asarray(ring,float) for ring in feature['geometry']['rings']]
 assert len(rings)==1,'A changed GIS topology requires review before using this frozen map'
 ring=rings[0]
 limits=[float(ring[:,0].min()),float(ring[:,1].min()),float(ring[:,0].max()),float(ring[:,1].max())]
 # Shift to a local origin before shoelace summation to avoid cancellation.
 xy=ring-ring[0];area=abs(float(np.sum(xy[:-1,0]*xy[1:,1]-xy[1:,0]*xy[:-1,1])/2))
 return feature['attributes'],rings,limits,area

def hillshade(bounds):
 path=ROOT/'data/processed/cedd2020_dsm_mosaic_0p5m.tif'
 with rasterio.Env(GDAL_PAM_ENABLED='NO'),rasterio.open(path) as src:
  assert src.crs.to_epsg()==2326 and src.res==(.5,.5)
  # Read only the needed extent at 1 m for display; do not write a raster.
  clipped=[max(bounds[0],src.bounds.left),max(bounds[1],src.bounds.bottom),min(bounds[2],src.bounds.right),min(bounds[3],src.bounds.top)]
  window=from_bounds(*clipped,transform=src.transform).round_offsets().round_lengths()
  height=max(2,int(round(window.height*.5)));width=max(2,int(round(window.width*.5)))
  z=src.read(1,window=window,out_shape=(height,width),masked=True,resampling=Resampling.nearest)
  actual=list(rasterio.windows.bounds(window,src.transform))
  dx=(actual[2]-actual[0])/width;dy=(actual[3]-actual[1])/height
  mask=np.ma.getmaskarray(z)
  values=z.filled(np.nan).astype(float);valid=np.isfinite(values)
  assert valid.any()
  values[~valid]=float(np.nanmedian(values))
  shade=LightSource(azdeg=315,altdeg=45).hillshade(values,vert_exag=1,dx=dx,dy=dy)
  shade=np.ma.array(shade,mask=mask|~valid)
 return shade,actual

def backdrop(ax,shade,bounds):
 ax.set_facecolor('#F2F2F2')
 ax.imshow(shade,extent=[bounds[0],bounds[2],bounds[1],bounds[3]],origin='upper',cmap='gray',vmin=0,vmax=1,alpha=.55,interpolation='nearest',zorder=0)

def scatter(ax,points):
 for category,colour in PALETTE.items():
  selected=[p for p in points if p['group']+'_'+p['class']==category]
  ax.scatter([p['x_2326'] for p in selected],[p['y_2326'] for p in selected],
             s=37,marker='^' if category.startswith('A') else 'o',c=colour,
             edgecolors='#333333',linewidths=.65,zorder=5)

def labels(ax,points,core):
 ordered=sorted(points,key=lambda p:p['x_2326'])
 for side,selected in [('left',ordered[:15]),('right',ordered[15:])]:
  selected=sorted(selected,key=lambda p:-p['y_2326'])
  for p,yy in zip(selected,np.linspace(core[3]+5,core[1]-5,15)):
   left=side=='left';xx=core[0]-16 if left else core[2]+16
   colour=PALETTE[p['group']+'_'+p['class']]
   ax.annotate(p['point_id'],(p['x_2326'],p['y_2326']),xytext=(xx,yy),textcoords='data',
               ha='right' if left else 'left',va='center',fontsize=7.7,color='#333333',zorder=6,
               bbox={'facecolor':'white','alpha':.95,'edgecolor':colour,'linewidth':.9,'pad':2},
               arrowprops={'arrowstyle':'-','color':colour,'lw':.8,'alpha':.9})

def main():
 originals=[ROOT/'data/verification/checkpoints_verification.csv',ROOT/'config/domain_spec.json',
            ROOT/'data/processed/cedd2020_dsm_mosaic_0p5m.tif']
 hashes={str(p.relative_to(ROOT)):sha(p) for p in originals}
 points=read_points();attributes,rings,bounds,area=boundary()
 polygon=PolygonPath(rings[0]);outside=[p['point_id'] for p in points if not polygon.contains_point((p['x_2326'],p['y_2326']))]
 assert not outside,outside
 spec=json.loads((ROOT/'config/domain_spec.json').read_text());core=spec['core_bounds']
 full=[bounds[0]-160,bounds[1]-140,bounds[2]+160,bounds[3]+150]
 shade,coverage=hillshade(full)
 fig,axes=plt.subplots(1,2,figsize=(14,8.5),gridspec_kw={'width_ratios':[1.05,1.35]})
 fig.subplots_adjust(left=.065,right=.965,bottom=.25,top=.86,wspace=.20)
 fig.suptitle('M5 | Mong Kok planning boundary and pilot checkpoints',x=.06,ha='left',fontsize=17,fontweight='bold',y=.97)
 fig.text(.06,.918,'Official planning definition: '+attributes['PLAN_NO']+' | 30 unchanged coordinates | atlas class colours',fontsize=10,color='#555555')
 for ax in axes:backdrop(ax,shade,coverage)
 ax=axes[0]
 for ring in rings:
  ax.add_patch(PathPatch(PolygonPath(ring),facecolor='none',edgecolor='#555555',linewidth=1.8,zorder=3))
 box(ax,core,'#333333','--',1.4,zorder=4);scatter(ax,points)
 frame(ax,full,'Mong Kok planning scheme and study core');north(ax);scale(ax,200)
 ax.set_xticks([834500,835000,835500,836000]);ax.set_yticks([819500,820000,820500])
 ax.legend(handles=[Line2D([],[],color='#555555',lw=1.8,label='Planning boundary: '+attributes['PLAN_NO']),
                    Line2D([],[],color='#333333',ls='--',lw=1.4,label='Pilot core: 501.5 x 499 m')],
           loc='upper left',framealpha=.96,fontsize=8,borderpad=.5)
 ax.annotate('Pilot core',((core[0]+core[2])/2,core[3]),xytext=(0,18),textcoords='offset points',ha='center',fontsize=9,
             bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':2},arrowprops={'arrowstyle':'-','color':'#333333'})
 ax=axes[1];zoom=[core[0]-160,core[1]-65,core[2]+160,core[3]+65]
 box(ax,core,'#333333','--',1.4,zorder=3);scatter(ax,points);labels(ax,points,core)
 frame(ax,zoom,'Checkpoint detail | labels moved, points fixed');north(ax);scale(ax,100,y_fraction=.025)
 ax.set_xticks([835300,835500,835700]);ax.set_yticks([819800,820000,820200])
 names={'A_low':'A_low: low surface (5)','A_roof':'A_roof: roof interior (5)','A_edge':'A_edge: height boundary (5)',
        'B_open':'B_open: open footway (5)','B_narrow':'B_narrow: narrow street (5)','B_contrast':'B_contrast: height contrast (5)'}
 # Matplotlib fills legend entries column-wise; interleave A/B to keep A on top.
 order=['A_low','B_open','A_roof','B_narrow','A_edge','B_contrast']
 handles=[Line2D([],[],marker='^' if key.startswith('A') else 'o',linestyle='',markerfacecolor=PALETTE[key],markeredgecolor='#333333',markersize=6,label=names[key]) for key in order]
 fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.52,.13),ncol=3,fontsize=9,frameon=False,columnspacing=2.2,handletextpad=.6)
 notes=[
  'CRS: EPSG:2326 (HK 1980 Grid). Boundary: Planning Department / Town Planning Board OZP GIS, '+attributes['PLAN_NO']+' (approved 29 Oct 2024).',
  'Basemap: CEDD 2020 LiDAR DSM hillshade, 1 m display sampling; azimuth 315 deg, altitude 45 deg. Pale grey where mosaic coverage is unavailable.',
  'A: surface diagnostics (no SVF calculated). B: footway receptors. All 30 points fall inside this planning boundary; colours match the checkpoint atlas.',
  'The statutory planning boundary is not a neighbourhood/census definition. The dashed pilot core is an analysis extent. No field verification is implied.',
 ]
 for y,text in zip([.095,.074,.053,.032],notes):fig.text(.06,y,text,fontsize=7.8,color='#555555',url=SERVICE if y==.095 else None)
 OUT.mkdir(parents=True,exist_ok=True);previews=LOCAL/'previews';previews.mkdir(parents=True,exist_ok=True)
 fig.savefig(OUT/(MAP_NAME+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
 fig.savefig(OUT/(MAP_NAME+'.svg'),metadata={'Date':None})
 fig.savefig(previews/(MAP_NAME+'.png'),dpi=300)
 plt.close(fig)
 for p,expected in hashes.items():assert sha(ROOT/p)==expected,p
 reader=PdfReader(OUT/(MAP_NAME+'.pdf'));text=reader.pages[0].extract_text()
 for p in points:assert text.count(p['point_id'])==1,p['point_id']
 receipt={'source':'Planning Department / Town Planning Board official OZP plan geometry','service_url':SERVICE,'query_url':QUERY,
          'plan_list_url':OFFICIAL_PLANS,'attributes':attributes,'source_sha256':sha(CACHE),'retrieved_HKT':datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(),
          'boundary_definition':'Statutory Mong Kok planning scheme; not an inferred neighbourhood or census boundary','crs':'EPSG:2326',
          'boundary_bounds':bounds,'boundary_area_m2':area,'point_count':30,'points_inside_boundary':30,'points_outside':outside,
          'palette':PALETTE,'input_hashes_unchanged':hashes,'hillshade_display_sampling_m':1,'mosaic_display_bounds':coverage,
          'outputs':[str(p.relative_to(ROOT)) for p in sorted(OUT.glob('*'))]}
 (LOCAL/'sources/mongkok_boundary_source.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
