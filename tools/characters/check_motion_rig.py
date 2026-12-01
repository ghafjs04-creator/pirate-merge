"""편집 원본을 다시 열어 루프, 장비 고정, 표본 간섭과 보행 접지 오차를 검사한다."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[2]
bpy.ops.wm.open_mainfile(filepath=str(root/'assets/characters/warrior/source/warrior_motion.blend'),load_ui=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
meshes=[o for o in scene.objects if o.type=='MESH']
blade=next(o for o in meshes if '대검' in o.name)
panel=next(o for o in meshes if '방패판' in o.name)
regions=[o for o in meshes if any(n in o.name for n in ['이마 · 광대','턱수염','앞머리','이어지는 가슴','이어지는 삼각근','방패판'])]
costume=[o for o in meshes if any(n in o.name for n in ['가슴 교차 스트랩','가슴 주 스트랩','몸통을 감싸는 허리 벨트',
    '밝은 안쪽 옷단','붉은 바깥 옷단','목에서 등까지 이어지는 털가죽','어깨와 등으로 포개지는 털 갈래','파우치','땋은'])]
feet=[next(o for o in meshes if o.name.startswith(side) and '앞코' in o.name) for side in ('오른','왼')]
sole=[[v.index for v in o.data.vertices if abs(v.co.z)<.0001] for o in feet]
def tree(obj,graph):
    evaluated=obj.evaluated_get(graph)
    return BVHTree.FromPolygons([evaluated.matrix_world@v.co for v in evaluated.data.vertices],
                                [list(p.vertices) for p in evaluated.data.polygons])
result={}
for clip,count in [('Idle',140),('Walk',32),('Attack',48)]:
    for tr in rig.animation_data.nla_tracks:tr.mute=tr.name!=clip
    stats={'bladeIntersections':{},'shieldCostumeIntersections':{},'equipmentMaxError':0,'lowestSole':10,'loopMaxMatrixError':0}
    travel=[[],[]]
    for frame in range(count+1):
        scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        matrices=[tuple(v for row in b.matrix for v in row) for b in rig.pose.bones]
        if frame==0:first=matrices
        if frame==count:stats['loopMaxMatrixError']=max(abs(a-b) for m,n in zip(first,matrices) for a,b in zip(m,n))
        for obj,bone in [(blade,'오른손'),(panel,'왼손')]:
            evaluated=obj.evaluated_get(graph)
            transform=rig.pose.bones[bone].matrix@rig.data.bones[bone].matrix_local.inverted()
            err=max((transform@v.co-evaluated.data.vertices[v.index].co).length for v in obj.data.vertices)
            stats['equipmentMaxError']=max(stats['equipmentMaxError'],err)
        sword=tree(blade,graph);shield=tree(panel,graph)
        for o in regions:
            if sword.overlap(tree(o,graph)):stats['bladeIntersections'].setdefault(o.name,[]).append(frame)
        for o in costume:
            surface=tree(o,graph)
            if sword.overlap(surface):stats['bladeIntersections'].setdefault(o.name,[]).append(frame)
            if shield.overlap(surface):stats['shieldCostumeIntersections'].setdefault(o.name,[]).append(frame)
        for j,obj in enumerate(feet):
            data=obj.evaluated_get(graph).data
            verts=[data.vertices[i].co for i in sole[j]]
            stats['lowestSole']=min(stats['lowestSole'],*(p.z for p in verts))
            if clip=='Walk' and j*16<=frame<=j*16+16:
                travel[j].append(sum(v.y for v in verts)/len(verts)-1.12*frame/count)
    if clip=='Walk':stats['stanceSlipModelUnits']=[max(v)-min(v) for v in travel]
    result[clip]=stats
    assert stats['equipmentMaxError']<.0001 and stats['loopMaxMatrixError']<.0001,stats
    assert not stats['bladeIntersections'] and not stats['shieldCostumeIntersections'],stats
    assert stats['lowestSole']>-.0001 and max(stats.get('stanceSlipModelUnits',[0]))<.0001,stats
out=root/'docs/character-previews/warrior-motion/rig-check.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False))
