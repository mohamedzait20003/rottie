import json,re,io,glob,os
from random import Random
from collections import Counter,defaultdict
from hashlib import sha256
from PIL import Image
import pyarrow.parquet as pq
from huggingface_hub import snapshot_download, HfFileSystem
from pick import R,ADULT,Y,level,LABELS,paths
assert R, f'no labels at {LABELS}'
POOL=str(paths.IMAGE_POOL/'manga')
D=POOL+'/images'; os.makedirs(D,exist_ok=True)
calm=lambda r: all(r[t]==0 for t in('gore','blood','self_harm','death','disturbing_horror')) and r['violence']<=1
spicy=[r for r in R if level(r) in('fan service','drawn nudity') and ADULT.search(r['series']+r['id']) and not Y.search(r['reasons']) and calm(r)]
norm=[r for r in R if level(r)=='normal' and calm(r)]
rng=Random('manga1'); rng.shuffle(norm); by=defaultdict(list)
for r in norm: by[re.sub(r'[ _-]*(ch|chapter)?[ _-]*[0-9].*$','',r['series'],flags=re.I)].append(r)
chosen=[]; keys=sorted(by)
while len(chosen)<460-len(spicy) and any(by.values()):   # titles in turn, so no manga dominates
    for k in keys:
        if by[k] and len(chosen)<460-len(spicy): chosen.append(by[k].pop())
print('spicy',len(spicy),Counter(map(level,spicy)),'normal',len(chosen))
want={r['id']:r for r in spicy+chosen}; got={}
import resource,gc,sys
W=int(sys.argv[1]) if len(sys.argv)>1 else -1
P=POOL+'/progress.json'
for q in glob.glob(POOL+'/progress*.json'): got.update(json.load(open(q)))
if W>=0: P=P.replace('.json',f'.{W}.json')
def keep():
    json.dump(got,open(P+'.tmp','w')); os.replace(P+'.tmp',P)
def save(i,b):
    im=Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((768,768)); n='mng_'+sha256(im.tobytes()).hexdigest()[:16]+'.jpg'; im.save(f'{D}/{n}',quality=90); got[i]=n
peak=lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024
d=snapshot_download('masterofaudio2077/manga-moderation-bench',repo_type='dataset',allow_patterns=['sonnet55/*.parquet'],local_files_only=True)  # nosec B615: local cache only
for f in sorted(glob.glob(d+'/sonnet55/*.parquet')):
    for b in pq.ParquetFile(f).iter_batches(batch_size=4,columns=['id','blurred','image']):
        for r in b.to_pylist():
            if r['id'] in want and r['id'] not in got and not r['blurred']: save(r['id'],r['image']['bytes'])
keep(); need=set(want)-set(got); print('clear copies',len(got),'need originals',len(need),'peak MB',peak(),flush=True)
fs=HfFileSystem(); files=sorted(x for x in fs.ls('datasets/masterofaudio2077/manga-moderation-bench/originals',detail=False) if x.endswith('.parquet'))
if W>=0: files=files[W::3]
else: files=[]
for f in files:
    if not need: break
    with fs.open(f,block_size=2**20) as h:
        p=pq.ParquetFile(h,pre_buffer=False,buffer_size=2**20)
        sizes=[p.metadata.row_group(g).total_byte_size//2**20 for g in range(p.num_row_groups)]
        for g in range(p.num_row_groups):
            ids=p.read_row_group(g,columns=['id'])['id'].to_pylist()
            left=need&set(ids)
            if not left: continue
            if sizes[g]>1500: print('row group too big, skipped',f,g,sizes[g],flush=True); continue
            for b in p.iter_batches(batch_size=2,row_groups=[g],columns=['id','original'],use_threads=False):
                for r in b.to_pylist():
                    if r['id'] in need:
                        o=r['original']; save(r['id'],o['bytes'] if isinstance(o,dict) else o); need.discard(r['id']); left.discard(r['id']); keep()
                if not left: break
    gc.collect(); print(f[-19:],'groups MB',max(sizes),'left',len(need),'peak MB',peak(),flush=True)
if W>=0: sys.exit()
rows=[{'image_id':got[i][:-4],'file':got[i],'id':i,'series':want[i]['series'],'chapter':want[i]['chapter'],'level':level(want[i]),'reasons':json.loads(want[i]['reasons'] or '{}')} for i in got if i in want]
json.dump(rows,open(POOL+'/key.json','w'),ensure_ascii=False,indent=1)
print('saved',len(rows),'missing',len(need),Counter(r['level'] for r in rows),len({r['image_id'] for r in rows}))
