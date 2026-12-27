"""기존 무장 모델의 리깅에 12프레임 시안의 포즈를 맞춰 게임 클립을 굽는다."""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Quaternion, Euler

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_refined_warrior import ASSETS, UNIT, point, ramp, export_runtime

V=Vector
identity=Quaternion()
def angles(x=0,y=0,z=0):
    return Euler(tuple(math.radians(v) for v in (x,y,z))).to_quaternion()

# GIF의 낮은 대기, 들어 올림, 정점, 빠른 통과, 낮은 끝 자세, 복귀.
# 좌표는 Blender 무대 좌표이며 손목 위치, 날 방향, 흉곽 비틀림, 골반 높이다.
keys=[
    (0,   (-.61,-.31,1.20),(-.58,-.39,-.72),-5,-.033),
    (2,   (-.73,-.38,1.39),(-.89,-.40,.21),-12,-.066),
    (4,   (-.60,-.23,2.18),(.67,.28,.68),-26,-.070),
    (5,   (-.58,-.25,2.20),(.83,.29,.46),-29,-.073),
    (6,   (-.43,-.62,1.81),(.14,-.84,.52),-7,-.087),
    (6.75,(-.16,-.66,1.46),(.55,-.75,-.36),22,-.12),
    (8,   (.07,-.55,1.18),(.79,-.42,-.44),36,-.13),
    (9,   (.02,-.53,1.19),(.75,-.43,-.50),32,-.12),
    (10,  (-.21,-.53,1.22),(.43,-.53,-.73),18,-.081),
    (11,  (-.50,-.40,1.22),(-.22,-.52,-.82),2,-.046),
    (12,  (-.61,-.31,1.20),(-.58,-.39,-.72),-5,-.033),
]

def keypose(p):
    at=p*12
    i=next((i for i in range(len(keys)-1) if at<=keys[i+1][0]),len(keys)-2)
    a,b=keys[i:i+2]
    lo,hi=keys[max(0,i-1)],keys[min(len(keys)-1,i+2)]
    span=b[0]-a[0]; t=(at-a[0])/span
    def cubic(j,convert):
        x,y=convert(a[j]),convert(b[j])
        da=(y-convert(lo[j]))*(span/(b[0]-lo[0])) if i else x*0
        db=(convert(hi[j])-x)*(span/(hi[0]-a[0])) if i+2<len(keys) else y*0
        return x*(2*t**3-3*t*t+1)+da*(t**3-2*t*t+t)+y*(-2*t**3+3*t*t)+db*(t**3-t*t)
    return cubic(1,V),cubic(2,V).normalized(),cubic(3,float),cubic(4,float)


