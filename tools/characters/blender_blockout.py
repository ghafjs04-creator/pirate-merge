"""승인용 전사 블록아웃만 제작한다. 세부 모델·게임 에셋은 변경하지 않는다.
python tools/characters/blender.py --script tools/characters/blender_blockout.py
"""
import bpy
import bmesh
import json
import math
import struct
from mathutils import Vector, Matrix
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'docs/character-previews/warrior-blockout'
SOURCE = ROOT/'assets/characters/warrior/source'
OUT.mkdir(parents=True,exist_ok=True)
SOURCE.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12
scene.render.resolution_x=640;scene.render.resolution_y=760;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.world=bpy.data.worlds.new('검토 배경');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.075,.095,.12,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
scene.view_settings.view_transform='Standard'
def material(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Roughness'].default_value=.9
    return m
M={name:material(name,color) for name,color in {
    '피부':(.53,.30,.16),'붉은 튜닉':(.29,.065,.035),'가죽':(.12,.058,.029),
    '털':(.77,.68,.48),'금발':(.74,.43,.12),'수염':(.22,.105,.042),
    '금속':(.58,.53,.40),'금테':(.54,.34,.11),'방패':(.33,.062,.031)}.items()}
base=bpy.data.collections.new('01 기본 A포즈');scene.collection.children.link(base)
posed=bpy.data.collections.new('02 실루엣 검토 자세');scene.collection.children.link(posed)
studio=bpy.data.collections.new('03 검토 카메라와 조명');scene.collection.children.link(studio)
wire=bpy.data.collections.new('04 와이어 검토');scene.collection.children.link(wire)
parts=[]
def mesh(name,verts,faces,mat,bone=None):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new(name,data);base.objects.link(obj);data.materials.append(M[mat]);parts.append(obj)
    if bone:obj['bone']=bone
    obj['stage']='블록아웃 승인 대기'
    return obj
def loft(name,rings,mat,bone=None,n=8):
    vertices=[]
    for x,y,z,rx,ry in rings:
        for i in range(n):
            angle=math.tau*i/n+math.pi/8
            vertices.append((x+rx*math.cos(angle),y+ry*math.sin(angle),z))
    faces=[list(reversed(range(n))),list(range((len(rings)-1)*n,len(rings)*n))]
    for j in range(len(rings)-1):
        for i in range(n):faces.append([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i])
    return mesh(name,vertices,faces,mat,bone)
def box(name,center,scale,mat,bone=None):
    x,y,z=center;a,b,c=[v/2 for v in scale]
    return mesh(name,[(x+u*a,y+v*b,z+w*c) for u,v,w in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]],
                [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],mat,bone)
def panel(name,xy,depth,mat,bone=None):
    # xy는 Blender의 X/Z 윤곽, 두께는 Y 방향이다.
    points=[(x,y-depth/2,z) for x,y,z in xy]+[(x,y+depth/2,z) for x,y,z in xy];n=len(xy)
    return mesh(name,points,[list(reversed(range(n))),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)],mat,bone)
def limb(name,a,b,r0,r1,mat,bone):
    a,b=Vector(a),Vector(b);length=(b-a).length
    obj=loft(name,[(0,0,0,r0,r0*.9),(0,0,length*.48,r0*1.1,r0),(0,0,length,r1,r1*.9)],mat,bone)
    transform=Matrix.Translation(a)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4()
    obj.data.transform(transform);return obj

