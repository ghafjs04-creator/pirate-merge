"""재작업한 전사 본체의 승인 자료를 생성한다. Blender 내장 Python에서 실행한다."""
import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/character-previews/warrior-body'
SOURCE = ROOT / 'assets/characters/warrior/source/warrior_body_review.blend'
FLOOR = 895
UNIT = 2.48 / 724
PALETTE = {
    '피부': 'D99A64', '귓속': 'AB613D', '수염': '79452C', '수염 면': '92583A',
    '금발': 'E8AE53', '금발 끝': 'F5C574', '털가죽': 'EBD0A6', '털 안쪽': 'BD895D',
    '튜닉': '943B29', '튜닉 접힘': 'AA4B32', '옷단': 'C89463', '가죽': '633C27',
    '가죽 가장자리': '764A32', '파우치': '855137', '바지': '503525',
    '부츠': '613D2A', '밑창': '513326', '금속': 'C48942',
}


def point(x, depth, row):
    return x * UNIT, depth * UNIT, (FLOOR - row) * UNIT


def material(name, color):
    channels = [int(color[i:i+2], 16)/255 for i in (0, 2, 4)]
    linear = [v/12.92 if v < .04045 else ((v+.055)/1.055)**2.4 for v in channels]
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    result.diffuse_color = (*linear, 1)
    shader = result.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*linear, 1)
    shader.inputs['Roughness'].default_value = .72 if name == '금속' else .92
    return result


def collection(name):
    result = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(result)
    return result