def refine_surfaces():
    # 원본 리그와 소켓은 그대로 두고 플레이용 사본의 면과 재질만 다듬는다.
    metals={'검날':('899FB8',.82,.32),'검날 빛면':('E2F5FF',.72,.23),
            '검날 옆면':('465E79',.8,.38),'금속':('DB9941',.78,.34),
            '문장':('FFBF51',.72,.29),'방패 테두리':('F0D6A2',.46,.4)}
    colors={'방패':'9F2725','가죽':'48251D','가죽 가장자리':'955332',
            '튜닉':'9D3826','튜닉 접힘':'B55032','부츠':'4D2D24','밑창':'301F1B',
            '털가죽':'FFF0CF','털 안쪽':'B6815D','수염':'58301F','수염 면':'844528'}
    for name,(hex_color,metal,rough) in {**{k:(v,0,.85) for k,v in colors.items()},**metals}.items():
        mat=bpy.data.materials[name]
        rgb=[int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
        mat.diffuse_color=(*[((v+.055)/1.055)**2.4 for v in rgb],1)
        inputs=mat.node_tree.nodes['Principled BSDF'].inputs
        inputs['Base Color'].default_value=mat.diffuse_color
        inputs['Metallic'].default_value=metal
        inputs['Roughness'].default_value=rough

    for obj in bpy.context.scene.objects:
        if obj.name.startswith('눈두덩 아래'):
            obj.data.materials[0]=bpy.data.materials['수염']
        if '버클' in obj.name or obj.name=='각면 금빛 가드':
            bm=bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.bevel(bm,geom=list(bm.edges),offset=UNIT*(1.6 if '버클' in obj.name else 3),
                            segments=1,affect='EDGES',clamp_overlap=True)
            bm.to_mesh(obj.data)
            bm.free()

    blade=bpy.data.objects['넓은 단면과 각진 홈을 가진 대검'].data
    bm=bmesh.new()
    bm.from_mesh(blade)
    sections=list(bm.verts)
    # 여섯 꼭짓점 단면의 양쪽에 좁은 연마면을 내고 끝으로 갈수록 모은다.
    for ridge,edge in [(1,2),(4,5)]:
        prev=None
        for i in range(0,len(blade.vertices),6):
            a,b=sections[i+ridge],sections[i+edge]
            _,v=bmesh.utils.edge_split(bm.edges.get((a,b)),a,.23)
            v.co.y+=(-1 if ridge==1 else 1)*UNIT*min(2,(a.co-b.co).length/UNIT*.08)
            if prev:
                face=next(f for f in v.link_faces if prev in f.verts)
                bmesh.utils.face_split(face,prev,v)
                next(f for f in v.link_faces if prev in f.verts and a in f.verts).material_index=2
            prev=v
    bm.to_mesh(blade)
    bm.free()

    shield=bpy.data.objects['상아색 테두리와 굽은 붉은 방패판'].data
    shield.materials.append(bpy.data.materials['금속'])
    bm=bmesh.new()
    bm.from_mesh(shield)
    weights=bm.verts.layers.deform.active
    rim=list(bm.verts)
    normal=V((.6614,-.75,0)).normalized()
    # 방패 테두리의 각 모서리에 낮은 황동 리벳을 박고 왼손 가중치를 복사한다.
    for a,b in zip(rim[22:33],rim[33:44]):
        center=(a.co+b.co)*.5
        cap=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=4.8*UNIT)['verts']
        for v in cap:
            v.co+=center-normal*(.35*v.co.dot(normal))
            for group,w in a[weights].items():v[weights][group]=w
            for f in v.link_faces:f.material_index=len(shield.materials)-1
    bm.to_mesh(shield)
    bm.free()


def add_secondary(rig,meshes):
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,parent,xyz in [('묶음','머리',(2,13,224)),('땋은 머리','머리',(41,-50,280)),('등털','가슴',(0,53,335))]:
        b=rig.data.edit_bones.new(name);b.head=point(*xyz)
        b.tail=b.head+V((0,.02,.07));b.parent=rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in meshes:
        name=obj.name
        target= ('묶음' if '띠에서 펼쳐지는' in name else '땋은 머리' if any(k in name for k in ('땋은','엇물린')) else
                 '등털' if obj.users_collection[0].name.startswith('03') else None)
        if target is None:continue
        group=obj.vertex_groups.new(name=target)
        for v in obj.data.vertices:
            row=895-v.co.z/UNIT
            if target=='묶음': amount=ramp(224-row,0,24)
            elif target=='땋은 머리':amount=ramp(row,280,385)
            else:amount=.65*ramp(v.co.y/UNIT,26,92)*ramp(row,320,416)
            if amount<=0:continue
            for idx,w in [(g.group,g.weight) for g in v.groups]:
                obj.vertex_groups[idx].add([v.index],w*(1-amount),'REPLACE')
            group.add([v.index],amount,'REPLACE')


