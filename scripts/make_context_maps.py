#!/usr/bin/env python3
"""Context maps, native DSM display chips and a local checkpoint photo atlas.

Run with the project .venv. Existing repo inputs are always read-only.
  python scripts/make_context_maps.py --maps-only
  python scripts/capture_streetview.py --reuse
  python scripts/make_context_maps.py --atlas-only
Outputs: figures/context/ (PDF/SVG only tracked); materials_local/ (all local).
M1 uses Natural Earth 1:10m land v5.1.1 (public domain), downloaded on demand.
M2-M4 boundaries are configured analysis rectangles, not administrative borders.
"""
from __future__ import annotations
import argparse, ast, base64, csv, gzip, hashlib, json, math, os, struct, urllib.request, zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/mong-kok-context-mpl')
os.environ.setdefault('GDAL_PAM_ENABLED','NO')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path as PlotPath
from matplotlib.lines import Line2D
import numpy as np
import pyproj
import rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader, simpleSplit
from pypdf import PdfReader, PdfWriter

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'materials_local'; MAPS=ROOT/'figures/context'
PALETTE={'A_low':'#7A9CC6','A_roof':'#C98A7A','A_edge':'#D2B26E','B_open':'#8DB596','B_narrow':'#9C8DC1','B_contrast':'#C77D9B'}
DOMAIN='#555555';CORE='#333333';LAND='#F2F2F2';WATER='#DCDCDC'
LAND_URL='https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip'
LAND_PAGE='https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/'
SPEC=json.loads((ROOT/'config/domain_spec.json').read_text());CB=SPEC['core_bounds'];DB=SPEC['bounds']
TO_WGS=pyproj.Transformer.from_crs(2326,4326,always_xy=True)
TO_GRID=pyproj.Transformer.from_crs(4326,2326,always_xy=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':12,'axes.labelsize':9,'svg.fonttype':'none','savefig.facecolor':'white'})

def read_csv(path):
 with Path(path).open(newline='',encoding='utf-8') as h:return list(csv.DictReader(h))
def write_csv(path,records):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='',encoding='utf-8') as h:
  w=csv.DictWriter(h,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
 return h.hexdigest()
def checkpoint_data():
 verification=read_csv(ROOT/'data/verification/checkpoints_verification.csv');assert len(verification)==30
 observer={d['point_id']:d for d in read_csv(ROOT/'data/verification/observers_pre_svf.csv')}
 nb=json.loads((ROOT/'notebooks/01_dem_resample_compare.ipynb').read_text())
 # Decode the frozen route response only; do not execute or rerun notebook cells.
 tree=ast.parse(''.join(nb['cells'][11]['source']))
 payload=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAYLOAD' for t in n.targets))
 ped=json.loads(gzip.decompress(base64.b64decode(payload['ped_snapshot'])))
 routes={str(f['attributes']['PedestrianRouteID']):f['geometry']['paths'] for f in ped['features']}
 points=[];geod=pyproj.Geod(ellps='WGS84')
 for v in verification:
  pid=v['point_id'];x=float(v['x_2326']);y=float(v['y_2326']);lon,lat=TO_WGS.transform(x,y);xx,yy=TO_GRID.transform(lon,lat)
  err=math.hypot(xx-x,yy-y);assert err<.5,(pid,err)
  assert CB[0]<=x<=CB[2] and CB[1]<=y<=CB[3],pid
  heading='';route_distance=''
  if v['group']=='B':
   o=observer[pid];assert x==float(o['x']) and y==float(o['y'])
   candidates=[]
   for path in routes[v['route_id']]:
    for a,b in zip(path,path[1:]):
     a=np.asarray(a[:2]);b=np.asarray(b[:2]);ab=b-a
     if ab@ab==0:continue
     t=np.clip((np.array([x,y])-a)@ab/(ab@ab),0,1);dist=float(np.linalg.norm(a+t*ab-[x,y]))
     candidates.append((dist,a,b))
   dist,a,b=min(candidates,key=lambda t:t[0]);la,pa=TO_WGS.transform(*a);lb,pb=TO_WGS.transform(*b)
   heading=float(geod.inv(la,pa,lb,pb)[0]%360);route_distance=dist
  points.append(dict(point_id=pid,group=v['group'],**{'class':v['class']},x_2326=x,y_2326=y,lon=lon,lat=lat,
    route_id=v['route_id'],roundtrip_error_m=err,proposed_heading_deg=heading,heading_source='frozen route segment, WGS84 geodesic azimuth' if heading!='' else 'not applicable',route_distance_m=route_distance))
 assert Counter(p['group']+'_'+p['class'] for p in points)==Counter({k:5 for k in PALETTE})
 write_csv(LOCAL/'points_wgs84.csv',points)
 return points

def north(ax):
 ax.annotate('N',xy=(.955,.93),xytext=(.955,.82),xycoords='axes fraction',ha='center',va='center',fontsize=10,fontweight='bold',arrowprops={'arrowstyle':'-|>','lw':1.3,'color':'#333333'},bbox={'facecolor':'white','alpha':.8,'edgecolor':'none','pad':2})
def scale(ax,length,y_fraction=.06):
 x0,x1=ax.get_xlim();y0,y1=ax.get_ylim();x=x0+.06*(x1-x0);y=y0+y_fraction*(y1-y0)
 ax.plot([x,x+length],[y,y],color='#333333',lw=3)
 ax.text(x+length/2,y+.015*(y1-y0),f'{length/1000:g} km' if length>=1000 else f'{length:g} m',ha='center',va='bottom',fontsize=9,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':1.5})
def frame(ax,bounds,title=None):
 ax.set_xlim(bounds[0],bounds[2]);ax.set_ylim(bounds[1],bounds[3]);ax.set_aspect('equal');ax.ticklabel_format(style='plain',useOffset=False)
 ax.set_xlabel('Easting (m)');ax.set_ylabel('Northing (m)')
 if title:ax.set_title(title,loc='left',fontweight='bold',pad=12)
 ax.tick_params(labelsize=8)
 for s in ax.spines.values():s.set_color('#BBBBBB')
def box(ax,b,color=DOMAIN,ls='-',lw=1.5,**kw):
 return ax.add_patch(Rectangle((b[0],b[1]),b[2]-b[0],b[3]-b[1],fill=False,edgecolor=color,linestyle=ls,linewidth=lw,**kw))
def expanded(b,width):return [b[0]-width,b[1]-width,b[2]+width,b[3]+width]
def core_domain(ax):
 # Tint the buffer ring only; do not tint the reporting core.
 for x,y,w,h in [(DB[0],DB[1],DB[2]-DB[0],CB[1]-DB[1]),
                  (DB[0],CB[3],DB[2]-DB[0],DB[3]-CB[3]),
                  (DB[0],CB[1],CB[0]-DB[0],CB[3]-CB[1]),
                  (CB[2],CB[1],DB[2]-CB[2],CB[3]-CB[1])]:
  ax.add_patch(Rectangle((x,y),w,h,facecolor='#BDBDBD',alpha=.3,edgecolor='none'))
 box(ax,DB);box(ax,CB,CORE,'--',1.6)
def source_note(fig,text):
 fig.text(.06,.023,text,ha='left',va='bottom',fontsize=7,color='#555555',linespacing=1.45)
def save(fig,name,folder):
 dest=MAPS/folder;dest.mkdir(parents=True,exist_ok=True);preview=LOCAL/'previews';preview.mkdir(parents=True,exist_ok=True)
 fig.savefig(dest/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
 fig.savefig(dest/(name+'.svg'),metadata={'Date':None})
 fig.savefig(preview/(name+'.png'),dpi=300)
 plt.close(fig)

def clip_ring(ring, bounds=(112.5,21.5,115.0,23.7)):
 # Clip before projection: projecting a global mainland ring through HK's local
 # CRS can fold remote vertices back across the map and invert apparent land.
 polygon=[np.asarray(point,float) for point in ring]
 for axis,edge,sign in [(0,bounds[0],1),(0,bounds[2],-1),(1,bounds[1],1),(1,bounds[3],-1)]:
  output=[]
  if not polygon:return np.empty((0,2))
  a=polygon[-1];a_inside=sign*(a[axis]-edge)>=0
  for b in polygon:
   b_inside=sign*(b[axis]-edge)>=0
   if a_inside!=b_inside:
    fraction=(edge-a[axis])/(b[axis]-a[axis]);output.append(a+fraction*(b-a))
   if b_inside:output.append(b)
   a,a_inside=b,b_inside
  polygon=output
 return np.asarray(polygon)

def land_rings():
 path=LOCAL/'sources/ne_10m_land.zip';path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists():
  urllib.request.urlretrieve(LAND_URL,path)
 with zipfile.ZipFile(path) as archive:
  shapefile=archive.read(next(n for n in archive.namelist() if n.endswith('.shp')))
 # Read polygon rings using the public ESRI shapefile record layout (type 5).
 # A full GIS library is unnecessary for this single known polygon dataset.
 rings=[];offset=100
 while offset<len(shapefile):
  _,words=struct.unpack_from('>2i',shapefile,offset);record=shapefile[offset+8:offset+8+words*2];offset+=8+words*2
  if struct.unpack_from('<i',record)[0]!=5:continue
  west,south,east,north_=struct.unpack_from('<4d',record,4)
  if east<112.5 or west>115 or north_<21.5 or south>23.7:continue
  n_parts,n_points=struct.unpack_from('<2i',record,36);parts=struct.unpack_from('<'+str(n_parts)+'i',record,44)
  xy=np.frombuffer(record,dtype='<f8',count=2*n_points,offset=44+4*n_parts).reshape(-1,2)
  for start,end in zip(parts,[*parts[1:],n_points]):
   clipped=clip_ring(xy[start:end])
   if len(clipped)>=3:
    projected=np.column_stack(TO_GRID.transform(clipped[:,0],clipped[:,1]))
    rings.append(projected)
 (LOCAL/'sources/coastline_source.json').write_text(json.dumps({'source':'Natural Earth 1:10m land','version':'5.1.1','download_url':LAND_URL,'source_page':LAND_PAGE,'sha256':sha(path),'licence':'public domain','retrieved_HKT':datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(),'limitation':'Generalised coastline; not a cadastral or administrative boundary. Regional inset projected in EPSG:2326 for visual consistency.'},indent=2)+'\n')
 return rings

def coast(ax,rings):
 ax.set_facecolor(WATER)
 # Ring directions retain the shapefile's outer/hole winding in a compound path.
 paths=[PlotPath(np.r_[ring,ring[:1]], [PlotPath.MOVETO]+[PlotPath.LINETO]*(len(ring)-1)+[PlotPath.CLOSEPOLY]) for ring in rings]
 ax.add_patch(PathPatch(PlotPath.make_compound_path(*paths),facecolor=LAND,edgecolor='#B5B5B5',lw=.4))
def geo_bounds(w,s,e,n):
 x,y=TO_GRID.transform([w,e,w,e],[s,s,n,n]);return [min(x),min(y),max(x),max(y)]
def map_locator():
 rings=land_rings();fig,axes=plt.subplots(1,2,figsize=(12,7));fig.subplots_adjust(left=.07,right=.97,bottom=.17,top=.87,wspace=.22)
 fig.suptitle('M1 | Mong Kok in the Pearl River Delta',x=.06,ha='left',fontsize=17,fontweight='bold')
 regional=geo_bounds(112.95,21.95,114.65,23.25);hk=geo_bounds(113.85,22.15,114.4,22.58)
 for ax,b,title,length in zip(axes,[regional,hk],['Pearl River Delta context','Hong Kong coast and Mong Kok'],[20000,5000]):
  coast(ax,rings);frame(ax,b,title);north(ax);scale(ax,length)
 box(axes[0],hk,DOMAIN,'--',1);axes[0].text(hk[0],hk[3]+2000,'Hong Kong inset',fontsize=9)
 centre=((CB[0]+CB[2])/2,(CB[1]+CB[3])/2)
 axes[0].scatter(*centre,s=28,c=PALETTE['B_contrast'],edgecolor=CORE,zorder=5)
 axes[1].scatter(*centre,s=48,c=PALETTE['B_contrast'],edgecolor=CORE,zorder=5)
 axes[1].annotate('Mong Kok\nDSM-SVF study core',centre,xytext=(28,25),textcoords='offset points',arrowprops={'arrowstyle':'-','color':CORE},fontsize=10)
 for label,lon,lat in [('Kowloon',114.18,22.34),('Hong Kong Island',114.19,22.245)]:
  axes[1].text(*TO_GRID.transform(lon,lat),label,ha='center',fontsize=9,color='#666666')
 source_note(fig,'CRS: EPSG:2326 (HK 1980 Grid); regional projection used for context only.\nCoastline: Natural Earth 1:10m land v5.1.1 (public domain); no administrative boundary implied.\nStudy extent: project domain_spec.json; CEDD 2020 LiDAR study. '+LAND_PAGE)
 save(fig,'M1_locator','01_locator')

def native_hillshade():
 path=ROOT/'data/processed/pre_svf/dsm_0p5m.tif'
 with rasterio.Env(GDAL_PAM_ENABLED='NO'),rasterio.open(path) as src:
  assert src.crs.to_epsg()==2326;assert list(src.bounds)==DB;assert src.res==(.5,.5)
  z=src.read(1,masked=True).filled(np.nan).astype(float)
  assert np.isfinite(z).all()
 shade=LightSource(azdeg=315,altdeg=45).hillshade(z,vert_exag=1,dx=.5,dy=.5)
 return shade

def hill(ax,shade):
 ax.imshow(shade,extent=[DB[0],DB[2],DB[1],DB[3]],origin='upper',cmap='gray',vmin=0,vmax=1,alpha=.82,interpolation='nearest',zorder=0)
def map_site(shade):
 fig,ax=plt.subplots(figsize=(9,9));fig.subplots_adjust(left=.12,right=.94,bottom=.17,top=.89)
 hill(ax,shade);core_domain(ax)
 for width,style in [(120,':'),(180,'-.'),(240,'--')]:box(ax,expanded(CB,width),'#777777',style,.8)
 frame(ax,DB,'M2 | Common obstacle domain and reporting core');north(ax);scale(ax,200)
 ax.text((CB[0]+CB[2])/2,(CB[1]+CB[3])/2,'Reporting core\n501.5 x 499 m',ha='center',va='center',fontsize=12,color='white',bbox={'facecolor':'#333333','alpha':.75,'edgecolor':'none','pad':8})
 ax.legend(handles=[Line2D([],[],color=DOMAIN,label='990 x 990 m obstacle domain'),Line2D([],[],color=CORE,ls='--',label='Core: reporting area'),Line2D([],[],color='#777777',ls=':',label='Core expansions: 120 / 180 / 240 m')],loc='lower right',fontsize=8,framealpha=.95)
 source_note(fig,'CRS: EPSG:2326. CEDD 2020 0.5 m LiDAR DSM; hillshade: azimuth 315 deg, altitude 45 deg, no vertical exaggeration.\nBoundaries: configured analysis rectangles (not administrative boundaries); translucent buffer fill #BDBDBD, alpha 0.30.\nCore expansions orient the study site; convergence tests use point-centred windows, not these core-expanded rectangles.')
 save(fig,'M2_study_site','02_study_site')

def map_points(shade,points):
 fig,ax=plt.subplots(figsize=(12,9));fig.subplots_adjust(left=.08,right=.94,bottom=.18,top=.89)
 hill(ax,shade);box(ax,CB,CORE,'--',1.6)
 plotb=[CB[0]-160,CB[1]-65,CB[2]+160,CB[3]+65]
 frame(ax,plotb,'M3 | Thirty frozen A/B checkpoints');north(ax);scale(ax,100,y_fraction=.025)
 for category,colour in PALETTE.items():
  selected=[p for p in points if p['group']+'_'+p['class']==category]
  ax.scatter([p['x_2326'] for p in selected],[p['y_2326'] for p in selected],s=42,marker='^' if category.startswith('A') else 'o',c=colour,edgecolors='#333333',linewidths=.65,zorder=5,label=category+' (n=5)')
 # Two label rails avoid hiding nearby A/B pairs or inventing point displacement.
 ordered=sorted(points,key=lambda p:p['x_2326'])
 for side,selected in [('left',ordered[:15]),('right',ordered[15:])]:
  selected=sorted(selected,key=lambda p:-p['y_2326']);ys=np.linspace(CB[3]+5,CB[1]-5,len(selected))
  for p,yy in zip(selected,ys):
   left=side=='left';xx=CB[0]-16 if left else CB[2]+16
   category=p['group']+'_'+p['class'];colour=PALETTE[category]
   ax.annotate(p['point_id'],(p['x_2326'],p['y_2326']),xytext=(xx,yy),textcoords='data',ha='right' if left else 'left',va='center',fontsize=8,color=CORE,zorder=4,bbox={'facecolor':'white','alpha':.91,'edgecolor':colour,'linewidth':1,'pad':2},arrowprops={'arrowstyle':'-','color':colour,'lw':.8,'alpha':.9})
 fig.legend(handles=[Line2D([],[],marker='^' if k.startswith('A') else 'o',linestyle='',markerfacecolor=c,markeredgecolor=CORE,label=k+' (5)') for k,c in PALETTE.items()],loc='lower center',bbox_to_anchor=(.5,.10),ncol=6,fontsize=9,frameon=False)
 source_note(fig,'CRS: EPSG:2326. CEDD 2020 LiDAR DSM hillshade; dashed boundary = configured reporting core, not an administrative boundary.\nA = surface diagnostics (SVF not calculated); B = fixed footway receptors. All positions are unchanged and inside the core.\nPoint source: frozen checkpoint verification table; B coordinates cross-checked against observers_pre_svf.csv. Leader lines move labels only.')
 save(fig,'M3_checkpoints','03_checkpoints')

def convergence():
 data=read_csv(ROOT/'data/verification/svf_buffer_convergence.csv')
 buried={(d['point_id'],float(d['res_m'])):d['buried']=='True' for d in read_csv(ROOT/'data/verification/svf_points.csv') if d['scenario']=='F'}
 lookup={(d['point_id'],d['scenario'],float(d['res_m']),int(d['buffer_m'])):float(d['svf']) for d in data}
 output=[]
 for scenario in ['S','F']:
  for resolution in [5,30]:
   ids=sorted({d['point_id'] for d in data if d['scenario']==scenario and float(d['res_m'])==resolution and (scenario=='S' or not buried[(d['point_id'],resolution)])})
   for buffer in [120,180,240]:
    differences=[abs(lookup[p,scenario,resolution,buffer]-lookup[p,scenario,resolution,240]) for p in ids]
    output.append(dict(scenario=scenario,res_m=resolution,buffer_m=buffer,n=len(ids),max_abs_dsvf=max(differences) if ids else None))
 for row in output:
  if row['buffer_m']==180 and row['n']:assert row['max_abs_dsvf']<.01
 write_csv(LOCAL/'buffer_convergence_summary.csv',output)
 return output

def map_buffer(shade):
 summary=convergence();fig,axes=plt.subplots(1,2,figsize=(12,7));fig.subplots_adjust(left=.07,right=.97,bottom=.23,top=.86,wspace=.28)
 fig.suptitle('M4 | Why the obstacle domain extends beyond the core',x=.06,ha='left',fontsize=16,fontweight='bold')
 ax=axes[0];hill(ax,shade);core_domain(ax);frame(ax,expanded(DB,40),'Realised domain padding');north(ax);scale(ax,200)
 midx=(CB[0]+CB[2])/2;midy=(CB[1]+CB[3])/2
 for a,b,label,xy in [((DB[0],midy),(CB[0],midy),'W 240 m',((DB[0]+CB[0])/2,midy+25)),((CB[2],midy),(DB[2],midy),'E 248.5 m',((CB[2]+DB[2])/2,midy+25)),((midx,CB[3]),(midx,DB[3]),'N 240 m',(midx+25,(CB[3]+DB[3])/2)),((midx,DB[1]),(midx,CB[1]),'S 251 m',(midx+25,(CB[1]+DB[1])/2))]:
  ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'<->','color':'#333333','lw':1.2})
  ax.text(*xy,label,ha='center' if label[0] in 'WE' else 'left',va='center',fontsize=8,bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':2})
 ax.text(midx,midy,'Core\n501.5 x 499 m',ha='center',va='center',fontsize=11,bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':4})
 ax=axes[1];ax.set_facecolor(LAND)
 for scenario,resolution,colour,style in [('S',5,PALETTE['B_open'],'-'),('S',30,PALETTE['B_contrast'],'-'),('F',5,PALETTE['B_narrow'],'--')]:
  selected=[d for d in summary if d['scenario']==scenario and d['res_m']==resolution];ax.plot([d['buffer_m'] for d in selected],[d['max_abs_dsvf'] for d in selected],marker='o',color=colour,ls=style,lw=1.8,label=f'{scenario}, {resolution} m (n={selected[0]["n"]})')
 ax.axhline(.01,color=CORE,ls=':',lw=1.1,label='Acceptance threshold: 0.01')
 ax.set_title('Point-window buffer convergence',loc='left',fontweight='bold',pad=12);ax.set_xticks([120,180,240]);ax.set_xlabel('Requested point-window half-width (m)');ax.set_ylabel('Maximum |SVF(buffer) - SVF(240 m)|')
 ax.grid(axis='y',color='#DDDDDD');ax.legend(loc='upper right',fontsize=8)
 top=max(d['max_abs_dsvf'] or 0 for d in summary);ax.set_ylim(-.002,max(.025,top*1.35));ax.text(.05,.05,'F, 30 m: undefined (n=0; all buried)\n180 -> 240 m: all valid differences < 0.01',transform=ax.transAxes,fontsize=9,va='bottom',bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':5})
 source_note(fig,'CRS: EPSG:2326. Left: CEDD 2020 LiDAR DSM hillshade; configured core/domain boundaries (no administrative boundary).\n240 m requested padding; east/south enlarged when domain width and height are rounded to 30 m multiples.\nRight: executed svf_buffer_convergence.csv; valid F only, target-resolution buried records excluded. Windows snap outwards to each grid.\nCore padding and point-window buffers are distinct geometries; passing this test supports this sample/domain, not universal convergence.')
 save(fig,'M4_buffer_rationale','04_buffer_rationale')
 return summary

def chips(points):
 dest=LOCAL/'dsm_chips';dest.mkdir(parents=True,exist_ok=True)
 with rasterio.Env(GDAL_PAM_ENABLED='NO'),rasterio.open(ROOT/'data/processed/pre_svf/dsm_0p5m.tif') as src:
  for p in points:
   x,y=p['x_2326'],p['y_2326'];bounds=[x-30,y-30,x+30,y+30]
   # Display-only nearest-neighbour extraction on a 60 m frame; no analysis raster is written.
   z=src.read(1,window=from_bounds(*bounds,transform=src.transform),out_shape=(120,120),resampling=Resampling.nearest,masked=True).filled(np.nan)
   assert z.shape==(120,120) and np.isfinite(z).all()
   hs=LightSource(azdeg=315,altdeg=45).hillshade(z,vert_exag=1,dx=.5,dy=.5)
   fig=plt.figure(figsize=(4,3),dpi=300);ax=fig.add_axes([.01,.02,.98,.96]);ax.imshow(hs,origin='upper',extent=[-30,30,-30,30],cmap='gray',vmin=0,vmax=1,interpolation='nearest')
   c=PALETTE[p['group']+'_'+p['class']];ax.scatter(0,0,c=c,s=55,edgecolors=CORE,lw=.9,zorder=3,marker='^' if p['group']=='A' else 'o')
   ax.plot([-25,-15],[-25,-25],color='white',lw=3);ax.text(-20,-23,'10 m',color='white',ha='center',fontsize=8,bbox={'facecolor':CORE,'alpha':.6,'edgecolor':'none','pad':1})
   ax.annotate('N',xy=(24,25),xytext=(24,13),ha='center',color=CORE,fontsize=8,arrowprops={'arrowstyle':'-|>','color':CORE})
   ax.axis('off');fig.savefig(dest/(p['point_id']+'.png'),dpi=300);plt.close(fig)
   assert Image.open(dest/(p['point_id']+'.png')).size==(1200,900)

def wrap(c,text,x,y,width,font='Helvetica',size=8,leading=11,colour='#333333'):
 c.setFillColor(colour);c.setFont(font,size)
 for line in simpleSplit(text,font,size,width):c.drawString(x,y,line);y-=leading
 return y

def atlas(points):
 logs={d['point_id']:d for d in read_csv(LOCAL/'capture_log.csv')}
 svf=read_csv(ROOT/'data/verification/svf_points.csv');native={(d['point_id'],d['scenario']):float(d['svf']) for d in svf if float(d['res_m'])==.5}
 buried={(d['point_id'],float(d['res_m'])):d['buried']=='True' for d in svf if d['scenario']=='F'}
 folder=LOCAL/'atlas';folder.mkdir(parents=True,exist_ok=True);combined=PdfWriter();atlas_members={}
 W,H=landscape(A4);margin=24;gap=10;cw=(W-2*margin-4*gap)/5;photo_h=cw*.75
 for category,colour in PALETTE.items():
  selected=sorted([p for p in points if p['group']+'_'+p['class']==category],key=lambda p:p['point_id']);assert len(selected)==5
  path=folder/(category+'_contact_sheet.pdf');c=canvas.Canvas(str(path),pagesize=(W,H),pageCompression=1)
  c.setTitle('Mong Kok checkpoint atlas | '+category);c.setFillColor(CORE);c.setFont('Helvetica-Bold',19);c.drawString(margin,H-35,category+' | checkpoint photo atlas')
  wrap(c,'CEDD 2020 DSM-SVF pilot | Existing imagery reused; sidebar removed; original Google/provider attribution retained.',margin,H-53,W-2*margin,size=9)
  for i,p in enumerate(selected):
   pid=p['point_id'];d=logs[pid];x=margin+i*(cw+gap);y=H-83
   c.setFillColor(colour);c.rect(x,y-23,cw,23,fill=1,stroke=0);c.setFillColor(CORE);c.setFont('Helvetica-Bold',10);c.drawString(x+6,y-15,pid)
   y-=31
   for label,imagepath in [('Satellite context' if p['group']=='A' else 'Street View context',ROOT/d['crop_file']),('Native DSM hillshade | 60 x 60 m',LOCAL/'dsm_chips'/f'{pid}.png')]:
    c.setFont('Helvetica',7.4);c.setFillColor(CORE);c.drawString(x,y-3,label);y-=photo_h+9
    c.setStrokeColor('#BBBBBB');c.rect(x-0.5,y-0.5,cw+1,photo_h+1,fill=0,stroke=1)
    c.drawImage(ImageReader(str(imagepath)),x,y,width=cw,height=photo_h,mask='auto');y-=12
   y=wrap(c,'Class: '+category,x,y,cw,size=8)
   if p['group']=='B':
    y=wrap(c,f'SVF 0.5 m: S {native[pid,"S"]:.3f}; F {native[pid,"F"]:.3f}',x,y,cw,size=8)
    flags=' / '.join('yes' if buried[pid,res] else 'no' for res in [1,5,30])
    y=wrap(c,'Buried at 1 / 5 / 30 m: '+flags,x,y,cw,size=8)
   else:
    y=wrap(c,'SVF: not calculated (A diagnostics).',x,y,cw,size=8)
    y=wrap(c,'Burial: not applicable to A points.',x,y,cw,size=8)
   y=wrap(c,'Image date: '+d['streetview_image_date'],x,y-3,cw,size=8)
   y=wrap(c,'Position: '+f'{p["lat"]:.6f}, {p["lon"]:.6f}',x,y,cw,size=7)
   if d['date_2019_2021']=='no':y=wrap(c,'Date mismatch: outside 2019-2021.',x,y-2,cw,size=7,colour='#8A4E45')
   if p['group']=='B':
    y=wrap(c,d['position_note']+'. Historical heading/pitch unknown; no verified +60 deg sky view.',x,y-2,cw,size=7)
   else:y=wrap(c,'Desktop label: '+d['verification_decision'],x,y-2,cw,size=7)
   assert y>56,(pid,y)
  c.setStrokeColor('#BBBBBB');c.line(margin,45,W-margin,45)
  wrap(c,'EPSG:2326 / WGS84. Imagery: Google Maps and credited providers; dates shown above are imagery dates, not screenshot dates. DSM: CEDD 2020 LiDAR.',margin,33,W-2*margin,size=7,leading=9)
  wrap(c,'Not field or fisheye validation. Footway classes and native SVF do not establish exact panorama/receptor correspondence. Reference DSM is not ground truth.',margin,23,W-2*margin,size=7,leading=9)
  c.showPage();c.save();reader=PdfReader(str(path));assert len(reader.pages)==1;combined.append(reader)
  atlas_members[category]=[p['point_id'] for p in selected]
 combined.write(str(folder/'Mong_Kok_checkpoint_atlas.pdf'))
 assert len(PdfReader(str(folder/'Mong_Kok_checkpoint_atlas.pdf')).pages)==6
 assert len({pid for ids in atlas_members.values() for pid in ids})==30
 (LOCAL/'atlas/atlas_membership.json').write_text(json.dumps(atlas_members,indent=2)+'\n')
 return atlas_members

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--maps-only',action='store_true');parser.add_argument('--atlas-only',action='store_true');args=parser.parse_args()
 LOCAL.mkdir(exist_ok=True)
 if args.atlas_only:
  points=read_csv(LOCAL/'points_wgs84.csv')
  for p in points:
   for k in ['lat','lon','x_2326','y_2326']:p[k]=float(p[k])
  members=atlas(points);print(json.dumps(members,indent=2));return
 inputs=[ROOT/'config/domain_spec.json',ROOT/'data/verification/checkpoints_verification.csv',ROOT/'data/verification/observers_pre_svf.csv',ROOT/'data/verification/svf_points.csv',ROOT/'data/verification/svf_buffer_convergence.csv',ROOT/'notebooks/01_dem_resample_compare.ipynb',ROOT/'data/processed/pre_svf/dsm_0p5m.tif']
 hashes={str(p.relative_to(ROOT)):sha(p) for p in inputs}
 points=checkpoint_data();shade=native_hillshade();map_locator();map_site(shade);map_points(shade,points);summary=map_buffer(shade);chips(points)
 assert all(sha(ROOT/n)==h for n,h in hashes.items())
 qa={'point_count':len(points),'points_inside_core':30,'max_roundtrip_error_m':max(p['roundtrip_error_m'] for p in points),'input_sha256':hashes,'input_hashes_unchanged':True,'palette':PALETTE,'source_note':'Natural Earth v5.1.1 land (M1); CEDD 2020 DSM (M2-M4); analysis rectangles from domain_spec.json','convergence':summary,'chip_display_method':'120x120 nearest-neighbour display sample on exact 60x60m frame; no raster output','maps':[str(p.relative_to(ROOT)) for p in sorted(MAPS.rglob('*.pdf'))]}
 (LOCAL/'context_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
 print(json.dumps({k:v for k,v in qa.items() if k not in ['input_sha256','convergence']},indent=2))
 if not args.maps_only:atlas(points)
if __name__=='__main__':main()
