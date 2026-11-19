#!/usr/bin/env python3
"""Reuse frozen desktop screenshots; crop sidebar without altering scene content.

Default: project .venv/bin/python scripts/capture_streetview.py --reuse
Optional: --capture-missing uses Playwright/Chrome for genuinely missing views.
Existing screenshots are never edited. The actual historical panorama orientation
is unknown unless recorded at capture; requested future headings are separate.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, re, shutil, subprocess, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT/'materials_local'
MONTHS = {m:i+1 for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
DATE = re.compile(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*(20\d{2})')
# Selected nearest-to-2020 views, checked against their visible Image capture line.
SELECTED = {
 'B_open_01':'B_open_01_google_street_2.png',
 'B_open_02':'B_open_02_google_street_4.png',
 'B_open_03':'B_open_03_google_street_3.png',
 'B_open_04':'B_open_04_google_street_1.png',
 'B_open_05':'B_open_05_google_street_1.png',
 'B_narrow_01':'B_narrow_01_google_street_1.png',
 'B_narrow_02':'B_narrow_02_google_street_2.png',
 'B_narrow_03':'B_narrow_03_google_street_1.png',
 'B_narrow_04':'B_narrow_04_google_street_1.png',
 'B_narrow_05':'B_narrow_05_google_street_2.png',
 'B_contrast_01':'B_contrast_01_google_street_1.png',
 'B_contrast_02':'B_contrast_02_google_street_1.png',
 'B_contrast_03':'B_contrast_03_google_3.png',
 'B_contrast_04':'B_contrast_04_google_street_2.png',
 'B_contrast_05':'B_contrast_05_google_street_1.png',
}
# Capture layout, not geographical selection: left sidebar and timeline geometry.
SIDEBAR = {'B_open_01':432,'B_contrast_03':432}
TIMELINE = {'B_open_01','B_open_02','B_open_03','B_narrow_02','B_narrow_05','B_contrast_03','B_contrast_04'}
# Visible bottom status line checked independently from thumbnail dates.
VISIBLE_DATES = dict(zip(SELECTED, ['Dec 2020','Dec 2020','Oct 2019','Sep 2014','Dec 2018',
 'Jan 2018','Dec 2020','Dec 2019','Apr 2016','Dec 2021','Dec 2025','Aug 2016','Dec 2020','Nov 2020','Mar 2024']))

def sha(path):
 return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def rows(path):
 with Path(path).open(newline='',encoding='utf-8') as h:return list(csv.DictReader(h))

def write_csv(path, records):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='',encoding='utf-8') as h:
  w=csv.DictWriter(h,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)

def crop_preserving_attribution(src,dst,point_id,is_a):
 """Image viewport + original footer strip; letterbox to 1200x900, no retouching."""
 image=Image.open(src).convert('RGB'); assert image.size==(1280,720),image.size
 left=512 if is_a else (SIDEBAR[point_id]+24 if point_id in SIDEBAR else 0)
 bottom=580 if point_id in TIMELINE and not is_a else 704
 # Preserve the real attribution pixels, even when a timeline separates them.
 photo=image.crop((left,0,1280,bottom)); credit=image.crop((left,704,1280,720))
 stack=Image.new('RGB',(photo.width,photo.height+credit.height),'#F2F2F2')
 stack.paste(photo,(0,0));stack.paste(credit,(0,photo.height))
 framed=ImageOps.pad(stack,(1200,900),method=Image.Resampling.LANCZOS,color='#F2F2F2')
 dst.parent.mkdir(parents=True,exist_ok=True);framed.save(dst)
 assert Image.open(dst).size==(1200,900)
 return json.dumps({'photo':[left,0,1280,bottom],'attribution':[left,704,1280,720],
                    'output':[1200,900],'method':'viewport crop; original footer retained; proportional letterbox'})

def audit_existing(ocr):
 for point,name in SELECTED.items():
  entries=ocr[name]
  footer=' '.join(e['text'] for e in entries if e.get('y',1)<.025)
  match=DATE.search(footer)
  assert match, (name,'No visible footer date recognised')
  assert f'{match[1]} {match[2]}'==VISIBLE_DATES[point],(name,footer)
  assert any('Google' in e['text'] for e in entries),(name,'No Google attribution recognised')

# A user may supply a cached local OCR receipt. This never supplies image pixels.
def run_ocr(source,output):
 swift=r'''import Foundation
import Vision
let folder=URL(fileURLWithPath:CommandLine.arguments[1]);var out:[String:Any]=[:]
for url in try FileManager.default.contentsOfDirectory(at:folder,includingPropertiesForKeys:nil).filter({$0.pathExtension=="png"}) {
 let req=VNRecognizeTextRequest();req.recognitionLevel = .accurate;req.usesLanguageCorrection=false;req.recognitionLanguages=["en-US"]
 try VNImageRequestHandler(url:url,options:[:]).perform([req])
 out[url.lastPathComponent]=(req.results ?? []).compactMap{r -> [String:Any]? in guard let t=r.topCandidates(1).first else{return nil};return ["text":t.string,"confidence":t.confidence,"x":r.boundingBox.minX,"y":r.boundingBox.minY,"w":r.boundingBox.width,"h":r.boundingBox.height]}
}
try JSONSerialization.data(withJSONObject:out,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:CommandLine.arguments[2]))
'''
 with tempfile.TemporaryDirectory(prefix='context-ocr-') as tmp:
  script=Path(tmp)/'ocr.swift';script.write_text(swift)
  subprocess.run(['swift','-module-cache-path',tmp+'/modules',str(script),str(source),str(output)],check=True)

def reuse(ocr_path=None):
 source=ROOT/'data/verification/screenshots'
 points=rows(LOCAL/'points_wgs84.csv'); verification={d['point_id']:d for d in rows(ROOT/'data/verification/checkpoints_verification.csv')}
 receipt=LOCAL/'provenance/existing_screenshot_ocr.json';receipt.parent.mkdir(parents=True,exist_ok=True)
 if ocr_path:shutil.copyfile(ocr_path,receipt)
 if not receipt.exists():run_ocr(source,receipt)
 ocr=json.loads(receipt.read_text());audit_existing(ocr)
 log=[];manifest={};prepared=datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(timespec='seconds')
 for p in points:
  pid=p['point_id']; is_a=p['group']=='A';v=verification[pid];category=p['group']+'_'+p['class']
  name=pid+'_google_aerial_1.png' if is_a else SELECTED[pid]
  folder=LOCAL/('satellite' if is_a else 'streetview')/category/pid
  folder.mkdir(parents=True,exist_ok=True)
  # Keep all available original views in the point's raw folder, not just the chosen date.
  raw=folder/'raw';raw.mkdir(exist_ok=True)
  for old in sorted(source.glob(pid+'_*.png')):
   if is_a and 'aerial' not in old.name:continue
   if not is_a and 'aerial' in old.name:continue
   shutil.copyfile(old,raw/old.name);manifest[str(old.relative_to(ROOT))]=sha(old)
  src=source/name;dst=folder/'crop_1200x900.png'
  crop=crop_preserving_attribution(src,dst,pid,is_a)
  texts=ocr[name]
  assert any('Google' in t['text'] for t in texts),name
  if is_a:
   date='date not shown';url=v['source_aerial_url'];kind='satellite'
  else:
   date=VISIBLE_DATES[pid];url=v['source_streetlevel_url'];kind='streetview'
  # The historical per-point URL is not falsely presented as this exact panorama.
  url_note='recorded point source URL; historical frame-to-URL mapping not preserved' if not is_a else 'recorded aerial source URL'
  log.append(dict(point_id=pid,**{'class':category},lat=p['lat'],lon=p['lon'],heading='unknown',pitch='unknown',
    url=url,streetview_image_date=date,capture_time='unknown (legacy screenshot)',source_verification_datetime=v['check_datetime_HKT'],prepared_time=prepared,
    raw_file=str((raw/name).relative_to(ROOT)),crop_file=str(dst.relative_to(ROOT)),image_kind=kind,
    capture_mode='reused frozen screenshot; no new web capture',requested_heading=p.get('proposed_heading_deg',''),
    requested_pitch='0 and +60 not captured',fov='unknown',crop_spec=crop,attribution='original visible Google/provider attribution preserved',
    date_2019_2021=('not applicable' if is_a else ('yes' if 2019<=int(DATE.search(date)[2])<=2021 else 'no')),
    sky_view_status='not available as a verified +60-degree view' if not is_a else 'not applicable',
    url_note=url_note,position_note=('Covered market context; not exact-point evidence' if pid=='B_open_04' else 'Indoor restaurant context; not exact-point evidence' if pid=='B_narrow_03' else 'Nearby contextual panorama; exact camera-to-receptor match not established') if not is_a else 'Frozen aerial red pin',
    verification_decision=v['final_decision'],source_sha256=sha(src),image_status='loaded existing image; visually reviewed'))
 write_csv(LOCAL/'capture_log.csv',log)
 (LOCAL/'provenance/reused_screenshot_hashes.json').write_text(json.dumps(manifest,indent=2)+'\n')
 assert all(sha(ROOT/n)==h for n,h in manifest.items())
 print(json.dumps({'points':len(log),'streetview':sum(d['image_kind']=='streetview' for d in log),
 'satellite':sum(d['image_kind']=='satellite' for d in log),'outside_2019_2021':[d['point_id'] for d in log if d['date_2019_2021']=='no'],
 'sky_views_missing':[d['point_id'] for d in log if d['image_kind']=='streetview']},indent=2))
 return log

def capture_missing():
 """Opt-in browser acquisition; failures remain failures, never substitute a blank image.