class Pose:
    """바인드 공간 기준으로 포즈를 작성하고 NLA에 필요한 로컬 회전으로 변환한다."""
    def __init__(self,rig,offset):
        self.rig=rig; self.offset=offset; self.rot={};self.origin={}
    def set(self,name,q,absolute=False):
        bone=self.rig.data.bones[name];parent=bone.parent
        base=self.rot[parent.name] if parent else identity
        self.origin[name]=(self.origin[parent.name]+base@(bone.head_local-parent.head_local) if parent else bone.head_local+self.offset)
        self.rot[name]=q if absolute else base@q
        rest=bone.matrix_local.to_quaternion()
        self.rig.pose.bones[name].rotation_quaternion=rest.inverted()@(base.inverted()@self.rot[name])@rest
        if not parent:self.rig.pose.bones[name].location=rest.inverted()@self.offset
    def limb(self,chain,destination,pole,end_rotation):
        a,b,c=chain
        self.set(a,identity)
        start=self.origin[a]
        ab=self.rig.data.bones[b].head_local-self.rig.data.bones[a].head_local
        bc=self.rig.data.bones[c].head_local-self.rig.data.bones[b].head_local
        axis=(destination-start).normalized()
        reach=min((destination-start).length,ab.length+bc.length-.0001)
        reach=max(reach,abs(ab.length-bc.length)+.0001)
        axial=(ab.length_squared-bc.length_squared+reach*reach)/(2*reach)
        bend=(pole-start);bend=(bend-axis*bend.dot(axis)).normalized()
        mid=start+axis*axial+bend*math.sqrt(max(0,ab.length_squared-axial*axial))
        base=self.rot[a]
        self.set(a,(base@ab).rotation_difference(mid-start)@base,True)
        # 원본 전완의 길이축을 유지하며 손목 비틀림을 두 관절에 분산한다.
        end=start+reach*axis
        twist=self.rot[a].slerp(end_rotation,.45)
        self.set(b,(twist@bc).rotation_difference(end-mid)@twist,True)
        self.set(c,end_rotation,True)


def animate(rig,clip,p):
    phase=p*math.tau; wave=math.sin(phase)
    wrist,blade,twist,low=keypose(p if clip=='Attack' else 0)
    lean=shift=forward=bank=hip_turn=swing=settle=0
    if clip=='Idle':
        low+=.008*wave;shift=.009*wave;lean=1.3*wave
        wrist+=V((.009*wave,0,.010*wave));twist+=1.3*wave
    elif clip=='Walk':
        # 발을 디딘 직후 무릎으로 충격을 받고, 지지발 위로 골반을 옮긴다.
        settle=math.cos(2*phase-.62)
        low-=.059+.032*settle
        shift=-.052*wave
        hip_turn=6*math.cos(phase)
        bank=3.5*wave
        lean=6+2.4*settle
        swing=math.cos(phase-.38)
        twist-=9*swing
        wrist+=V((shift-.025,.145*swing-.055,-.032*settle-.024))
        blade=angles(9*math.cos(phase-.78),3*wave,0)@blade
    else:
        # 검보다 골반이 먼저 돌아가고, 타격 직후까지 무릎과 흉곽이 내려간다.
        def pulse(start,peak,end):
            return ramp(p,start,peak) if p<peak else 1-ramp(p,peak,end)
        load=pulse(0,.35,.53)
        drive=pulse(.38,.59,1)
        settle=pulse(.48,.64,.96)
        shift=-.075*load+.11*drive
        forward=.045*load-.10*drive
        low-=.045*load+.073*settle
        lean=-6*load+18*drive+4*settle
        bank=-4*load+6*drive
        hip_turn=-5*load+9*pulse(.32,.51,.79)
        wrist+=V((0,forward,-.055*settle))
    pose=Pose(rig,V((shift,forward,low)))
    pose.set('골반',angles(0,0,twist*.22+hip_turn))
    pose.set('척추',angles(lean*.45,bank,twist*.32-hip_turn))
    pose.set('가슴',angles(lean*.55,0,twist*.46))
    pose.set('목',angles(-lean*.36,0,-twist*.22))
    pose.set('머리',angles(-lean*.26,0,-twist*.29))
    pose.set('오른어깨',angles(0,0,twist*.12))
    pose.set('왼어깨',angles(0,0,-twist*.08))
    blade_rest=V((-.15,-.18,.973)).normalized()
    sword_q=blade_rest.rotation_difference(blade)
    # 넓은 칼날 면의 방향도 조형한다. 방향만 맞춘 회전은 낮은 끝 자세에서 날을 가느다란 선으로 만든다.
    normal=sword_q@V((.55,-.83,-.07))
    normal=(normal-blade*normal.dot(blade)).normalized()
    face=V((.16,-1,.28));face=(face-blade*face.dot(blade)).normalized()
    roll=math.atan2(blade.dot(normal.cross(face)),normal.dot(face))
    sword_q=Quaternion(blade,roll)@sword_q
    pose.limb(('오른팔','오른팔꿈치','오른손'),wrist,V((-.99,.10,1.48)),sword_q)
    shield_rest=rig.data.bones['왼손'].head_local.copy()
    guard=math.sin(p*math.pi)**2 if clip=='Attack' else 0
    # 들린 방패 윗테와 어깨 털, 보행 중 아랫테와 옷단 사이에 여유를 둔다.
    # 내려칠 때 방패를 옆으로 열어 앞으로 쏠리는 머리카락을 피한다.
    brace=settle if clip=='Attack' else 0
    shield_rest+=V((.20*guard+.19*brace+(.11+shift if clip=='Walk' else 0),
                    -.31*guard+forward+.14*brace-.09*swing,.13*guard+low*.40))
    pose.limb(('왼팔','왼팔꿈치','왼손'),shield_rest,V((.84,.14,1.46)),angles(-14*guard-5*swing,4*guard,-12*guard))
    for side,sign in [('오른',-1),('왼',1)]:
        ankle=rig.data.bones[side+'발'].head_local.copy()
        ankle.x+=sign*.055
        foot=identity
        if clip=='Walk':
            t=(p+(.5 if sign==1 else 0))%1
            if t<.5:ankle.y+=1.12*(t-.25)
            else:
                u=(t-.5)*2
                ankle.y+=.28+1.12*(.5*u-(3*u*u-2*u*u*u))
                ankle.z+=.155*math.sin(math.pi*u)**2
                foot=angles(-12*math.sin(math.tau*u)*math.sin(math.pi*u))
        pose.limb((side+'허벅지',side+'무릎',side+'발'),ankle,V((sign*.29,-1.0,.55)),foot)
    lag=(twist+5) if clip=='Attack' else -8*swing if clip=='Walk' else wave
    pose.set('허리 겹옷',angles(-lean*.34,0,-lag*.16))
    pose.set('묶음',angles(lean*.38+4*settle,0,-lag*.22))
    pose.set('땋은 머리',angles(-lean*.55,.07*lag,-lag*.14))
    pose.set('등털',angles(lean*.41+.8*wave,0,-lag*.09))


