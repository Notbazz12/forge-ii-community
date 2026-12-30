# SPDX-License-Identifier: GPL-3.0-or-later
import sys,json,hashlib
from pathlib import Path
for line in Path('SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ')
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
data=json.loads((Path(sys.argv[1])/'result.json').read_text(encoding='utf8'))
assert data['ok']
for check in [data['blend_check'],*data['reimport_all_lods'].values()]:
    print(check)
    assert check['objects']==check['objects_with_uv']>0 and check['materials']
    assert check['tris']>0 and check['nm_welded']==check['deg']==0
assert data['blend_check']['tris']==data['reimport_lod0']['tris']