def mesh(name, vertices, polygons, surface, accents=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([point(*p) for p in vertices], [], polygons)
    data.update()
    data.materials.append(M[surface])
    if accents:
        for face, shade in accents.items():
            if M[shade] not in list(data.materials):
                data.materials.append(M[shade])
            data.polygons[face].material_index = list(data.materials).index(M[shade])
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    active_group.objects.link(obj)
    return obj


def section_mesh(name, sections, surface, shade=None):
    n = len(sections[0])
    faces = [tuple(reversed(range(n)))]
    accents = {}
    for row in range(len(sections)-1):
        for j in range(n):
            k = (j+1)%n
            if shade:
                color = shade(row, j)
                if color:
                    accents[len(faces)] = color
            faces.append((row*n+j, row*n+k, (row+1)*n+k, (row+1)*n+j))
    faces.append(tuple(range((len(sections)-1)*n, len(sections)*n)))
    return mesh(name, [v for ring in sections for v in ring], faces, surface, accents)


def contours(name, rows, surface, count=12, sculpt=None, shade=None):
    """각 단면에서 앞·뒤의 볼륨과 외곽을 따로 정한다."""
    sections = []
    for i, (row, x, depth, half_width, front, back) in enumerate(rows):
        ring = []
        for j in range(count):
            angle = math.tau*j/count
            lateral, sagittal = math.sin(angle), -math.cos(angle)
            p = (x + half_width*lateral, depth + sagittal*(front if sagittal < 0 else back), row)
            ring.append(sculpt(i, j, p) if sculpt else p)
        sections.append(ring)
    return section_mesh(name, sections, surface, shade)


def patch_volume(name, boundary, ridge, thickness, shade, underside=None):
    """윤곽과 여러 면이 만나는 능선을 갖춘 닫힌 조각."""
    n = len(boundary)
    vertices = boundary + [ridge] + [(x, y+thickness, row) for x,y,row in boundary]
    faces = [(i, (i+1)%n, n) for i in range(n)]
    faces += [(i,n+1+i,n+1+(i+1)%n,(i+1)%n) for i in range(n)]
    faces.append(tuple(range(n+1,2*n+1)))
    accents = {i:underside for i in range(n,2*n+1)} if underside else None
    return mesh(name, vertices, faces, shade, accents)


def ribbon(name, centers, half_widths, shade, thickness=7, trim=None):
    sections = []
    for i,(x,y,row) in enumerate(centers):
        a = centers[max(0,i-1)]
        b = centers[min(len(centers)-1,i+1)]
        dx, dr = b[0]-a[0], b[2]-a[2]
        length = math.hypot(dx,dr)
        u, v = dr/length*half_widths[i], -dx/length*half_widths[i]
        sections.append([(x-u,y,row-v),(x,y-1.8,row),(x+u,y,row+v),
                         (x+u,y+thickness,row+v),(x-u,y+thickness,row-v)])
    return section_mesh(name, sections, shade, lambda _,j: trim if j in (2,4) else None)


def make_head():
    # 정면의 광대·눈두덩과 측면 코끝을 한 연결 메시에서 드러낸다.
    rows = [
        (247,0,0,30,51,34), (263,0,0,40,61,40), (276,0,0,43,55,42),
        (287,0,0,43,58,42), (300,0,-1,42,70,40), (311,0,-1,38,63,38),
        (326,0,-3,34,58,34), (341,0,-5,25,51,28), (350,0,-3,17,39,25),
    ]
    def face_planes(i,j,p):
        x,y,row=p
        if j in (1,15) and i in (2,3): y+=7
        if j in (2,14) and i in (3,4): y-=4
        if j==0 and i==4: y-=8
        if j in (1,15) and i==4: row-=3
        return x,y,row
    contours('이마 · 광대 · 코 · 턱', rows, '피부', 16, face_planes)
    for side in (-1,1):
        patch_volume('귀',[(side*x,y,r) for x,y,r in [(38,-14,278),(46,-12,276),(50,-5,286),(49,-4,299),(42,-8,309),(39,-16,300)]],
                     (side*50,-15,291),8,'피부','귓속')
    contours('턱수염과 양쪽 볼',[(297,0,-49,33,12,13),(307,0,-52,42,16,10),
             (325,0,-55,41,20,13),(341,0,-58,28,16,13),(350,0,-58,12,8,9)],'수염',12,
             lambda i,j,p:(p[0],p[1]-(4 if j in (1,11) and i in (2,3) else 0),p[2]),
             lambda i,j:'수염 면' if i in (1,2,3) and j in (0,10) else None)
    for side in (-1,1):
        patch_volume('콧수염 면',[(side*x,y,r) for x,y,r in [(0,-72,303),(12,-69,298),(27,-64,308),(35,-62,318),(14,-72,312),(2,-75,309)]],
                     (side*14,-78,306),5,'수염 면')
    # 뒷머리와 헤어라인은 부피가 있는 닫힌 메시로 연결한다.
    contours('두상에 맞춘 뒷머리',[(233,0,5,20,37,29),(244,0,3,36,54,33),
             (258,0,5,45,61,34),(277,0,9,44,53,38),(301,0,12,40,30,41),(312,0,15,28,22,34)],'금발',12,
             lambda i,j,p:(p[0],p[1],p[2]-(23 if i>=4 and j in (0,1,11) else 0)))
    for x,y,w,r,lean in [(-33,-53,13,267,-7),(-15,-62,15,273,-4),(4,-64,17,266,-8),(22,-58,15,273,-8),(36,-47,13,270,3)]:
        patch_volume('이마를 따라 흐르는 앞머리',[(x-w,y+7,r-16),(x-5,y+9,r-29),(x+w,y+7,r-23),(x+w,y,r-5),(x+lean,y-3,r+3),(x-w,y,r+1)],
                     (x,y-10,r-12),13,'금발 끝','금발')
    contours('묶음 가죽 띠',[(215,3,11,19,19,14),(220,2,8,24,19,17),(233,0,6,24,19,18)],'가죽',10)
    for x,depth,row,tip in [(-14,9,203,(-23,17,188)),(0,10,194,(29,33,171)),(21,20,205,(59,64,198)),(16,30,219,(50,67,235)),(-13,21,216,(-27,35,222))]:
        patch_volume('묶은 금발 층',[(x-14,depth-14,224),(x-13,depth-12,row-3),tip,(x+19,depth-4,row+12),(x+14,depth+4,230),(x-6,depth+4,233)],
                     (x+4,depth-20,row+2),25,'금발 끝','금발')
    # 정면에서 오른쪽 한 줄. 각 마디의 능선 방향을 교차시킨다.
    for i,(x,y,row,width) in enumerate([(42,-51,286,10),(43,-55,308,12),(44,-57,330,12),(46,-59,351,12),(48,-61,372,11)]):
        skew = 7 if i%2 else -7
        patch_volume('교차하는 땋은 머리',[(x-width,y,row-13),(x+width*.55,y+4,row-12),(x+width,y,row+1),
                        (x+skew*.55,y-3,row+14),(x-width*.82,y,row+8)],(x+skew,y-11,row+1),13,'금발 끝' if i%2 else '금발','금발')
    contours('땋은 머리 매듭',[(380,48,-60,10,11,10),(396,49,-62,11,10,11)],'가죽',8)
    patch_volume('땋은 머리 끝',[(39,-66,393),(57,-63,394),(64,-62,411),(51,-62,441),(43,-65,432),(34,-64,414)],
                 (51,-75,413),16,'금발 끝','금발')


def make_torso():
    rows = [(316,0,-9,44,35,39),(350,0,1,70,48,54),(379,0,0,102,64,68),
            (406,0,1,100,75,76),(437,0,0,96,75,70),(468,0,-2,86,67,61),
            (501,0,-1,80,62,56),(535,0,-1,80,62,54),(570,0,1,90,64,60),(601,0,0,106,64,57)]
    def torso_planes(i,j,p):
        x,y,row=p
        if i in (2,3,4) and j in (1,15):y-=6
        if i in (3,4) and j==0:y+=4
        if i in (4,5) and j in (5,11):row+=5
        return x,y,row
    contours('이어지는 가슴 · 등 · 복부',rows,'튜닉',16,torso_planes,
             lambda i,j: '튜닉 접힘' if (i,j) in {(3,1),(3,14),(5,15),(4,7)} else None)
    contours('목과 드러난 승모근',[(324,0,-10,27,38,32),(340,0,-9,43,40,32),(365,0,-9,54,45,38),(383,0,-8,34,47,29)],'피부',12)
    ribbon('가슴 주 스트랩',[(-69,-51,489),(-44,-75,463),(0,-82,429),(38,-75,392),(53,-62,367)], [16,18,19,17,14],'가죽',9,'가죽 가장자리')
    ribbon('가슴 교차 스트랩',[(-45,-54,368),(-28,-72,389),(4,-76,413),(38,-77,443),(72,-50,480)], [14,15,14,15,14],'가죽',9,'가죽 가장자리')
    ribbon('등을 지나는 스트랩',[(62,-58,369),(79,12,375),(58,65,405),(4,77,441),(-49,57,482)], [12,13,17,18,13],'가죽',-7,'가죽 가장자리')
    contours('몸통을 감싸는 허리 벨트',[(501,0,0,83,67,59),(506,0,0,85,69,61),
             (530,0,0,85,69,61),(534,0,0,82,66,58)],'가죽',16)
    buckle('테두리가 열린 허리 버클',6,-73,519,52,46,9)
    buckle('가슴 스트랩 버클',-27,-75,400,33,25,5,angle=-.68)
    # 두꺼운 옷단을 앞·뒤로 함께 닫아 옆면에도 천의 겹이 남는다.
    for name,shade,rows,offset in [('밝은 안쪽 옷단','옷단',[557,607,668],0),('붉은 바깥 옷단','튜닉',[540,586,636],6)]:
        sections=[]
        n=24
        for i,row in enumerate(rows):
            ring=[]
            for j in range(n):
                t=math.tau*j/n
                hem=(16 if j%2==0 else -6)+8*math.cos(t*2)+6*math.sin(t*3) if i==2 else 4*math.sin(t*3)
                width=[81,103,125][i]+(4 if shade=='튜닉' else 0)
                ring.append((math.sin(t)*width,-math.cos(t)*([62,76,86][i]+offset),row+hem))
            sections.append(ring)
        # 단면 사이를 뒤집어 연결해 내부에 큰 평면 뚜껑을 만들지 않는다.
        skirt=shell(name,sections,shade,13)
    fitted_ribbon('허리 사선 가죽띠',skirt,[(-78,-48,539),(-43,-72,552),(-15,-85,567),
                  (18,-85,584),(48,-79,597),(80,-68,613),(104,-54,626)],[11,13,14,15,15,14,11])
    patch_volume('가죽 파우치 본체',[(-99,-49,534),(-48,-73,540),(-51,-74,603),(-61,-64,649),(-87,-54,660),(-117,-39,643),(-110,-44,596)],
                 (-82,-78,603),22,'파우치','가죽')
    patch_volume('가죽 파우치 덮개',[(-101,-51,532),(-50,-76,533),(-45,-79,553),(-64,-82,574),(-73,-82,565),(-83,-71,579),(-101,-58,563)],
                 (-73,-86,551),11,'파우치','가죽 가장자리')
    ribbon('등쪽 허리 사선 가죽띠',[(-110,42,620),(-74,67,603),(-25,80,568),(22,74,535)],[11,14,15,12],'가죽',-8,'가죽 가장자리')
    patch_volume('옆으로 이어지는 파우치',[(-43,56,532),(-88,48,534),(-114,24,574),(-115,24,641),(-87,68,654),(-57,74,639)],
                 (-86,83,597),-19,'파우치','가죽')
    patch_volume('후면 파우치 덮개',[(-47,67,532),(-90,54,532),(-109,35,551),(-105,60,574),(-81,78,563),(-63,80,575)],
                 (-84,84,551),-10,'파우치','가죽 가장자리')


def buckle(name, x,y,row,width,height,border,angle=0):
    rings=[]
    for depth,inset in [(y-6,0),(y-6,border),(y+5,border),(y+5,0)]:
        w,h=width/2-inset,height/2-inset
        rings.append([(x+u*math.cos(angle)-v*math.sin(angle),depth,row+u*math.sin(angle)+v*math.cos(angle)) for u,v in [(-w,-h),(w,-h),(w,h),(-w,h)]])
    mesh(name,[p for ring in rings for p in ring],[(i*4+j,i*4+(j+1)%4,((i+1)%4)*4+(j+1)%4,((i+1)%4)*4+j) for i in range(4) for j in range(4)],'금속')


def shell(name, sections, surface, thickness, lining=None, opened=False):
    n=len(sections[0])
    inner=[[(x*.94,y*.93,row-thickness*.25) for x,y,row in ring] for ring in reversed(sections)]
    loops=sections+inner
    faces=[]
    accents={}
    for i in range(len(loops)):
        for j in range(n-1 if opened else n):
            if lining and i>=len(sections)-1:accents[len(faces)]=lining
            a=i*n; b=((i+1)%len(loops))*n;k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if opened:
        faces.extend([tuple(i*n for i in range(len(loops))),
                      tuple(i*n+n-1 for i in reversed(range(len(loops))))])
    return mesh(name,[p for loop in loops for p in loop],faces,surface,accents)


def fitted_ribbon(name, surface, centers, widths):
    from mathutils.bvhtree import BVHTree
    hull=BVHTree.FromPolygons([v.co for v in surface.data.vertices], [list(p.vertices) for p in surface.data.polygons])
    strap=ribbon(name,centers,widths,'가죽',6,'가죽 가장자리')
    for vertex in strap.data.vertices:
        x,y,z=vertex.co
        index=vertex.index
        center=centers[index//5]
        hit,*_=hull.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))
        if hit is not None:
            vertex.co.y=hit.y-2.0*UNIT+(y-center[1]*UNIT)
    strap.data.update()


