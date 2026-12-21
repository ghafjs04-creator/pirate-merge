"""무장 자세의 조형을 유지한 채 전사용 스킨과 게임 클립을 Blender에서 만든다."""
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT/'assets/characters/warrior'
UNIT = 2.48/724


def point(x, depth, row):
    return Vector((x*UNIT, depth*UNIT, (895-row)*UNIT))


# 피벗은 새 원본 메시의 어깨, 팔꿈치, 손잡이, 무릎과 발목에 맞춘다.
bones = [
    ('골반',None,(0,0,559)), ('척추','골반',(0,0,500)), ('가슴','척추',(0,0,425)),
    ('목','가슴',(0,-4,359)), ('머리','목',(0,-5,335)),
    ('오른어깨','가슴',(-57,1,376)), ('오른팔','오른어깨',(-120,3,394)),
    ('오른팔꿈치','오른팔',(-152,-6,478)), ('오른손','오른팔꿈치',(-168,-99,525)),
    ('왼어깨','가슴',(57,1,376)), ('왼팔','왼어깨',(120,3,394)),
    ('왼팔꿈치','왼팔',(152,-6,478)), ('왼손','왼팔꿈치',(156,0,579)),
    ('오른허벅지','골반',(-55,0,602)), ('오른무릎','오른허벅지',(-66,1,732)), ('오른발','오른무릎',(-92,5,839)),
    ('왼허벅지','골반',(55,0,602)), ('왼무릎','왼허벅지',(66,1,732)), ('왼발','왼무릎',(92,5,839)),
    ('허리 겹옷','골반',(0,0,532)),
]


def ramp(value, low, high):
    t=max(0,min(1,(value-low)/(high-low)))
    return t*t*(3-2*t)


def chain(row, names, bands):
    for i,(low,high) in enumerate(bands):
        if row<=high:
            t=ramp(row,low,high)
            return [(names[i],1-t),(names[i+1],t)]
    return [(names[-1],1)]


def weights(obj,section,p):
    name=obj.name
    x,y,z=p/UNIT
    row=895-z
    if section in ('05','06'):
        return [('오른손' if section=='05' else '왼손',1)]
    if section=='01':
        return [('머리',1)]
    if section=='03':
        t=.42*ramp(abs(x),72,154)
        return [('가슴',1-t),('왼어깨' if x>0 else '오른어깨',t)]
    if section=='02':
        if any(k in name for k in ('옷단','파우치','허리 사선')):
            return chain(row,['골반','허리 겹옷'],[(526,566)])
        if '승모근' in name:
            return chain(row,['머리','목','가슴'],[(324,342),(351,377)])
        return chain(row,['가슴','척추','골반'],[(434,480),(490,525)])
    side='오른' if name.startswith('오른쪽') else '왼'
    if any(k in name for k in ('바지','부츠','앞코')):
        return chain(row,['골반',side+'허벅지',side+'무릎',side+'발'],[(574,625),(710,750),(826,850)])
    if any(k in name for k in ('손바닥','손가락','엄지')):
        return [(side+'손',1)]
    # 팔꿈치에서 손목까지의 실제 방향으로 투영해야 굽힌 오른팔도 같이 움직인다.
    elbow=point(-152,-6,478) if side=='오른' else point(152,-6,478)
    wrist=point(-168,-99,525) if side=='오른' else point(156,0,579)
    axis=wrist-elbow
    along=(p-elbow).dot(axis)/axis.length_squared
    if '삼각근' in name:
        k=ramp(row,458,489)
        shoulder=.32*(1-ramp(row,376,402))
        return [(side+'어깨',shoulder),(side+'팔',(1-k)*(1-shoulder)),(side+'팔꿈치',k*(1-shoulder))]
    k=ramp(along,.85,1.10)
    return [(side+'팔꿈치',1-k),(side+'손',k)]


