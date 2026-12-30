from pathlib import Path
import json,hashlib,struct,sys
def verify(folder):
    d=json.loads((folder/'result.json').read_text(encoding='utf8'))
    for row in [d['blend_check'],*d['reimport_all_lods'].values()]:
        assert row['objects']==row['objects_with_uv']>0 and row['materials']
        assert row['deg']==row['nm_welded']==0,row
    for row in d['reimport_all_lods'].values():
        raw=(folder/row['file']).read_bytes()
        g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
        assert all('bufferView' in i for i in g['images'])
        for m in g['materials']:
            p=m['pbrMetallicRoughness']
            assert 'baseColorTexture' in p and 'normalTexture' in m and 'metallicRoughnessTexture' in p and 'occlusionTexture' in m,m['name']
    assert d['blend_check']['tris']==d['reimport_lod0']['tris']
    print(d['family'],[l['tris'] for l in d['reimport_all_lods'].values()])
if __name__=='__main__':
    for dirname in sys.argv[1:]:verify(Path(dirname))