def make_fur():
    sections=[]
    n=40
    for i,(width,front,back) in enumerate([(49,38,47),(86,59,69),(130,73,96),(155,72,103),(164,72,106)]):
        ring=[]
        for j in range(5,n-4):
            t=math.tau*j/n
            forward=math.cos(t)
            rear=max(0,-forward)
            opening=max(0,forward)**10
            side=abs(math.sin(t))
            baseline=[317,324,343,370,391][i]
            tooth=(15 if j%2==0 else -9)+5*math.sin(t*7) if i==4 else 3*math.sin(t*5)
            row=baseline + rear*[0,6,14,26,36][i] + opening*[30,42,38,20,-44][i] + side*[0,0,0,2,2][i] + tooth*(1-opening)
            radius=1+(.04 if j%2==0 and i>=3 else -.025 if i>=3 else 0)
            ring.append((math.sin(t)*width*radius,-forward*(front if forward>0 else back)*radius,row))
        sections.append(ring)
    shell('목에서 등까지 이어지는 털가죽',sections,'털가죽',15,'털 안쪽',opened=True)
    # 겉층은 안쪽 볼륨과 바깥 끝을 갖는 별도 털 덩어리다.
    for s in (-1,1):
        for x,y,row,dx,dy,dr in [(75,-48,339,37,-21,62),(113,-29,348,53,-9,63),(123,12,353,46,9,43),
                                 (103,54,350,45,24,48),(31,88,366,20,21,63)]:
            attachment_y=y-17 if y>0 else y+15
            patch_volume('털가죽 겹친 큰 갈래',[(s*(x-25),attachment_y,row-11),(s*(x+13),attachment_y,row-8),
                         (s*(x+dx),y+dy,row+dr),(s*(x+dx*.28),y+dy*.7,row+dr-12),(s*(x-19),y-6,row+28)],
                         (s*(x+7),y-13 if y<0 else y+10,row+15),(-12 if y>0 else 12),'털가죽','털 안쪽')


