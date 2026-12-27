"""직업별 원본 GLB를 변경하지 않고 파일 직접 열기용 묶음과 통계를 만든다."""
import base64
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'assets/characters'
MODELS = {'warrior': 'warrior/warrior_motion.glb', 'warriorV1': 'warrior/warrior_animated.glb', 'sniper': 'sniper/sniper_motion.glb', 'mage': 'mage/mage_motion.glb'}


def bundle():
    data, stats = {}, {}
    for role, filename in MODELS.items():
        raw = (ROOT / filename).read_bytes()
        magic, version, total = struct.unpack_from('<III', raw)
        if magic != 0x46546C67 or version != 2 or total != len(raw):
            raise ValueError(f'{filename}: 유효한 GLB 2.0 파일이 필요해요.')
        size = struct.unpack_from('<I', raw, 12)[0]
        doc = json.loads(raw[20:20+size])
        triangles = sum(doc['accessors'][p['indices'] if 'indices' in p else p['attributes']['POSITION']]['count']//3
                        for m in doc['meshes'] for p in m['primitives'])
        stats[role] = dict(file=filename, triangles=triangles, meshes=len(doc['meshes']),
                           materials=len(doc['materials']), nodes=len(doc['nodes']),
                           animations=[a['name'] for a in doc.get('animations', [])],
                           skins=len(doc.get('skins', [])), joints=sum(len(s['joints']) for s in doc.get('skins', [])),
                           sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        data[role] = base64.b64encode(raw).decode()
    (ROOT/'models.js').write_text('// 직업별 원본 GLB의 바이너리 묶음. tools/characters/bundle_models.py로 갱신한다.\n'
                                + 'window.CharacterGLB = '+json.dumps(data,separators=(',',':'))+';\n'
                                + 'window.CharacterModelStats = '+json.dumps(stats,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    (ROOT/'manifest.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(stats,ensure_ascii=False))


if __name__ == '__main__':
    bundle()
