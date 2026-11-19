"""Reusable, fingerprinted UMEP surface-map cache."""
from pathlib import Path
import hashlib,json,math,time
import numpy as np


def point_window(array, origin, resolution, x, y, buffer):
    x0,y0=origin
    col0=math.floor((x-buffer-x0)/resolution)
    col1=math.ceil((x+buffer-x0)/resolution)
    row0=math.floor((y0-y-buffer)/resolution)
    row1=math.ceil((y0-y+buffer)/resolution)
    assert 0<=col0<col1<=array.shape[1] and 0<=row0<row1<=array.shape[0]
    row=math.floor((y0-y)/resolution)-row0
    col=math.floor((x-x0)/resolution)-col0
    return array[row0:row1,col0:col1],row,col,{
        'row0':row0,'row1':row1,'col0':col0,'col1':col1,
        'bounds':[x0+col0*resolution,y0-row1*resolution,x0+col1*resolution,y0-row0*resolution]}


def cached_surface(core,array,resolution,directory,label):
    directory=Path(directory);directory.mkdir(exist_ok=True)
    fingerprint=hashlib.sha256(np.ascontiguousarray(array).tobytes()+json.dumps(
        {'res':resolution,'files':core.provenance['files'],'function_hashes':core.provenance['function_hashes'],
         'settings':'153/no separate vegetation/no walls/nonnegative datum',
         'loader_sha256':hashlib.sha256(Path(__import__(core.__module__,fromlist=['x']).__file__).read_bytes()).hexdigest()}
        ,sort_keys=True).encode()).hexdigest()
    data=directory/(label+'.npy');record=directory/(label+'.json')
    if data.exists() and record.exists():
        meta=json.loads(record.read_text())
        if meta['fingerprint']==fingerprint:
            a=np.load(data,mmap_mode='r')
            assert hashlib.sha256(data.read_bytes()).hexdigest()==meta['output_sha256']
            return a,meta
    start=time.perf_counter();last=[-10]
    def progress(value):
        if value>=last[0]+20:
            print(label, str(value)+'%',flush=True);last[0]=value
    print('START',label,'shape',array.shape,'res',resolution,flush=True)
    result=core.run(array,resolution,progress)
    seconds=time.perf_counter()-start
    np.save(data,result)
    meta={'label':label,'fingerprint':fingerprint,'resolution':resolution,'shape':list(array.shape),
          'seconds':seconds,'output_sha256':hashlib.sha256(data.read_bytes()).hexdigest()}
    record.write_text(json.dumps(meta,indent=2)+'\n')
    print('DONE',label,'seconds',round(seconds,3),flush=True)
    return result,meta