def make_limbs():
    for s,label in [(-1,'오른쪽'),(1,'왼쪽')]:
        def mirrored(rows):return [(r,s*x,d,w,f,b) for r,x,d,w,f,b in rows]
        def arm_planes(i,j,p):
            x,y,row=p
            if i in (2,3) and j in (0,1,11):y-=5
            if i in (4,5) and j in (3,9):row+=6
            return x,y,row
        contours(label+' 이어지는 삼각근 · 상완 · 전완',mirrored([(381,109,2,31,30,32),(401,121,4,39,39,41),
                 (431,128,1,38,41,43),(457,139,-2,35,40,43),(478,150,-6,28,35,37),
                 (499,157,-8,36,40,41),(514,164,-10,31,31,29),(540,170,-12,18,18,19)]),
                 '피부',12,arm_planes)
        contours(label+' 전완 가죽 보호대',mirrored([(508,163,-10,37,36,33),(523,169,-11,38,33,34),
                 (548,173,-14,33,30,30),(570,179,-15,31,27,28),(589,179,-16,29,23,25)]),'가죽',10)
        for row,x,width,depth in [(517,168,38,34),(540,174,35,32),(564,179,32,29)]:
            contours(label+' 감긴 가죽 단',mirrored([(row-4,x,-15,width,depth,depth),(row+2,x,-15,width+1,depth+1,depth+1),
                     (row+7,x+1,-16,width-2,depth-2,depth-2)]),'가죽 가장자리',10,
                     lambda _,j,p:(p[0],p[1],p[2]+s*(p[0]-s*x)*.15))
        contours(label+' 손바닥과 장갑',mirrored([(581,178,-16,25,22,22),(598,180,-19,26,21,23),
                 (616,181,-20,25,21,22),(635,178,-21,20,18,18),(643,174,-25,16,14,15)]),'가죽',10)
        for f,(x,y,row) in enumerate([(191,-13,655),(181,-18,667),(170,-23,669),(160,-27,659)]):
            contours(label+' 손가락 '+str(f+1),mirrored([(628,x,y,6.3,7,6),(row-8,x-2,y-4,5.8,6,6),
                     (row,x-5,y-6,4.8,4.5,4),(row+2,x-6,y-8,3.5,3.5,3)]),'피부',6)
        contours(label+' 분리된 엄지',mirrored([(611,157,-28,9,9,8),(623,149,-35,8,8,7),(641,147,-36,7,6,6),
                 (645,151,-37,4,4,4)]),'피부',8)
        contours(label+' 바지와 무릎 연결부',mirrored([(590,54,0,54,48,55),(630,57,0,53,60,57),
                 (660,59,0,58,60,58),(689,59,-1,58,64,59),(714,63,-2,49,54,52),
                 (737,66,3,41,47,47),(754,69,5,34,35,34)]),'바지',12,
                 lambda i,j,p:(p[0],p[1]+(6 if i in (3,4) and j%3==1 else 0),p[2]+(5 if i in (2,3) and j%4==0 else 0)))
        contours(label+' 부츠 종아리와 발목',mirrored([(726,73,0,44,51,50),(752,75,1,45,47,48),(783,78,3,41,43,43),
                 (812,82,5,35,42,40),(841,91,6,32,36,36),(856,98,4,33,40,40)]),'부츠',12)
        contours(label+' 부츠 접힌 윗단',mirrored([(719,70,-1,47,53,51),(729,72,0,49,53,53),(766,74,2,46,49,49)]),'파우치',10,
                 lambda i,j,p:(p[0],p[1],p[2]+(7 if j%3==0 else -4) if i==2 else p[2]))
        contours(label+' 발등에서 넓어지는 앞코',mirrored([(835,91,5,29,30,35),(847,97,-1,33,43,44),
                 (867,100,-13,43,69,54),(884,101,-18,46,77,61),(895,101,-18,46,77,61)]),'부츠',12,
                 lambda i,j,p:(p[0],p[1],p[2]-(4 if i==2 and j in (1,11) else 0)),
                 lambda i,j:'밑창' if i==3 else None)