# 임의 모델 단위, +Z 위, -Y 정면. 짧은 목과 두꺼운 상체를 먼저 검토한다.
loft('상체 큰 덩어리',[(0,0,.98,.30,.19),(0,0,1.18,.33,.22),(0,0,1.46,.43,.25),(0,0,1.62,.37,.21)],'붉은 튜닉','가슴')
loft('골반',[(0,0,.83,.32,.20),(0,0,1.01,.32,.21)],'가죽','골반')
loft('머리 비율 덩어리',[(0,-.01,1.70,.13,.13),(0,-.025,1.78,.20,.17),(0,-.025,2.05,.20,.18),(0,0,2.15,.15,.14)],'피부','머리')
loft('앞머리 큰 덩어리',[(0,-.005,2.03,.215,.185),(0,.005,2.16,.20,.18),(0,.025,2.20,.13,.13)],'금발','머리')
loft('수염 큰 덩어리',[(0,-.17,1.60,.075,.065),(0,-.17,1.72,.15,.10),(0,-.17,1.85,.15,.10)],'수염','머리',6)
loft('묶은 머리 큰 덩어리',[(0,.025,2.17,.08,.07),(.035,.045,2.28,.15,.10),(.10,.07,2.37,.10,.04)],'금발','머리',5)
loft('한쪽 땋은 머리 표시',[(.19,-.15,1.52,.045,.04),(.21,-.16,1.68,.07,.05),(.20,-.15,1.87,.065,.055),(.18,-.11,2.05,.05,.045)],'금발','머리',5)
for sign in [-1,1]:
    x=sign*.40
    panel('털 어깨 큰 외곽',[(x-sign*.22,-.09,1.64),(x-sign*.10,-.12,1.76),(x+sign*.18,-.10,1.70),(x+sign*.32,-.11,1.53),(x+sign*.16,-.14,1.56),(x+sign*.08,-.18,1.44),(x-sign*.02,-.20,1.55),(x-sign*.18,-.17,1.48)],.37,'털','가슴')
    side='R' if sign<0 else 'L'
    shoulder=(sign*.43,0,1.54);elbow=(sign*.65,-.015,1.22);wrist=(sign*.78,-.045,.96)
    limb('상완.'+side,shoulder,elbow,.18,.15,'피부','상완.'+side)
    limb('전완.'+side,elbow,wrist,.16,.12,'피부','전완.'+side)
    limb('팔 보호구.'+side,tuple(Vector(elbow).lerp(Vector(wrist),.38)),wrist,.17,.135,'가죽','전완.'+side)
    box('손 파지 덩어리.'+side,(sign*.80,-.065,.92),(.24,.23,.21),'피부','손.'+side)
    limb('허벅지.'+side,(sign*.17,0,.90),(sign*.23,0,.51),.18,.16,'가죽','허벅지.'+side)
    limb('종아리.'+side,(sign*.23,0,.51),(sign*.27,-.005,.14),.15,.13,'가죽','종아리.'+side)
    loft('넓은 부츠.'+side,[(sign*.28,-.09,.015,.17,.24),(sign*.28,-.09,.13,.18,.25),(sign*.26,0,.25,.13,.14)],'가죽','발.'+side)
    panel('허리 겹옷 큰 외곽.'+side,[(sign*.01,-.20,.98),(sign*.28,-.18,.95),(sign*.37,-.17,.69),(sign*.17,-.24,.56),(sign*.07,-.25,.63)],.07,'붉은 튜닉','골반')
    panel('옆 가죽 덩어리.'+side,[(sign*.26,-.07,.97),(sign*.37,-.05,.94),(sign*.44,-.05,.68),(sign*.29,-.09,.62)],.20,'가죽','골반')
panel('가슴 대각 스트랩',[(-.34,-.245,1.10),(-.42,-.22,1.20),(.26,-.23,1.64),(.35,-.20,1.55)],.055,'가죽','가슴')
loft('허리 벨트',[(0,0,.97,.34,.235),(0,0,1.09,.34,.24)],'가죽','골반')
box('큰 버클',(0,-.253,1.03),(.20,.055,.16),'금테','골반')

# 같은 관절 명칭·길이를 유지하는 중립 A포즈. 손과 장비 장착점은 별도 소켓이다.
definition=[('골반',None,(0,0,.94),(0,0,1.12)),('척추','골반',(0,0,1.12),(0,0,1.35)),('가슴','척추',(0,0,1.35),(0,0,1.64)),('목','가슴',(0,0,1.64),(0,0,1.77)),('머리','목',(0,0,1.77),(0,0,2.13)),('겹옷','골반',(0,0,.94),(0,0,.72))]
for sign,side in [(-1,'R'),(1,'L')]:
    definition.extend([(f'쇄골.{side}','가슴',(0,0,1.54),(sign*.43,0,1.54)),(f'상완.{side}',f'쇄골.{side}',(sign*.43,0,1.54),(sign*.65,-.015,1.22)),(f'전완.{side}',f'상완.{side}',(sign*.65,-.015,1.22),(sign*.78,-.045,.96)),(f'손.{side}',f'전완.{side}',(sign*.78,-.045,.96),(sign*.82,-.065,.84)),(f'허벅지.{side}','골반',(sign*.17,0,.90),(sign*.23,0,.51)),(f'종아리.{side}',f'허벅지.{side}',(sign*.23,0,.51),(sign*.27,-.005,.14)),(f'발.{side}',f'종아리.{side}',(sign*.27,-.005,.14),(sign*.28,-.23,.08))])
data=bpy.data.armatures.new('전사 공통 비율 골격');rig=bpy.data.objects.new('A포즈 골격',data);base.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,parent,head,tail in definition:
    bone=data.edit_bones.new(name);bone.head=head;bone.tail=tail
    if parent:bone.parent=data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=True;rig.select_set(False)
for obj in parts:
    bone=obj.get('bone')
    if bone:
        group=obj.vertex_groups.new(name=bone);group.add(list(range(len(obj.data.vertices))),1,'REPLACE')
        modifier=obj.modifiers.new('블록아웃 강체 본 연결','ARMATURE');modifier.object=rig

