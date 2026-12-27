"""승인된 두 블록아웃을 열어 검토용 세부 조형 사본만 생성한다."""
from pathlib import Path
from math import sin, cos, tau
import bpy
import bmesh
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/character-previews/ranged-refinement'
OUT.mkdir(exist_ok=True)


def material(name, color, metal=0, rough=.82):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*[(int(color[i:i+2], 16)/255)**2.2 for i in (0,2,4)], 1)
    m.metallic, m.roughness = metal, rough
    shader = m.node_tree.nodes.get('Principled BSDF').inputs
    shader['Base Color'].default_value = m.diffuse_color
    shader['Metallic'].default_value = metal
    shader['Roughness'].default_value = rough


def form(name, shade, rings):
    n = len(rings[0])
    last = n*(len(rings)-1)
    faces = [tuple(range(n)), tuple(range(last,last+n))]
    for k in range(0,last,n):
        for i in range(n):
            a,b = k+i,k+(i+1)%n
            faces.append((a,b,b+n,a+n))
    data = bpy.data.meshes.new(name)
    data.from_pydata(sum(rings,[]), [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name,data)
    group.objects.link(obj)
    data.materials.append(bpy.data.materials[shade])
    return obj


def rod(name, shade, a, b, r, t=None, n=7):
    axis = (V(b)-V(a)).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    return form(name, shade, [[V(p)+s*(cos(i*tau/n)*u+sin(i*tau/n)*v)
                for i in range(n)] for p,s in [(a,r),(b,t if t else r)]])


def loft(name, shade, rows, n=10):
    return form(name,shade,[[(x+w*sin(i*tau/n),y-d*cos(i*tau/n),z)
                            for i in range(n)] for x,y,z,w,d in rows])


def cut(name,shade,x,y,z,w,h,d):
    return loft(name,shade,[(x,y,z-h,.002,.002),(x,y,z,w,d),(x,y,z+h,.002,.002)],4)


def color_faces(obj, shade, test):
    obj.data.materials.append(bpy.data.materials[shade])
    for f in obj.data.polygons:
        if test(f):
            f.material_index = len(obj.data.materials)-1


def common():
    for s in (-1,1):
        rod('눈매','먹색',(s*.032,-.219,1.906),(s*.098,-.192,1.911),.006,.009,5)
        rod('눈썹','모래' if mage else '밤색',(s*.031,-.221,1.939 if mage else 1.926),
            (s*.099,-.195,1.943),.007,.009,5)
        rod('눈동자','먹색',(s*.065,-.212,1.91),(s*.066,-.21,1.885),.013,.009)
        cut('눈빛','털',s*.062,-.224,1.902,.004,.005,.004)
        rod('머리 안쪽','모래',(s*.142,-.162,1.986),(s*.127,-.239,1.733),.042,.002,5)
        rod('머리 가닥','털',(s*.199,-.168,1.938),(s*.222,-.244,1.774),.043,.003,5)
        rod('앞머리 결','백발',(s*.072,-.22,2.07),(s*.032-.018,-.249,1.94),.042,.002,5)
        x = s*.196
        loft('장화 밑창','그늘',[(x,-.053,0,.113,.184),(x,-.053,.036,.121,.192)],8)
        if not mage:
            for z,r in [(.205,.099),(.394,.115),(.478,.134)]:
                rod('장화 가죽끈','안장',(x,0,z),(x,0,z+.029),r,r+.003,8)
            cut('무릎 장식','안장',x,-.19,.529,.058,.083,.026)
        for i in range(3):
            cut('허리 징','황동',s*(.094+i*.053),-.192+i*.023,1.17,.012,.012,.014)
    cut('콧날','살',0,-.218,1.864,.027,.05,.04)
    rod('입매','입술',(-.029,-.19,1.816),(.029,-.19,1.816),.006)
    cut('브로치 받침','황동',0,-.266,1.611,.074,.098,.026)
    cut('브로치','수정' if mage else '비취',0,-.288,1.611,.046,.066,.029)
    rod('버클 핀','황동',(-.046,-.222,1.17),(.012,-.222,1.17),.008)
    for o in list(group.objects):
        name = o.name.split('.')[0]
        if name == '손':
            h = sum((v.co for v in o.data.vertices),V((0,0,0)))/len(o.data.vertices)
            s = 1 if h.x>0 else -1
            for j in range(3):
                z = .035-j*.041
                rod('손가락','살' if mage else '안장',h+V((-.045,-.063,z)),h+V((.045,-.063,z-.006)),.026,.021)
            rod('엄지','살' if mage else '밤색',h+V((-s*.057,-.035,.057)),h+V((-s*.071,-.074,.004)),.036,.026)
        if name in ('팔 보호구','넓은 소매'):
            vs = o.data.vertices
            a,b = [sum((v.co for v in list(vs)[i:i+8]),V((0,0,0)))/8 for i in (0,8)]
            for t in (.18,.78,.93):
                r = .14+t*.093 if mage else .111-t*.026
                rod('소매 자수' if mage else '팔 보호대 띠','황동' if t>.9 else ('보라' if mage else '안장'),
                    a.lerp(b,t-.05),a.lerp(b,t+.05),r,r+(.011 if mage else -.002),8)
        if name=='소매 단' and mage:
            color_faces(o,'남색',lambda f: len(f.vertices)>4)
            vs = list(o.data.vertices)
            a,b = [sum((v.co for v in vs[i:i+8]),V((0,0,0)))/8 for i in (0,8)]
            axis = (b-a).normalized()
            form('소매 안감','보라',[[b+(v.co-b)*r+axis*d for v in vs[8:]]
                                   for r,d in [(1,0),(.98,.027),(.8,.027),(.74,.003)]])
        if name=='어깨 덮개' and o.active_material.name!='금':
            color_faces(o,'보라' if mage else '이끼',lambda f: f.index in (3,6,9,12,15,20))
        if name in ('버클','허리띠','장화 단','통 입구','지팡이 고리','모자 띠'):
            mod = o.modifiers.new('모서리 반사','BEVEL')
            mod.width,mod.segments = .008,1


def ranger():
    for o in list(group.objects):
        name = o.name.split('.')[0]
        if name=='후드':
            color_faces(o,'이끼',lambda f: f.index in (13,15,18,21,24,27,30,32,35))
            color_faces(o,'솔잎',lambda f: f.center.z<1.88)
        if name=='갈라진 망토':
            # 양쪽 천의 세로 골을 실제 면으로 나눈다.
            s = 1 if o.data.vertices[1].co.x>0 else -1
            group.objects.unlink(o)
            rings = []
            for k,(z,w,y,depth) in enumerate([(1.61,.355,.264,.018),(1.06,.412,.342,.038),(.79,.46,.451,.045),(.56,.518,.491,.057)]):
                edge = []
                for i in range(9):
                    u = i/8
                    x = w*u if k!=3 else .164+u*.354
                    edge.append((s*x,y-.091*u*u+depth*(i%2),z-(.196*u if k==3 else .04*u)))
                rings.append(edge+[(x,y-.049,z) for x,y,z in reversed(edge)])
            cape = form('망토 주름','녹색',rings)
            color_faces(cape,'솔잎',lambda f: f.index%18 in (3,12,16))
            color_faces(cape,'이끼',lambda f: f.index%18 in (8,11,15))
            for a,b in zip(rings[-1][:8],rings[-1][1:9]):
                rod('망토 금사','금',a,b,.014)
        if name=='망토 단':
            group.objects.unlink(o)
        if name=='장궁':
            vs = o.data.vertices
            a,b = [sum((v.co for v in list(vs)[i:i+6]),V((0,0,0)))/6 for i in (0,6)]
            if (a-b).length>.21:
                r = (vs[0].co-a).length
                rod('장궁 이음쇠','황동',a.lerp(b,-.045),a.lerp(b,.084),r+.007,r+.004,8)
                color_faces(o,'안장' if o.active_material.name=='가죽' else '황동',lambda f:f.index in (3,6))
    for s in (-1,1):
        rod('덧옷 테','안장',(0,-.225,.748),(s*.26,-.196,.88),.018)
        rod('후드 안감','솔잎',(0,-.244,2.115),(s*.149,-.221,2.043),.024)
        for i in range(3):
            x = s*(.224+i*.065)
            rod('잎깃','이끼' if i==1 else '녹색',(x,-.121,1.633-i*.03),(x+s*.082,-.157,1.47-i*.033),.061,.005,5)
        cut('옷단 징','황동',s*.221,-.198,.917,.014,.019,.012)
    cut('후드 장식','황동',0,-.271,2.139,.044,.062,.019)
    for shade,y,w,h in [('금',.324,.093,.165),('솔잎',.341,.065,.12),('비취',.357,.032,.064)]:
        emblem = loft('망토 등 장식',shade,[(0,y+.14*h,1.415-h,.002,.002),
                      (0,y,1.415,w,.022),(0,y-.14*h,1.415+h,.002,.002)],4)
        for v in emblem.data.vertices:
            if v.co.y<y-.02 and abs(v.co.z-1.415)<.001:
                v.co.y-=.04
    cut('후드 원석','비취',0,-.29,2.139,.024,.036,.012)
    loft('허리 주머니','가죽',[(.26,-.074,.871,.083,.06),(.269,-.087,.924,.115,.079),(.25,-.074,1.105,.1,.085)],8)
    loft('덮개','안장',[(.265,-.104,1.004,.114,.079),(.25,-.079,1.115,.11,.087)],8)
    cut('잠금쇠','황동',.265,-.19,1.016,.023,.032,.015)
    if armed:
        a,b = V((-.182,.36,.963)),V((-.442,.31,1.783))
        for t in (.01,.16,.79,.98):
            rod('화살통 테','황동' if t in (.01,.98) else '안장',a.lerp(b,t),a.lerp(b,t+.035),.124+t*.035)
        for i in range(3):
            p = V((-.604+i*.083,.284,2.08+(i%2)*.057))
            for s in (-1,1):
                rod('깃 갈래','깃',p+V((.04,0,-.123)),p+V((s*.05,0,.022)),.018,.021,4)


def caster():
    for o in list(group.objects):
        name = o.name.split('.')[0]
        if name in ('로브','금색 옷단'):
            group.objects.unlink(o)
            rings = []
            rows = [(.17,.552,.345),(.596,.421,.278),(1.15,.243,.172)] if name=='로브' else [(.15,.568,.358),(.202,.553,.35)]
            for z,w,d in rows:
                rings.append([(sin(i*tau/32)*w*(1.05 if i%2 else .972),
                               -cos(i*tau/32)*d*(1.05 if i%2 else .972),z) for i in range(32)])
            skirt = form(name,'자주' if name=='로브' else '금',rings)
            if name=='로브':
                color_faces(skirt,'보라',lambda f: f.index%8 in (3,7))
                color_faces(skirt,'남색',lambda f: f.index%8==4)
        if name in ('주 수정','손 위 수정'):
            group.objects.unlink(o)
            x,y,z,r = (-.75,-.303,2.239,.137) if name=='주 수정' else (.776,-.211,1.721,.081)
            crystal = loft(name,'수정',[(x,y,z+h*r,r*w,r*w) for h,w in
                           [(-1.58,.02),(-.28,1),(.61,.75),(1.58,.018)]],7)
            color_faces(crystal,'보라',lambda f: f.index<9)
            color_faces(crystal,'빛',lambda f: f.index in (9,14,16,17,22))
            color_faces(crystal,'수정빛',lambda f: f.index in (3,8,10,13,19))
        if name=='꺾인 모자':
            color_faces(o,'자주',lambda f: f.index in (13,16,20,23,26,30,33,36))
    for i in range(-3,4):
        x = i*.072
        rod('뒷머리 결','백발' if i%2 else '털',(x*.73,.206,1.976),
            (x,.266-.02*abs(i),1.71),.068,.061,5)
        rod('뒷머리 끝','백발' if i%2 else '털',(x,.266-.02*abs(i),1.73),
            (x*1.33,.254,1.37+.045*(i%3)),.065,.002,5)
    for s in (-1,1):
        rod('앞섶 자수','황동',(0,-.369,.53),(s*.086,-.325,.709),.012,.007)
        rod('앞섶 자수','황동',(s*.086,-.325,.709),(0,-.281,.89),.008,.012)
        cut('마법 인장','보라',0,-.321,.71,.034,.09,.016)
        rod('모자 주름','자주',(s*.21,-.15,2.19),(-.058+s*.077,-.086,2.447),.038,.005,5)
        if armed:
            rod('금속 가지','황동',(-.75,-.343,1.94),(-.75+s*.171,-.342,2.146),.022,.009)
    cut('모자 장식','황동',0,-.302,2.181,.087,.106,.043)
    cut('모자 보석','수정',0,-.336,2.181,.052,.069,.024)
    cut('앞섶 보석','수정',0,-.422,.404,.035,.067,.018)
    if armed:
        for z,r in [(.031,.062),(.107,.051),(1.206,.059),(1.51,.056),(1.76,.067),(1.887,.087)]:
            x = -.694-.029*z
            rod('지팡이 금구','황동',(x,-.303,z),(x,-.303,z+.034),r,r*.95)
        for i in range(5):
            z = .897+i*.065
            rod('지팡이 감개','안장',(-.71,-.303,z),(-.711,-.303,z+.052),.047)
        cut('수정 받침 장식','수정',-.75,-.384,1.899,.04,.062,.021)


for role,mage in [('sniper',False),('mage',True)]:
    folder = ROOT / 'assets/characters' / role / 'source'
    bpy.ops.wm.open_mainfile(filepath=str(folder/(role+'_blockout.blend')),load_ui=False)
    bpy.context.preferences.filepaths.save_version = 0
    material('황동','E7A449',.73,.31)
    material('금','FFCE72',.64,.28)
    material('가죽','542B22',0,.57)
    material('안장','A4532F',0,.64)
    material('밤색','804129',0,.69)
    material('비취','52B897',.18,.22)
    material('모래','C59068')
    material('백발','F5DAB9')
    material('솔잎','354831')
    material('먹색','301C20')
    material('입술','874438')
    material('보라','704988')
    material('자주','553769')
    material('남색','372646')
    material('이끼','798846')
    material('수정','AF60EA',.22,.18)
    material('수정빛','E49BFF',.16,.21)
    material('빛','FFE6FF',.08,.14)
    for armed in (False,True):
        group = bpy.data.collections['장비 검토' if armed else '공통 A포즈']
        common()
        caster() if mage else ranger()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(role+'_refined.blend')),copy=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in group.objects:
        if o.type=='MESH':
            o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    obj = bpy.context.object
    print(role, len(obj.data.vertices), len(obj.data.polygons))
    for suffix in ('_refined','_wire'):
        if suffix=='_wire':
            for i in range(len(obj.data.materials)):
                obj.data.materials[i] = bpy.data.materials['털']
            obj.data.materials.append(bpy.data.materials['그늘'])
            mod = obj.modifiers.new('면 경계','WIREFRAME')
            mod.thickness,mod.use_replace,mod.material_offset = .006,False,len(obj.data.materials)-1
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.export_scene.gltf(filepath=str(OUT/(role+suffix+'.glb')),use_selection=True,
                                  export_format='GLB',export_animations=False)
