"""승인한 정적 원본에서 검토 전용 리그와 동작을 만든다. 플레이 번들은 건드리지 않는다."""
import sys
from math import sin, cos, tau, radians, sqrt
from pathlib import Path

import bpy
from mathutils import Vector as V, Euler, Quaternion

sys.path.insert(0, str(Path(__file__).parent))
from rig_refined_warrior import ROOT, export_runtime

OUT = ROOT/'docs/character-previews/ranged-motion'
OUT.mkdir(exist_ok=True)
I = Quaternion()
FPS = 50
HIT = 27


def rot(x=0,y=0,z=0):
    return Euler(tuple(map(radians,(x,y,z)))).to_quaternion()


def bone(name, parent, p):
    rest[name] = V(p)
    b = rig.data.edit_bones.new(name)
    b.head, b.tail = p, V(p)+V((0,.118,0))
    if parent:
        b.parent = rig.data.edit_bones[parent]


def skeleton():
    bpy.ops.object.armature_add()
    obj = bpy.context.object
    obj.name = role+' V2'
    bpy.ops.object.mode_set(mode='EDIT')
    obj.data.edit_bones.remove(obj.data.edit_bones[0])
    return obj


def bones():
    bone('Hip',None,(0,0,.97))
    bone('Chest','Hip',(0,0,1.2))
    bone('Head','Chest',(0,0,1.739))
    bone('Cloth','Hip' if mage else 'Chest',(0,0,1.12) if mage else (0,.21,1.58))
    for s,k in [(-1,'R'),(1,'L')]:
        bone('Arm'+k,'Chest',(s*.293,0,1.576))
        bone('Fore'+k,'Arm'+k,(s*.514,-.06,1.313) if mage else (s*.437,-.09,1.247))
        hand = ((.768,-.209,1.49) if mage else (.63,-.341,1.24)) if s==1 else (
            (-.736,-.304,1.356) if mage else (-.215,-.355,1.19))
        bone('Hand'+k,'Fore'+k,hand)
        bone('Thigh'+k,'Hip',(s*.128,0,.97))
        bone('Knee'+k,'Thigh'+k,(s*.196,0,.53))
        bone('Foot'+k,'Knee'+k,(s*.196,0,.15))
    if mage:
        bone('Orb','HandL',(.776,-.211,1.721))
        bone('Hair','Head',(0,.14,1.93))
    else:
        bone('String','HandL',(.427,-.308,1.24))
        bone('Arrow','String',rest['String'])
    bpy.ops.object.mode_set(mode='OBJECT')


def bind(o):
    name = o.name.split('.')[0]
    vs = o.data.vertices
    c = sum((v.co for v in vs),V())/len(vs)
    k = 'R' if c.x<0 else 'L'
    if mage and name in ('바지','장화 단'):
        # 로브 안쪽의 가려진 면은 검토용 스킨에서 제외한다.
        o.hide_render = True
        o.hide_set(True)
        return
    if mage and name=='장화':
        for v in vs:
            if v.co.z>.17:
                v.co.z = .17+(v.co.z-.17)*.18
    joint = 'Chest'
    if name.startswith(('후드','옆머리','앞머리','눈','얼굴','머리','콧날','입매','모자','꺾인','백발')):
        joint = 'Head'
    elif name.startswith(('어깨 머리','뒷머리')):
        joint = 'Hair'
    elif name.startswith(('허리','버클','덧옷','옷단 징','주머니','덮개','잠금쇠')):
        joint = 'Hip'
    elif name.startswith(('망토','로브','금색 옷단','앞섶','마법 인장')):
        joint = 'Cloth'
    elif name=='바지':
        joint = 'Thigh'+k
    elif name.startswith(('장화','무릎')):
        joint = ('Foot' if c.z<.15 else 'Knee')+k
    elif name=='소매':
        joint = 'Arm'+k
    elif name.startswith(('팔 보호','넓은 소매','소매','손목')):
        joint = 'Fore'+k
    elif name=='손 위 수정':
        joint = 'Orb'
    elif name in ('손','엄지','손가락'):
        joint = 'Hand'+k
    elif name.startswith(('장궁','활시위')):
        joint = 'HandL'
    elif name.startswith(('지팡이','금속 가지','수정 받침','받침 끝','주 수정')):
        joint = 'HandR'
    elif name.startswith('시위 화살'):
        joint = 'Arrow'
    other = {'활시위':'String','장화':'Foot'+k,'로브':'Hip','망토 주름':'Chest'}.get(name)
    primary = o.vertex_groups.new(name=joint)
    if other:
        secondary = o.vertex_groups.new(name=other)
        for v in vs:
            z = v.co.z
            mix = {'활시위':1-abs(z-1.24)/1.005,'장화':(.2-z)/.106,
                   '로브':(z-.69)/.4,'망토 주름':(z-1.19)/.37}[name]
            w = min(1,max(0,mix))
            if w<1: primary.add([v.index],1-w,'REPLACE')
            if w>0: secondary.add([v.index],w,'REPLACE')
    else:
        primary.add(list(range(len(vs))),1,'REPLACE')
    o.parent = rig
    o.modifiers.new('스킨','ARMATURE').object = rig
    groups['머리' if joint in ('Head','Hair') else '장비' if joint.startswith(('Hand','Orb','Arrow')) else '본체'].append(o)


