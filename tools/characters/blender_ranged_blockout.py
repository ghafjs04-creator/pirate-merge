"""저격수·광역 V2 승인용 정적 블록아웃. 플레이 번들에는 등록하지 않는다."""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector as V

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/character-previews/ranged-blockout'
OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
palette={'가죽':'522C22','밤색':'80432A','그늘':'31222A','털':'FFECCA','살':'E6A36D',
         '금':'F5B653','녹색':'566638','이끼':'809147','솔잎':'354831','깃':'B6432E',
         '자주':'583E68','보라':'795384','남색':'35283F','수정':'B478FF','빛':'E4C3FF','백발':'F5DAB9'}


def mesh(name,points,faces,shade):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.materials.append(mats[shade])
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    obj=bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    return obj


def shell(name,rings,shade):
    n=len(rings[0])
    faces=[tuple(range(n)),tuple(range((len(rings)-1)*n,len(rings)*n))]
    for k in range(len(rings)-1):
        for j in range(n):
            a=k*n+j
            b=k*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    return mesh(name,sum(rings,[]),faces,shade)


def loft(name,shade,rows,n=10):
    return shell(name,[[(x+w*math.sin(i*math.tau/n),y-d*math.cos(i*math.tau/n),z)
                        for i in range(n)] for x,y,z,w,d in rows],shade)