def camera_at(yaw, target, scale, elevation=0):
    direction=Vector((math.sin(yaw)*math.cos(elevation),-math.cos(yaw)*math.cos(elevation),math.sin(elevation)))
    camera.location=Vector(target)+direction*7
    camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale


def render(name,yaw,target=(0,0,1.24),scale=2.88,elevation=0,width=560,height=700):
    camera_at(yaw,target,scale,elevation)
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)


def export_candidate(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects: obj.select_set(True)
    path=OUT/'warrior-body-review.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_animations=False)
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:20+size])
    assert not data.get('skins') and not data.get('animations') and not data.get('images')
    data.setdefault('extras',{}).update(renderScale=.9,approval='본체 비율 및 실루엣 검토')
    header=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    binary=raw[20+size:]
    path.write_bytes(struct.pack('<III',0x46546C67,2,20+len(header)+len(binary))+struct.pack('<II',len(header),0x4E4F534A)+header+binary)
    return data


OUT.mkdir(parents=True,exist_ok=True)
SOURCE.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=8
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=True
scene.world=bpy.data.worlds.new('중립 환경광')
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.50,.47,.42,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.42
scene.view_settings.view_transform='AgX'
M={name:material(name,color) for name,color in PALETTE.items()}
for name,build in [('01 머리와 금발',make_head),('02 몸통과 의상',make_torso),('03 털가죽',make_fur),('04 팔과 하체',make_limbs)]:
    active_group=collection(name)
    build()