def arrow():
    for start,end,r,t,mat in [(0,.77,.012,.012,'털'),(.76,.878,.044,.001,'황동'),(.018,.14,.032,.018,'깃')]:
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r,radius2=t,depth=end-start,
            location=rest['String']+V((0,-(start+end)/2,0)),rotation=(tau/4,0,0))
        o = bpy.context.object
        o.name = '시위 화살'
        o.data.materials.append(bpy.data.materials[mat])
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        parts.append(o)


def pose(name,q=I,pos=None,scale=1):
    b = rig.pose.bones[name]
    parent = b.parent.name if b.parent else None
    base = turns[parent] if parent else I
    pivot = points[parent]+base@(rest[name]-rest[parent]) if parent else rest[name]
    points[name] = pivot if pos is None else pos
    turns[name] = q
    b.rotation_quaternion = base.inverted()@q
    b.location = base.inverted()@(points[name]-pivot)
    b.scale = (scale,)*3


def limb(a,b,c,target,pole,end):
    # 두 분절의 길이를 고정하고 팔꿈치와 무릎 방향을 정해 역기구학을 굽는다.
    pose(a)
    start = points[a]
    u,v = rest[b]-rest[a],rest[c]-rest[b]
    line = target-start
    axis = line.normalized()
    length = max(abs(u.length-v.length)+.00001,min(line.length,u.length+v.length-.00001))
    d = (u.length_squared-v.length_squared+length**2)/(2*length)
    direction = V(pole)-start
    bend = (direction-axis*direction.dot(axis)).normalized()
    mid = start+axis*d+bend*sqrt(max(0,u.length_squared-d*d))
    pose(a,u.rotation_difference(mid-start))
    pose(b,v.rotation_difference(start+axis*length-mid))
    pose(c,end)


def smooth(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)