def socket(name,bone,location):
    obj=bpy.data.objects.new(name,None);base.objects.link(obj);obj.parent=rig;obj.parent_type='BONE';obj.parent_bone=bone
    bpy.context.view_layer.update();obj.matrix_world=Matrix.Translation(location);obj.empty_display_size=.10
    obj['purpose']='장비 교체 기준점';return obj
sword_socket=socket('검 장착점','손.R',(-.80,-.13,.92))
shield_socket=socket('방패 장착점','손.L',(.80,-.17,.92))
before=set(parts)
# 장비는 소켓 로컬 좌표로 제작한다. 홈·문양 세분화는 승인 후 진행한다.
box('검 손잡이',(0,0,-.015),(.105,.10,.31),'가죽')
box('대검 가드',(0,0,.18),(.51,.14,.12),'금테')
panel('대검 큰 날',[(-.16,0,.24),(.16,0,.24),(.18,0,1.47),(.06,0,1.68),(-.15,0,1.60)],.095,'금속')
for obj in set(parts)-before:obj.parent=sword_socket
sword_parts=list(set(parts)-before)
before=set(parts)
outline=[(-.27,0,.42),(.07,0,.51),(.32,0,.35),(.29,0,-.10),(.04,0,-.57),(-.28,0,-.23)]
panel('방패 두꺼운 외곽',outline,.15,'금속')
panel('방패 붉은 큰 면',[(x*.83,-.09,z*.83) for x,_,z in outline],.035,'방패')
box('방패 문양 세로',(0,-.125,-.01),(.07,.025,.55),'금테')
box('방패 문양 가로',(0,-.125,.10),(.30,.025,.07),'금테')
for obj in set(parts)-before:obj.parent=shield_socket
shield_parts=list(set(parts)-before)

mapping={}
for obj in list(base.objects):
    duplicate=obj.copy()
    if obj.type=='ARMATURE':duplicate.data=obj.data.copy()
    posed.objects.link(duplicate);mapping[obj]=duplicate
for original,duplicate in mapping.items():
    if original.parent:duplicate.parent=mapping.get(original.parent,original.parent)
    for modifier in duplicate.modifiers:
        if modifier.type=='ARMATURE':modifier.object=mapping[rig]
prig=mapping[rig];prig.name='검토 자세 골격'
def aim(name,desired):
    pb=prig.pose.bones[name];rest=prig.data.bones[name]
    head=pb.head.copy();direction=Vector(desired).normalized()
    rotate=(rest.tail_local-rest.head_local).rotation_difference(direction).to_matrix().to_4x4()
    matrix=rotate@rest.matrix_local;matrix.translation=head;pb.matrix=matrix;bpy.context.view_layer.update()
aim('상완.R',(-.30,-.01,-.22));aim('전완.R',(-.03,-.13,.31));aim('손.R',(-.03,-.02,.12))
aim('상완.L',(.20,-.02,-.29));aim('전완.L',(-.04,-.21,-.23));aim('손.L',(0,-.10,-.10))
psword=mapping[sword_socket];pshield=mapping[shield_socket]
grip=prig.pose.bones['손.R'].head.copy();grip.y-=.055
direction=Vector((.84,.30,.54)).normalized()
width=Vector((-direction.z,0,direction.x)).normalized()
depth=direction.cross(width).normalized()
rotation=Matrix((width,depth,direction)).transposed().to_4x4()
psword.matrix_world=Matrix.Translation(grip)@rotation
grip=prig.pose.bones['손.L'].head.copy();grip.y-=.16;grip.z-=.01
pshield.matrix_world=Matrix.Translation(grip)
bpy.context.view_layer.update()

camera_data=bpy.data.cameras.new('검토 카메라');camera=bpy.data.objects.new('검토 카메라',camera_data);studio.objects.link(camera);scene.camera=camera
camera_data.type='ORTHO';camera_data.ortho_scale=3.3
for name,location,energy,size in [('주광',(-3,-4,6),650,5),('보조광',(4,-1,3),250,4),('후면 검토광',(-2,4,4),350,4)]:
    light_data=bpy.data.lights.new(name,'AREA');light_data.energy=energy;light_data.shape='DISK';light_data.size=size
    light=bpy.data.objects.new(name,light_data);studio.objects.link(light);light.location=location
    light.rotation_euler=(Vector((0,0,1.1))-light.location).to_track_quat('-Z','Y').to_euler()
def visibility(collection,enabled):collection.hide_render=not enabled
def render(name,location,target=(0,0,1.28),scale=3.2,perspective=False):
    camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera_data.type='PERSP' if perspective else 'ORTHO';camera_data.ortho_scale=scale;camera_data.lens=60
    scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