Requires node + Playwright in NODE_PATH and Chrome. The normal reuse workflow
never invokes a browser or refreshes any frozen evidence. A new capture cannot
recover a historical panorama simply from a point-level Maps URL.
 """
 import os
 from urllib.parse import urlencode
 jobs=[]
 for p in rows(LOCAL/'points_wgs84.csv'):
  if p['group']!='B':continue
  for pitch in [0,60]:
   url='https://www.google.com/maps/@?'+urlencode({'api':1,'map_action':'pano','viewpoint':p['lat']+','+p['lon'],
      'heading':p['proposed_heading_deg'],'pitch':pitch,'fov':90})
   output=LOCAL/'streetview'/('B_'+p['class'])/p['point_id']/f'new_pitch_{pitch}.png'
   jobs.append({'point_id':p['point_id'],'url':url,'path':str(output),'pitch':pitch})
 browser_js=r'''const fs=require('fs');const {chromium}=require('playwright');
(async()=>{const jobs=JSON.parse(fs.readFileSync(process.argv[2]));const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
const context=await browser.newContext({viewport:{width:1200,height:900},deviceScaleFactor:1,locale:'en-GB'});let out=[];
for(const job of jobs){let page=await context.newPage();try{await page.goto(job.url,{waitUntil:'domcontentloaded',timeout:60000});const reject=page.getByRole('button',{name:'Reject all',exact:true});if(await reject.count()){await reject.click();await page.waitForLoadState('domcontentloaded');}await page.waitForTimeout(12000);let text=await page.locator('body').innerText();if(/Before you continue|cannot load|not available/i.test(text)||!text.match(/Image capture:/i))throw Error('Loaded imagery/date not established');let imageDate=text.match(/Image capture:\s*([^\n]+)/i)[1];await page.screenshot({path:job.path});out.push({...job,status:'needs visual review and sidebar/attribution crop',image_date:imageDate,url_loaded:page.url(),captured:new Date().toISOString()});}catch(e){out.push({...job,status:'failed',reason:String(e)});}await page.close();}
await browser.close();fs.writeFileSync(process.argv[3],JSON.stringify(out,null,2));})();'''
 with tempfile.TemporaryDirectory(prefix='context-capture-') as tmp:
  js=Path(tmp)/'capture.cjs';js.write_text(browser_js);jobfile=Path(tmp)/'jobs.json';jobfile.write_text(json.dumps(jobs))
  subprocess.run([os.environ.get('NODE_BINARY','node'),str(js),str(jobfile),str(LOCAL/'provenance/new_capture_attempts.json')],check=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reuse',action='store_true');parser.add_argument('--ocr-json',type=Path);parser.add_argument('--capture-missing',action='store_true');args=parser.parse_args()
 if args.capture_missing:capture_missing()
 else:reuse(args.ocr_json)