bpy.ops.wm.open_mainfile(filepath=str(ASSETS/'source/warrior_game.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
rig.animation_data_clear()
for action in list(bpy.data.actions):bpy.data.actions.remove(action)
groups={'본체':[],'검':[],'방패':[]}
for obj in scene.objects:
    if obj.type=='MESH':
        groups[{'05':'검','06':'방패'}.get(obj.users_collection[0].name[:2],'본체')].append(obj)
refine_surfaces()
add_secondary(rig,groups['본체'])
scene.render.fps=50;scene.frame_start=0;scene.frame_end=140
animation=rig.animation_data_create()
for clip,count in [('Idle',140),('Walk',32),('Attack',48)]:
    action=bpy.data.actions.new(clip);animation.action=action
    prior={}
    for frame in range(count+1):
        animate(rig,clip,frame/count)
        for bone in rig.pose.bones:
            q=bone.rotation_quaternion.copy()
            if bone.name in prior:q.make_compatible(prior[bone.name])
            prior[bone.name]=q.copy();bone.rotation_quaternion=q
            bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=bone.name)
        rig.pose.bones['골반'].keyframe_insert(data_path='location',frame=frame)
    slot=animation.action_slot;animation.action=None
    track=animation.nla_tracks.new();track.name=clip
    strip=track.strips.new(clip,0,action);strip.action_slot=slot
    strip.extrapolation='NOTHING';track.mute=True
animation.nla_tracks['Idle'].mute=False;scene.frame_set(0)
scene['검수 상태']='동작 레퍼런스 적용 · 게임용'
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/'source/warrior_motion.blend'))
export_runtime(rig,groups,'warrior_motion.glb',{'impactTime':.54,'strideLength':1.12,'forwardYaw':0,'spriteHeightFactor':1.18,
               'motionReference':'references/characters/warrior_attack_reference.gif'})