body=[obj for obj in scene.objects if obj.type=='MESH']
studio=collection('검수 카메라와 조명')
camera=bpy.data.objects.new('중립 자세 검수 카메라',bpy.data.cameras.new('정사영'))
studio.objects.link(camera)
camera.data.type='ORTHO'
scene.camera=camera
for name,xyz,energy,size in [('주광',(-3,-4,6),570,4),('보조광',(4,-3,3),270,4),('후면광',(-1,4,4),550,4)]:
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=energy
    lamp.shape='DISK'
    lamp.size=size
    obj=bpy.data.objects.new(name,lamp)
    studio.objects.link(obj)
    obj.location=xyz
    obj.rotation_euler=(Vector((0,0,1.2))-obj.location).to_track_quat('-Z','Y').to_euler()

views=[('front',0),('left',math.pi/2),('back',math.pi),('right',-math.pi/2),
       ('front-left',math.pi/4),('front-right',-math.pi/4),('back-left',3*math.pi/4),('back-right',-3*math.pi/4)]
for name,yaw in views[:2] if '--draft' in sys.argv else views:
    render(name,yaw)
if '--draft' in sys.argv:
    sys.exit(0)

for name,yaw,target,scale in [('head',.35,point(0,0,260),.87),('fur',2.40,point(0,16,365),1.42),
                               ('hand',-.7,point(-177,-19,610),.64),('costume',.38,point(0,0,506),1.34),
                               ('boots',.68,point(0,0,772),1.02)]:
    render(name,yaw,target=target,scale=scale,width=560,height=560)
