"""Apply complete, verified folder artwork only. Never edit catalog queries."""
import json, hashlib
from pathlib import Path
from PIL import Image
p=Path('config/collections-v2.json')
hubs=json.loads(p.read_text())
records=json.loads(Path('docs/folder-backdrops/manifest.json').read_text())
folders=[f for h in hubs for f in h['folders']]
assert len(folders)==len(records)==len({v['sha256'] for v in records.values()})
for f in folders:
    key=f['id']
    file=Path('covers/folder-heroes')/(key+'.webp')
    assert hashlib.sha256(file.read_bytes()).hexdigest()==records[key]['sha256']
    with Image.open(file) as im:
        assert im.size==(1920,1080) and im.format=='WEBP'
        im.verify()
    f['heroBackdropUrl']='https://raw.githubusercontent.com/jssantogit/my-nuvio-settings/collections-v2-spotlight-covers/covers/folder-heroes/'+file.name
p.write_text(json.dumps(hubs,ensure_ascii=False,indent=2)+'\n')