def motion(clip,frame,count):
    phase = frame/count*tau
    walk = clip=='Walk'
    idle = clip=='Idle'
    attack = clip=='Attack'
    def window(a,b,c,d):
        return (smooth((frame-a)/(b-a))-smooth((frame-c)/(d-c))) if attack else 0
    aim = window(0,18,31,48)
    draw = window(8,21,25,27)
    strike = window(18,HIT,28,43)
    recoil = window(27,30,31,41)
    breathe = sin(phase) if idle else 0
    swing = cos(phase) if walk else 0
    step = sin(phase) if walk else 0
    drop = .067-.033*cos(2*phase) if walk else .013
    shift = V((.048*step, .046*aim-.135*strike, -.011*breathe-drop-.069*aim+.035*strike))
    pose('Hip',rot(0,2*step,6*swing-(8 if mage else 19)*aim+10*strike),rest['Hip']+shift)
    chest = rot(2*breathe+5*walk-7*aim+22*strike if mage else 1.6*breathe+7*walk+3*aim,
                2*step+3*aim,-8*swing+(22*aim-46*strike if mage else -57*aim-6*draw))
    pose('Chest',chest)
    head = rot(-2*breathe+2*walk-4*aim+7*strike,step,3*breathe-3*swing)
    pose('Head',head)
    pose('Cloth',rot(-2*walk+2*step+2*aim if mage else -14*walk+4*step-5*aim-5*strike,
                     2*breathe+3*swing,4*swing-(6 if mage else 29)*aim))
    if mage:
        pose('Hair',rot(-6*walk-2*breathe-5*strike,step*4,3*breathe))
    for s,k in [(-1,'R'),(1,'L')]:
        p = (frame/count+(0 if s==1 else .5))%1
        foot = rest['Foot'+k].copy()
        pitch = 0
        if walk:
            if p<.5:
                foot.y = .42*(2*p-.5)
            else:
                f = 2*p-1
                foot.y = .21-.42*smooth(f)
                foot.z += .123*sin(f*tau/2)
                pitch = 17*sin(f*tau)
        limb('Thigh'+k,'Knee'+k,'Foot'+k,foot,(s*.25,-1,.48),rot(pitch))
        hand = rest['Hand'+k]+shift+V((s*.014*breathe,-s*.18*swing,.025*breathe+.047*abs(swing)))
        pole = (s*.75,.02,1.08)
        wrist = rot(-7*s*swing+2*breathe)
        if mage and k=='R':
            hand.z = max(hand.z,1.35+.075*walk)
            hand = hand.lerp(V((-.55,-.18,1.79)),aim)
            hand = hand.lerp(V((-.47,-.73,1.37)),strike)
            wrist = rot(3*breathe+10*walk+7*swing-22*aim+95*strike-11*recoil,-4*aim+9*strike,9*strike)
        elif mage:
            hand = hand.lerp(V((.26,-.53,1.54)),aim).lerp(V((.68,-.27,1.32)),strike)
        elif k=='L':
            hand = hand.lerp(V((.155,-.836,1.68)),aim)+V((0,.055*recoil,.025*recoil))
            wrist = rot(2*breathe+8*swing,7*walk+4*aim,-81*aim)
        else:
            hand = hand.lerp(V((.089,-.613,1.68)),aim)
            hand = hand.lerp(V((.124,-.242,1.702)),draw)
            hand = hand.lerp(V((-.18,.074,1.666)),window(25,29,32,43))
            pole = (-.54-.31*aim,.02+.29*aim,1.08+.58*aim)
        limb('Arm'+k,'Fore'+k,'Hand'+k,hand,pole,wrist)
    if mage:
        pose('Orb',rot(0,0,frame/count*360+135*aim),
             points['HandL']+V((0,0,.231+.029*breathe+.085*aim)),1+.45*aim-.51*strike)
    else:
        notch = points['HandL']+turns['HandL']@(rest['String']-rest['HandL'])
        notch = notch.lerp(points['HandR'],window(4,10,25,HIT))
        pose('String',I,notch)
        direction = points['HandL']+V((-.066,0,.032))-notch
        pose('Arrow',V((0,-1,0)).rotation_difference(direction.normalized()),notch,
             max(.0001,window(8,13,26,HIT)))


for role,mage in [('sniper',False),('mage',True)]:
    folder = ROOT/'assets/characters'/role/'source'
    bpy.ops.wm.open_mainfile(filepath=str(folder/(role+'_refined.blend')),load_ui=False)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    parts = [o for o in bpy.data.collections['장비 검토'].objects if o.type=='MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')
    rest,points,turns = {},{},{}
    groups = {'본체':[],'머리':[],'장비':[]}
    rig = skeleton()
    bones()
    if not mage:
        arrow()
    for o in parts:
        bind(o)
    scene.render.fps = FPS
    scene.frame_start,scene.frame_end = 0,140
    animation = rig.animation_data_create()
    for clip,count in [('Idle',140),('Walk',32),('Attack',48)]:
        action = bpy.data.actions.new(clip)
        animation.action = action
        prior = {}
        error = 0
        for frame in range(count+1):
            motion(clip,frame,count)
            for k in ('R','L'):
                foot = 'Foot'+k
                if clip!='Walk' or (frame/count+(.5 if k=='R' else 0))%1<=.5:
                    error = max(error,abs(points[foot].z-rest[foot].z))
            for b in rig.pose.bones:
                q = b.rotation_quaternion.copy()
                if b.name in prior:
                    q.make_compatible(prior[b.name])
                prior[b.name] = q.copy()
                b.rotation_quaternion = q
                b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=b.name)
                if b.name in ('Hip','Orb','String','Arrow'):
                    b.keyframe_insert(data_path='location',frame=frame,group=b.name)
                if b.name in ('Orb','Arrow'):
                    b.keyframe_insert(data_path='scale',frame=frame,group=b.name)
        print(role,clip,'접지 오차',error)
        slot = animation.action_slot
        animation.action = None
        track = animation.nla_tracks.new()
        track.name = clip
        strip = track.strips.new(clip,0,action)
        strip.action_slot = slot
        strip.extrapolation = 'NOTHING'
        track.mute = True
    animation.nla_tracks['Idle'].mute = False
    scene.frame_set(0)
    scene['검수 상태'] = '동작 승인 대기 · 플레이 미적용'
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(role+'_motion.blend')),copy=True)
    export_runtime(rig,groups,OUT/(role+'_motion.glb'),{
        'impactTime':HIT/FPS,'strideLength':.84,'forwardYaw':0,'spriteHeightFactor':1.22,
        'designReference':'references/characters/character_concept_reference.png'})