visibility(base,False);visibility(posed,True);visibility(wire,False)
for name,loc in [('front',(0,-7,1.28)),('side',(7,0,1.28)),('back',(0,7,1.28))]:render(name,loc,scale=3.30)
render('quarter',(4,-7,3.7),perspective=True)
black=material('와이어',(.015,.022,.03))
for original in posed.objects:
    if original.type!='MESH':continue
    obj=original.copy();obj.data=original.data.copy();wire.objects.link(obj)
    obj.data.materials.clear();obj.data.materials.append(black)
    modifier=obj.modifiers.new('실제 면 경계','WIREFRAME');modifier.thickness=.006;modifier.use_replace=True
visibility(wire,True);render('wire-quarter',(4,-7,3.7),perspective=True);render('wire-front',(0,-7,1.28),scale=3.30);visibility(wire,False)
visibility(base,True);visibility(posed,False)
for socket_obj in [sword_socket,shield_socket]:
    for child in socket_obj.children:child.hide_render=True
for name,loc in [('a-front',(0,-7,1.15)),('a-side',(7,0,1.15)),('a-back',(0,7,1.15))]:render(name,loc,target=(0,0,1.15),scale=2.9)
# 장비 분리 시트: 카메라만 장비의 로컬 축을 따라 배치한다.
for obj in base.objects:
    if obj.type=='MESH':obj.hide_render=True
for group,name,socket_obj,center,scale in [(sword_parts,'sword',sword_socket,(0,0,.65),2.25),(shield_parts,'shield',shield_socket,(0,0,-.03),1.5)]:
    for obj in group:obj.hide_render=False
    center=socket_obj.matrix_world@Vector(center);render(name,center+Vector((.7,-6,.3)),center,scale)
    for obj in group:obj.hide_render=True
for obj in base.objects:obj.hide_render=False
visibility(base,False);visibility(posed,True)
camera.location=(4,-7,3.7);camera.rotation_euler=(Vector((0,0,1.28))-camera.location).to_track_quat('-Z','Y').to_euler();camera_data.type='PERSP'
scene['approval']='블록아웃 승인 대기 — 세부 작업 금지'
scene['reference']='references/characters/warrior_blockout_reference.png'
# 게임 축소 검토용 GLB는 평가된 자세를 굽는다. 원본 .blend의 골격은 보존한다.
bpy.ops.object.select_all(action='DESELECT')
export_collection=bpy.data.collections.new('임시 정적 내보내기');scene.collection.children.link(export_collection)
depsgraph=bpy.context.evaluated_depsgraph_get()
for obj in posed.objects:
    if obj.type!='MESH':continue
    evaluated=obj.evaluated_get(depsgraph)
    mesh_data=bpy.data.meshes.new_from_object(evaluated,depsgraph=depsgraph)
    mesh_data.transform(obj.matrix_world)
    output=bpy.data.objects.new(obj.name,mesh_data);export_collection.objects.link(output);output.select_set(True)
bpy.context.view_layer.objects.active=output
glb=OUT/'warrior_blockout.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),use_selection=True,export_format='GLB',export_animations=False)
for obj in list(export_collection.objects):bpy.data.objects.remove(obj,do_unlink=True)
bpy.data.collections.remove(export_collection)
# 원본을 열었을 때 A포즈·검토 자세·와이어가 동시에 겹쳐 보이지 않게 한다.
for collection in [base,wire]:
    bpy.context.view_layer.layer_collection.children[collection.name].hide_viewport=True
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'warrior_blockout.blend'))
raw=glb.read_bytes();size=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+size])
doc.setdefault('extras',{}).update(renderScale=.9,approval='블록아웃 승인 대기')
header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();header+=b' '*(-len(header)%4)
binary=raw[20+size:];glb.write_bytes(struct.pack('<III',0x46546c67,2,20+len(header)+len(binary))+struct.pack('<II',len(header),0x4e4f534a)+header+binary)
meshes=[o for o in base.objects if o.type=='MESH']
triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
report={'stage':'블록아웃 승인 대기','approved':False,'blender':bpy.app.version_string,'triangles':triangles,'objects':len(meshes),'materials':len(M),'bones':len(data.bones),
        'body_height':2.15,'head_height':.45,'head_ratio_excluding_hair':round(2.15/.45,2),'shoulder_fur_width':1.44,
        'leg_top':.90,'sword_length':1.85,'shield_height':1.08,'textures':0,'rig':'같은 A포즈 골격을 복제한 검토 자세. 강체 본 연결이며 최종 스킨 아님',
        'reference':'references/characters/warrior_blockout_reference.png','unverified':['최종 관절 변형','애니메이션','최종 토폴로지','측면·후면 원화 일치']}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