def bind_rig():
    bpy.ops.object.select_all(action='DESELECT')
    arm=bpy.data.armatures.new('전사 공통 20관절')
    rig=bpy.data.objects.new('전사 골격',arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,parent,coords in bones:
        bone=arm.edit_bones.new(name)
        bone.head=point(*coords)
        child=next((p for _,source,p in bones if source==name),None)
        bone.tail=point(*child) if child else bone.head+Vector((0,-.045,.08))
        if parent:
            bone.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={'본체':[],'검':[],'방패':[]}
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH':
            continue
        section=obj.users_collection[0].name[:2]
        groups[{'05':'검','06':'방패'}.get(section,'본체')].append(obj)
        world=obj.matrix_world.copy()
        obj.parent=rig
        obj.matrix_world=world
        for v in obj.data.vertices:
            for name,w in weights(obj,section,world@v.co):
                if w>0:
                    vg=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                    vg.add([v.index],w,'REPLACE')
        mod=obj.modifiers.new('스킨','ARMATURE')
        mod.object=rig
    for obj in list(bpy.context.scene.objects):
        if obj.type=='EMPTY' and obj.name.endswith('손잡이 기준점'):
            bpy.data.objects.remove(obj,do_unlink=True)
    return rig,groups


def make_actions(rig):
    scene=bpy.context.scene
    scene.render.fps=60
    scene.frame_start=0
    scene.frame_end=168
    animation=rig.animation_data_create()
    poses=list(rig.pose.bones)
    rest={b.name:b.bone.matrix_local.to_quaternion() for b in poses}
    # 기존 모델의 로컬 회전은 glTF 축 기준이다. 새 뼈의 실제 휴지 방향으로 변환한다.
    previous=(ASSETS/'warrior_v2.glb').read_bytes()
    size=struct.unpack_from('<I',previous,12)[0]
    doc=json.loads(previous[20:20+size])
    def values(index,width):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        offset=28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
        return list(struct.iter_unpack('<'+'f'*width,previous[offset:offset+4*width*a['count']]))
    for clip in doc['animations']:
        action=bpy.data.actions.new(clip['name'])
        animation.action=action
        for channel in clip['channels']:
            sampler=clip['samplers'][channel['sampler']]
            target=channel['target']
            bone=rig.pose.bones[doc['nodes'][target['node']]['name']]
            orientation=rest[bone.name]
            translation=target['path']=='translation'
            times=values(sampler['input'],1)
            samples=values(sampler['output'],3 if translation else 4)
            for (t,),sample in zip(times,samples):
                frame=round(t*60,4)
                if translation:
                    # 이동은 게임이 담당하며 골반의 작은 호흡·보행 높이만 전이한다.
                    bone.location=orientation.inverted()@Vector((0,0,sample[1]-samples[0][1]))
                    bone.keyframe_insert(data_path='location',frame=frame,group=bone.name)
                else:
                    x,y,z,w=sample
                    q=Quaternion((w,x,-z,y))
                    if clip['name']=='Attack' and bone.name in ('오른팔','오른팔꿈치','오른손'):
                        # 수직 대검의 접촉 자세와 회수. 칼끝이 품 안으로 파고들지 않게 한다.
                        hit=max(0,1-t/.36)**1.6
                        angles={'오른팔':(-.84,-.16,.10),'오른팔꿈치':(.73,.05,.08),'오른손':(1.07,-.14,.04)}
                        q=Euler(tuple(angle*hit for angle in angles[bone.name])).to_quaternion()
                    bone.rotation_quaternion=orientation.inverted()@q@orientation
                    bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=bone.name)
        slot=animation.action_slot
        animation.action=None
        track=animation.nla_tracks.new()
        track.name=clip['name']
        strip=track.strips.new(clip['name'],0,action)
        strip.action_slot=slot
        strip.extrapolation='NOTHING'
        track.mute=True
    animation.nla_tracks['Idle'].mute=False
    scene.frame_set(0)


def export_runtime(rig,groups,filename='warrior_refined.glb',extras=None):
    # 검토 원본은 세부 부품을 보존하고, 같은 스킨을 쓰는 런타임 메시만 세 개로 묶는다.
    merged=[]
    for label,parts in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for part in parts:part.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        bpy.ops.object.join()
        obj=bpy.context.object
        obj.name=label
        merged.append(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [rig,*merged]:obj.select_set(True)
    path=ASSETS/filename
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',
                              export_animation_mode='NLA_TRACKS',export_frame_range=False,export_extras=True)
    raw=path.read_bytes();size=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+size])
    clips={a['name'] for a in doc.get('animations',[])}
    assert clips=={'Idle','Walk','Attack'},clips
    assert len(doc['meshes'])==3 and len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==len(rig.data.bones)<=24
    doc['extras']={'renderScale':.90,'spriteWidthFactor':1.65,'impactTime':0,'designReference':'references/characters/warrior_armed_turnaround.png'}
    doc['extras'].update(extras or {})
    header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    tail=raw[20+size:]
    path.write_bytes(struct.pack('<IIIII',0x46546C67,2,20+len(header)+len(tail),len(header),0x4E4F534A)+header+tail)


if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ASSETS/'source/warrior_armed_refined.blend'),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    rig,groups=bind_rig()
    make_actions(rig)
    bpy.context.scene['검수 상태']='플레이 테스트용 무장 전사'
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/'source/warrior_game.blend'))
    export_runtime(rig,groups)