def beam(name,shade,a,b,r,t=None,n=8):
    axis=(V(b)-V(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    return shell(name,[[V(p)+s*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)
                        for i in range(n)] for p,s in [(a,r),(b,r if t is None else t)]],shade)


def panel(name,shade,points,thick=.035):
    return shell(name,[points,[(x,y+thick,z) for x,y,z in points]],shade)


def gem(name,shade,x,y,z,w,h):
    loft(name,shade,[(x,y,z-h,.004,.004),(x,y,z,w,w),(x,y,z+h,.004,.004)],5)


def socket(name,pos):
    obj=bpy.data.objects.new(name,None)
    collection.objects.link(obj)
    obj.location=pos
    obj.empty_display_size=.06
    return obj


def body():
    loft('상체','자주' if mage else '밤색',[(0,0,.91,.309,.21),(0,0,1.22,.205,.145),
         (0,0,1.49,.296,.204),(0,0,1.65,.318,.154),(0,0,1.74,.135,.11)])
    loft('얼굴','살',[(0,-.066,1.762,.068,.09),(0,-.05,1.84,.156,.167),
         (0,-.025,2.065,.19,.196),(0,0,2.17,.124,.123)])
    loft('허리띠','가죽',[(0,0,1.11,.27,.198),(0,0,1.235,.232,.172)],12)
    for r,s in [(.077,'금'),(.044,'밤색')]:
        beam('버클',s,(0,-.15,1.17),(0,-.225+r*.25,1.17),r,n=4)
    for side in [-1,1]:
        x=side*.196
        beam('바지','그늘',(side*.128,0,.97),(x,0,.53),.121,.098)
        loft('장화','가죽',[(x,-.052,0,.108,.178),(x,-.057,.079,.12,.193),
             (x,0,.17,.083,.108),(x,0,.415,.11,.115),(x,0,.53,.117,.133)],8)
        beam('장화 단','밤색',(x,0,.437),(x,0,.537),.117,.139)
        if not mage:gem('무릎 받침','밤색',x,-.114,.53,.086,.121)
        # 같은 어깨 축과 팔 길이로 장비 없는 A포즈를 별도 보존한다.
        shoulder=(side*.293,0,1.576)
        elbow=(side*.46,-.035,1.256)
        hand=(side*.637,-.08,.982)
        if armed:
            elbow=(side*.437,-.09,1.247)
            hand=(.63,-.341,1.24) if side==1 else (-.215,-.355,1.19)
            if mage:
                elbow=(side*.514,-.06,1.313)
                hand=(.768,-.209,1.49) if side==1 else (-.736,-.304,1.356)
        beam('소매','자주' if mage else '털',shoulder,elbow,.127,.13 if mage else .092)
        a=V(elbow).lerp(V(hand),.78)
        beam('팔 보호구' if not mage else '넓은 소매','자주' if mage else '가죽',elbow,a,.132 if mage else .104,.225 if mage else .078)
        beam('소매 단','털' if mage else '밤색',a,V(a).lerp(V(hand),.35),.229 if mage else .083)
        beam('손목','살' if mage else '가죽',a,hand,.063)
        loft('손','살' if mage else '밤색',[(hand[0],hand[1],hand[2]+z,w,w) for z,w in [(-.098,.05),(0,.091),(.092,.063)]],7)
        socket('어깨 기준'+str(side),shoulder)
        socket('장비 소켓'+str(side),hand)
        # 큰 머리카락 다발만 잡아 얼굴에 그늘을 남긴다.
        beam('옆머리','백발' if mage else '털',(side*.145,-.128,2.05),(side*.196,-.188,1.824),.081,.057,5)
        beam('옆머리 끝','백발' if mage else '털',(side*.196,-.188,1.842),(side*.156,-.235,1.659 if mage else 1.738),.061,.005,5)
    for i in [-1,0,1]:
        beam('앞머리','털',(.104*i+.042,-.155,2.103),(.113*i-.058,-.229,1.93+.028*i),.082,.004,5)
    for scale,z,shade in [(1,0,'금'),(.99,.031,'자주' if mage else '녹색')]:
        mantle=loft('어깨 덮개',shade,[(0,0,1.536+z,.48*scale,.25*scale),(0,0,1.683+z,.282,.19),(0,0,1.727+z,.151,.13)],12)
        for v in list(mantle.data.vertices)[:12]:
            v.co.z-=.092 if abs(v.co.x)>.22 else -.022
    gem('목 장식','금',0,-.24,1.612,.063,.09)


def ranger():
    loft('후드','녹색',[(0,.052,1.685,.19,.154),(0,.049,1.815,.284,.223),
         (0,.02,2.051,.276,.26),(0,.04,2.196,.19,.20),(0,.264,2.298,.029,.032)])
    for sign in (-1,1):
        pts=[(0,-.258,2.142),(.153*sign,-.234,2.066),(.243*sign,-.167,1.891),(.19*sign,-.095,1.714)]
        for a,b in zip(pts,pts[1:]):beam('후드 테','금',a,b,.024,n=5)
    for sign in [-1,1]:
        panel('갈라진 망토','녹색',[(0,.166,1.64),(sign*.367,.105,1.56),(sign*.424,.254,.962),
            (sign*.518,.374,.364),(sign*.164,.44,.563),(0,.418,.8)],.06)
        beam('망토 단','금',(sign*.518,.396,.364),(sign*.164,.47,.563),.027,n=5)
    panel('덧옷','밤색',[(-.234,-.166,1.13),(.234,-.166,1.13),(.269,-.182,.871),(0,-.216,.73),(-.269,-.182,.871)])
    beam('어깨띠','가죽',(-.144,-.154,1.524),(.156,-.158,1.208),.053,n=4)
    if not armed:return
    beam('화살통','가죽',(-.182,.36,.963),(-.442,.31,1.783),.115,.14)
    beam('통 입구','밤색',(-.426,.31,1.704),(-.453,.305,1.801),.153)
    for i in range(3):
        p=(-.506+i*.083,.305,1.761)
        q=(p[0]-.098,.284,2.08+(i%2)*.057)
        beam('화살','가죽',p,q,.013,n=5)
        beam('화살깃','깃',V(q).lerp(V(p),.42),q,.043,.03,4)
    grip=V((.63,-.341,1.24))
    for sign in [-1,1]:
        parts=[(0,0),(.147,0),(.24,.044),(.51,.179),(.779,.164),(1.005,-.011),(1.133,.029)]
        pts=[grip+V((x,-x*.36,z*sign)) for z,x in parts]
        widths=[.039,.042,.069,.052,.035,.033,.005]
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            beam('장궁','금' if i in [1,3,5] else '가죽',a,b,widths[i],widths[i+1],6)
        beam('활시위','털',pts[-2],grip+V((-.203,.033,0)),.007,n=4)


def caster():
    loft('로브','자주',[(0,0,.169,.56,.347),(0,0,.597,.421,.279),(0,0,1.158,.244,.174)],12)
    loft('금색 옷단','금',[(0,0,.15,.572,.358),(0,0,.2,.561,.35)],12)
    for w,y,shade in [(.143,0,'금'),(.118,-.012,'털')]:
        panel('앞섶',shade,[(-w,-.176+y,1.108),(w,-.176+y,1.108),(w*1.2,-.346+y,.34),
              (0,-.365+y,.192),(-w*1.2,-.346+y,.34)],.018)
    gem('앞섶 마름모','보라',0,-.363,.404,.065,.127)
    loft('백발','백발',[(0,.129,1.548,.267,.118),(0,.107,1.854,.24,.183),(0,.057,2.104,.205,.166)])
    for sign in [-1,1]:
        beam('어깨 머리카락','털',(sign*.176,.05,1.95),(sign*.313,.104,1.431),.103,.016,6)
    brim=loft('모자 챙','금',[(0,0,2.047,.56,.507),(0,0,2.071,.56,.507)],12)
    hat=loft('꺾인 모자','남색',[(0,0,2.067,.57,.51),(0,0,2.111,.373,.34),
         (0,0,2.18,.264,.249),(-.062,.043,2.463,.154,.139),
         (-.218,.062,2.521,.095,.086),(-.386,.007,2.374,.008,.009)],10)
    for v in list(brim.data.vertices)+list(hat.data.vertices)[:20]:
        v.co.z+=.16*v.co.x
    loft('모자 띠','금',[(0,0,2.135,.322,.309),(-.013,0,2.217,.272,.263)])
    gem('모자 추','금',-.386,.007,2.308,.039,.074)
    if not armed:return
    beam('지팡이','가죽',(-.694,-.303,.017),(-.75,-.303,1.954),.039,.048)
    beam('지팡이 고리','금',(-.747,-.303,1.82),(-.751,-.303,1.926),.08,.069,6)
    for sign in [-1,1]:
        a=(-.75,-.303,1.919)
        b=(-.75+sign*.203,-.303,2.164)
        c=(-.75+sign*.149,-.303,2.312)
        beam('수정 받침','가죽',a,b,.046,.034,6)
        beam('받침 끝','금',b,c,.042,.006,6)
    gem('주 수정','수정',-.75,-.303,2.239,.128,.217)
    gem('손 위 수정','수정',.776,-.211,1.721,.077,.134)


for role,mage in [('sniper',False),('mage',True)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    mats={}
    for name,color in palette.items():
        m=bpy.data.materials.new(name)
        rgb=[(int(color[i:i+2],16)/255)**2.2 for i in (0,2,4)]
        m.use_nodes=True
        m.diffuse_color=(*rgb,1)
        m.metallic=.6 if name=='금' else 0
        m.roughness=.38 if name=='금' else .86
        shader=m.node_tree.nodes.get('Principled BSDF').inputs
        shader['Base Color'].default_value=m.diffuse_color
        shader['Metallic'].default_value=m.metallic
        shader['Roughness'].default_value=m.roughness
        mats[name]=m
    for armed in (False,True):
        collection=bpy.data.collections.new('장비 검토' if armed else '공통 A포즈')
        scene.collection.children.link(collection)
        body()
        if mage:caster()
        else:ranger()
        collection.hide_viewport=collection.hide_render=not armed
    folder=ROOT/'assets/characters'/role/'source'
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(role+'_blockout.blend')))
    bpy.ops.object.select_all(action='DESELECT')
    for obj in collection.objects:
        if obj.type=='MESH':obj.select_set(True)
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.object.join()
    joined=bpy.context.object
    def export(suffix):
        bpy.ops.export_scene.gltf(filepath=str(OUT/(role+suffix+'.glb')),use_selection=True,
                                  export_format='GLB',export_animations=False)
    export('_blockout')
    # 원본 면 경계 그대로 겹치는 검수용 와이어를 별도 출력한다.
    for i in range(len(joined.data.materials)):
        joined.data.materials[i]=mats['털']
    joined.data.materials.append(mats['그늘'])
    mod=joined.modifiers.new('면 경계','WIREFRAME')
    mod.thickness=.009
    mod.use_replace=False
    mod.material_offset=len(joined.data.materials)-1
    bpy.ops.object.modifier_apply(modifier=mod.name)
    export('_wire')
