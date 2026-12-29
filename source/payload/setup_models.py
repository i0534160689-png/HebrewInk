"""Download pinned local model files once; verify every file before use."""
import hashlib,json,os,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def valid(p,item):
    return p.is_file() and p.stat().st_size==item['bytes'] and digest(p)==item['sha256']
for item in json.loads((ROOT/'models.json').read_text(encoding='utf-8')):
    dest=ROOT/'engine'/item['path']; dest.parent.mkdir(parents=True,exist_ok=True)
    if valid(dest,item):continue
    part=dest.with_name(dest.name+'.part')
    for attempt in range(3):
        try:
            print('Downloading',item['path'],f"({item['bytes']/1024/1024:.1f} MB)",flush=True)
            with urllib.request.urlopen(item['url'],timeout=120) as response,part.open('wb') as out:
                total=0; next_report=64*1024*1024
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    out.write(chunk); total+=len(chunk)
                    if total>=next_report:
                        print(f'{total/1024/1024:.0f} MB / {item["bytes"]/1024/1024:.0f} MB',flush=True); next_report+=64*1024*1024
            if not valid(part,item):raise RuntimeError('SHA256/size mismatch')
            os.replace(part,dest);break
        except Exception as e:
            part.unlink(missing_ok=True)
            if attempt==2:raise
            print('Retry:',e,flush=True);time.sleep(3)
print('Models verified.',flush=True)