clay=material('검수용 클레이','B6AAA4')
scene.view_layers[0].material_override=clay
render('clay-front',0)
render('clay-quarter',.62)
scene.view_layers[0].material_override=None
ink=material('면 경계','28292B')
wire=collection('와이어 검수')
for obj in body:
    duplicate=obj.copy()
    duplicate.data=obj.data.copy()
    duplicate.data.materials.clear()
    duplicate.data.materials.append(ink)
    for polygon in duplicate.data.polygons:polygon.material_index=0
    wire.objects.link(duplicate)
    mod=duplicate.modifiers.new('실제 면 경계','WIREFRAME')
    mod.thickness=.0035
    mod.use_replace=True
    duplicate.location.y=-.0003
render('wire-front',0)
render('wire-quarter',.62)
wire.hide_render=True
scene.view_layers[0].layer_collection.children[wire.name].hide_viewport=True
data=export_candidate(body)
triangles=0
vertices=0
non_manifold=0
zero_area=0
for obj in body:
    obj.data.calc_loop_triangles()
    triangles+=len(obj.data.loop_triangles)
    vertices+=len(obj.data.vertices)
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    non_manifold+=sum(not edge.is_manifold for edge in bm.edges)
    zero_area+=sum(face.calc_area()<1e-10 for face in bm.faces)
    bm.free()
report={
    'status':'비율·실루엣 승인 대기','blender':bpy.app.version_string,
    'input':'references/characters/warrior_turnaround.png','source_image_px':[1448,1086],
    'orthographic':{'height_px':700,'world_height':2.88,'ground_from_top_px':(1.44+1.24)*700/2.88},
    'mesh':{'vertices':vertices,'triangles':triangles,'objects':len(body),'materials':len({m.name for o in body for m in o.data.materials}),
            'glb_vertices':sum(data['accessors'][p['attributes']['POSITION']]['count'] for m in data['meshes'] for p in m['primitives']),
            'non_manifold_edges':non_manifold,'zero_area_faces':zero_area},
    'scope':'중립 정적 본체. 리깅·애니메이션·무기·방패는 제외',
}
assert non_manifold==0 and zero_area==0,report['mesh']
(OUT/'model-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
camera_at(.55,(0,0,1.24),2.88,.16)
scene.render.filepath='//warrior-preview.png'
scene['검수 상태']='비율과 실루엣 승인 대기'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
print(json.dumps(report,ensure_ascii=False))
