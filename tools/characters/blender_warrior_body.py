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
ARMED = '--armed' in sys.argv
VARIANT = 'armed' if ARMED else 'neutral'
OUT = ROOT / 'docs/character-previews/warrior-refinement' / VARIANT
SOURCE = ROOT / f'assets/characters/warrior/source/warrior_{VARIANT}_refined.blend'
FLOOR = 895
UNIT = 2.48 / 724
PALETTE = {
    '피부': 'D99A64', '귓속': 'AB613D', '수염': '79452C', '수염 면': '92583A',
    '금발': 'E9A23D', '금발 끝': 'FFD17A', '털가죽': 'F2DABB', '털 안쪽': 'C69975',
    '튜닉': '943B29', '튜닉 접힘': 'AA4B32', '옷단': 'C89463', '가죽': '633C27',
    '가죽 가장자리': '764A32', '파우치': '855137', '바지': '503525',
    '부츠': '613D2A', '밑창': '513326', '금속': 'C48942',
    '검날': 'B7A18A', '검날 빛면': 'EFE1C9', '검날 옆면': '87715E',
    '방패': '8E372A', '방패 테두리': 'DFC49B', '문장': 'ECB35C',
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


def lock(name, stations, color, axis=(1,0), underside=None):
    """기울어진 능선과 뒤쪽 볼륨을 가진 다섯 면의 단면을 끝으로 모은다."""
    ux,uy=axis
    length=math.hypot(ux,uy)
    ux,uy=ux/length,uy/length
    sections=[]
    for x,y,r,w,d in stations:
        sections.append([(x+ux*a-uy*b, y+uy*a+ux*b, r+drop)
                         for a,b,drop in [(-w,0,0),(-.17*w,-d,-.08*w),
                                          (w,-.12*d,0),(.74*w,.62*d,0),(-.73*w,.68*d,0)]])
    return section_mesh(name,sections,color,lambda _,j: underside if j==3 else None)


def swept_lock(stations,color):
    """옆으로 뻗는 묶은 머리도 진행 방향에 수직인 단면 두께를 유지한다."""
    rings=[]
    for i,(x,y,r,w,d) in enumerate(stations):
        before=Vector(stations[max(0,i-1)][:3])
        after=Vector(stations[min(len(stations)-1,i+1)][:3])
        tangent=(after-before).normalized()
        u=tangent.cross(Vector((0,1,0))).normalized()
        v=tangent.cross(u)
        center=Vector((x,y,r))
        rings.append([tuple(center+u*(w*a)+v*(d*b)) for a,b in
                      [(-.9,-.4),(-.12,-1),(1,-.35),(.75,.68),(-.48,.83)]])
    return section_mesh('띠에서 펼쳐지는 묶은 금발',rings,color)


def make_head():
    # 정면의 광대·눈두덩과 측면 코끝을 한 연결 메시에서 드러낸다.
    rows = [
        (247,0,0,30,51,34), (263,0,0,40,61,40), (276,0,0,43,55,42),
        (287,0,0,43,57,42), (300,0,-1,40,59,40), (311,0,-1,36,60,38),
        (326,0,-3,35,58,34), (340,0,-5,29,53,28), (348,0,-3,17,43,25),
    ]
    def face_planes(i,j,p):
        x,y,row=p
        if j in (1,15) and i in (2,3): y+=7
        if j in (2,14) and i in (3,4): y-=4
        if j in (1,15) and i==4: row-=3
        return x,y,row
    contours('이마 · 광대 · 코 · 턱', rows, '피부', 16, face_planes)
    contours('콧대 · 코끝 · 콧방울',[(267,0,-54,5,6,5),(278,0,-55,6,10,5),
             (292,0,-60,7,16,6),(298,0,-65,11,15,8),(303,0,-62,9,10,8)],'피부',8)
    for side in (-1,1):
        patch_volume('눈두덩 아래의 좁은 그늘',[(side*x,y,r) for x,y,r in
                     [(7,-55,278),(19,-53,275),(29,-45,274),(23,-50,279),(12,-56,281)]],
                     (side*17,-56,278),3,'귓속')
        patch_volume('광대에서 관자놀이로 이어지는 면',[(side*x,y,r) for x,y,r in
                     [(10,-54,285),(25,-48,277),(38,-30,278),(39,-31,296),(23,-51,311),(12,-57,300)]],
                     (side*25,-55,291),8,'피부')
        patch_volume('귀',[(side*x,y,r) for x,y,r in [(38,-14,278),(46,-12,276),(50,-5,286),(49,-4,299),(42,-8,309),(39,-16,300)]],
                     (side*50,-15,291),8,'피부','귓속')
    for side in (-1,1):
        lock('귀밑에서 턱으로 내려오는 수염',[(side*34,-32,284,7,7),(side*34,-39,300,9,10),
             (side*29,-48,321,13,11),(side*20,-55,339,10,9),(side*15,-59,346,2,4)],'수염')
    contours('각진 아래턱과 갈라진 턱수염',[(307,0,-53,27,12,15),(316,0,-51,37,13,17),
             (331,0,-50,38,15,18),(342,0,-50,29,14,14),(346,0,-53,15,12,10)],'수염',10)
    for s in (-1,1):
        lock('턱 중앙에서 갈라지는 수염 능선',[(s*10,-60,321,11,7),(s*15,-63,328,17,10),
             (s*16,-63,340,15,11),(s*12,-60,350,4,6)],'수염')
    for side in (-1,1):
        lock('입가를 감싸는 콧수염',[(side*6,-66,304,6,5),(side*14,-70,308,11,7),
             (side*23,-66,315,10,6),(side*29,-63,323,3,4)],'수염 면')
    # 뒷머리와 헤어라인은 부피가 있는 닫힌 메시로 연결한다.
    contours('두상에 맞춘 뒷머리',[(233,0,5,20,37,29),(244,0,3,36,54,33),
             (258,0,5,45,61,34),(277,0,9,44,53,38),(301,0,12,40,30,41),(312,0,15,28,22,34)],'금발',12,
             lambda i,j,p:(p[0],p[1],p[2]-(23 if i>=4 and j in (0,1,11) else 0)))
    for x,y,w,tip,lean in [(-30,-47,15,274,-16),(-12,-55,19,278,-13),(6,-58,18,270,-8),(26,-53,16,274,-5),(37,-36,11,280,8)]:
        lock('비스듬한 앞머리',[(x+6,y+15,241,w*.6,8),(x+4,y+5,251,w,12),
             (x+lean*.4,y-4,263,w*.84,12),(x+lean,y-8,tip,1.2,2)],'금발 끝',underside='금발')
    for s in (-1,1):
        lock('관자놀이의 옆머리',[(s*34,-17,253,10,11),(s*40,-21,268,12,12),
             (s*41,-26,284,9,8),(s*36,-32,296,1.2,2)],'금발',axis=(.48,s*.87))
    contours('묶음 가죽 띠',[(215,3,11,19,19,14),(220,2,8,24,19,17),(233,0,6,24,19,18)],'가죽',10)
    for x,y,r,w,d in [(-24,23,187,13,13),(6,50,175,17,17),(26,31,171,19,16),
                        (58,67,198,19,15),(47,71,222,16,15),(-24,45,209,12,16)]:
        swept_lock([(2+x*.12,13+y*.09,224,w*.65,d*.72),
             (x*.34,y*.5+5,219+(r-224)*.26,w*1.14,d),(x*.67,y*.78,220+(r-224)*.70,w*.89,d*.80),
             (x,y,r,1.3,2)],'금발 끝' if x in (26,58,-24) else '금발')
    for s in (-1,1):
        lock('뒷머리의 뾰족한 끝',[(s*23,30,266,13,12),(s*28,34,283,17,14),
             (s*32,40,300,13,10),(s*34,50,312,1.2,2)],'금발')
    # 정면에서 오른쪽 한 줄. 각 마디의 능선 방향을 교차시킨다.
    for i in range(6):
        x,y,row=39+i*2,-49-i*8,272+i*18
        swing=(-1)**i
        lock('엇물린 금발 가닥',[(x-4*swing,y+5,row,8,8),(x+3*swing,y-1,row+9,14,12),
             (x+5*swing,y-5,row+16,11,10),(x-4*swing,y-10,row+28,4,5)],
             '금발' if i%2 else '금발 끝',axis=(1,.16*swing))
        lock('뒤로 돌아가는 땋은 가닥',[(x+7*swing,y+4,row+2,6,6),(x-2*swing,y+1,row+13,9,8),
             (x-7*swing,y-3,row+19,7,7),(x+2*swing,y-5,row+26,3,4)],'금발',axis=(1,-.24*swing))
    contours('땋은 머리 매듭',[(382,49,-96,12,11,11),(394,50,-98,11,10,11)],'가죽',9)
    lock('땋은 머리 끝',[(50,-98,391,9,8),(52,-99,405,15,13),(54,-98,418,12,11),
         (48,-99,440,1.6,2)],'금발 끝',underside='금발')


def make_torso():
    rows = [(316,0,-9,44,35,39),(350,0,1,77,51,60),(379,0,0,109,71,77),
            (406,0,1,110,84,86),(437,0,0,102,82,76),(468,0,-2,88,68,66),
            (501,0,-1,80,61,57),(535,0,-1,80,62,54),(570,0,1,90,64,60),(601,0,0,106,64,57)]
    def torso_planes(i,j,p):
        x,y,row=p
        if i in (2,3,4) and j in (1,15):y-=6
        if i in (3,4) and j==0:y+=4
        if i in (4,5) and j in (5,11):row+=5
        if i==1 and j in (0,1,15,2,14):
            row+={0:30,1:22,15:22,2:9,14:9}[j]
            y-=7
        return x,y,row
    torso=contours('이어지는 가슴 · 등 · 복부',rows,'튜닉',16,torso_planes,
             lambda i,j: '피부' if i==0 else '튜닉 접힘' if (i,j) in {(3,1),(3,14),(5,15),(4,7)} else None)
    contours('목과 드러난 승모근',[(324,0,-10,27,38,32),(340,0,-9,43,40,32),(365,0,-9,54,45,38),(383,0,-8,34,47,29)],'피부',12)
    fitted_ribbon('가슴 교차 스트랩',torso,[(-47,-54,356),(-32,-72,382),(-12,-76,403),(8,-77,421),
                  (33,-75,446),(57,-64,470),(72,-42,492),(65,-44,507)], [12,14,14,14,15,15,13,11])
    fitted_ribbon('가슴 주 스트랩',torso,[(-65,-47,507),(-61,-58,490),(-42,-75,469),(-22,-83,450),
                  (0,-82,430),(22,-79,407),(43,-73,382),(50,-61,360)], [13,16,17,18,18,17,16,14],crossing=True)
    fitted_ribbon('등을 지나는 스트랩',torso,[(63,51,361),(62,64,386),(39,74,405),(12,82,431),
                  (-14,78,453),(-41,68,477),(-66,42,505)], [12,14,17,18,17,15,12],rear=True)
    contours('몸통을 감싸는 허리 벨트',[(501,0,0,83,67,59),(506,0,0,85,69,61),
             (530,0,0,85,69,61),(534,0,0,82,66,58)],'가죽',16)
    buckle('테두리가 열린 허리 버클',6,-73,519,52,46,9)
    buckle('가슴 스트랩 버클',-29,-83,390,33,25,5,angle=-.68)
    # 두꺼운 옷단을 앞·뒤로 함께 닫아 옆면에도 천의 겹이 남는다.
    for name,shade,rows,offset in [('밝은 안쪽 옷단','옷단',[557,607,668],0),('붉은 바깥 옷단','튜닉',[540,586,636],6)]:
        sections=[]
        n=24
        for i,row in enumerate(rows):
            ring=[]
            for j in range(n):
                t=math.tau*j/n
                folds=math.sin(3*t+.6)+.55*math.cos(5*t-.2)
                phase=t+(.33 if shade=='튜닉' else 0)
                tips=[23,5,-9,12,-7,18,-3,2,15,-6,18,2,24,-4,6,-8,13,-1,11,0,-7,12,-4,4]
                hem=tips[(j+(3 if shade=='튜닉' else 0))%n]+12*math.cos(phase*2)+6*math.sin(phase*3) if i==2 else 3*folds
                width=[81,103,125][i]+(4 if shade=='튜닉' else 0)
                ring.append((math.sin(t)*(width+i*2*folds),-math.cos(t)*([62,76,86][i]+offset+i*3*folds),row+hem))
            sections.append(ring)
        # 단면 사이를 뒤집어 연결해 내부에 큰 평면 뚜껑을 만들지 않는다.
        skirt=shell(name,sections,shade,13)
    fitted_ribbon('허리 사선 가죽띠',skirt,[(-78,-48,539),(-43,-72,552),(-15,-85,567),
                  (18,-85,584),(48,-79,597),(80,-68,613),(104,-54,626)],[11,13,14,15,15,14,11])
    contours('옷단 위에 매달린 가죽 파우치',[(532,-70,-48,25,13,12),(547,-73,-54,30,18,14),
             (579,-79,-62,32,21,17),(615,-83,-63,32,21,17),(642,-87,-63,30,17,15),(653,-87,-62,24,12,11)],
             '파우치',10,lambda i,j,p:(p[0],p[1]+(p[0]+78)*-.35,p[2]+(4*math.sin(j*1.8) if i==5 else 0)))
    patch_volume('가죽 파우치 덮개',[(-99,-50,532),(-49,-66,532),(-44,-77,548),(-61,-88,568),(-68,-89,564),(-83,-84,577),(-102,-65,559)],
                 (-73,-90,551),9,'파우치','가죽 가장자리')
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


def fitted_ribbon(name, surface, centers, widths, rear=False, crossing=False):
    from mathutils.bvhtree import BVHTree
    hull=BVHTree.FromPolygons([v.co for v in surface.data.vertices], [list(p.vertices) for p in surface.data.polygons])
    sign=1 if rear else -1
    strap=ribbon(name,centers,widths,'가죽',-sign*6,'가죽 가장자리')
    for vertex in strap.data.vertices:
        x,y,z=vertex.co
        index=vertex.index
        center=centers[index//5]
        hit,*_=hull.ray_cast(Vector((x,sign*2,z)),Vector((0,-sign,0)))
        if hit is not None:
            lift=6+ (8*max(0,1-abs(center[2]-425)/44) if crossing else 0)
            vertex.co.y=hit.y+sign*lift*UNIT+(y-center[1]*UNIT)
    strap.data.update()


def make_fur():
    sections=[]
    n=40
    for i,(width,front,back) in enumerate([(49,38,54),(92,62,80),(139,77,103),(162,75,110),(169,72,109)]):
        ring=[]
        for j in range(5,n-4):
            t=math.tau*j/n
            forward=math.cos(t)
            rear=max(0,-forward)
            opening=max(0,forward)**10
            side=abs(math.sin(t))
            baseline=[314,320,341,365,385][i]
            tooth=(9*math.cos(t*13+.4)+6*math.sin(t*7)+3*math.cos(t*3)) if i==4 else 2*math.sin(t*5)
            row=baseline + rear*[-4,2,15,29,43][i] + opening*[30,42,38,20,-44][i] + side*[0,0,0,2,2][i] + tooth*(1-opening)
            radius=1+(.04 if j%2==0 and i>=3 else -.025 if i>=3 else 0)
            ring.append((math.sin(t)*width*radius,-forward*(front if forward>0 else back)*radius,row))
        sections.append(ring)
    shell('목에서 등까지 이어지는 털가죽',sections,'털가죽',15,'털 안쪽',opened=True)
    # 겉층은 안쪽 볼륨과 바깥 끝을 갖는 별도 털 덩어리다.
    # 목의 짧은 결에서 어깨 바깥·등 중앙으로 길고 넓게 퍼지는 두 겹.
    for s in (-1,1):
        for k,(x,y,row,dx,dy,dr,w) in enumerate([(54,-35,322,17,-30,77,22),(78,-34,327,31,-33,82,25),
             (97,-23,333,44,-27,61,24),(103,-7,331,65,-12,40,21),(119,-2,350,56,0,54,24),
             (105,29,333,51,27,42,22),(99,49,342,43,35,69,28),(61,62,335,35,43,82,28),
             (30,68,332,20,45,89,32),(10,69,344,1,49,89,26)]):
            if k==9 and s==-1:continue
            spread=1+.075*s*math.sin(k*2)
            axis=(dy,-s*dx) if dy<0 else (-dy,s*dx)
            lock('어깨와 등으로 포개지는 털 갈래',[(s*x,y,row,w*.58,6),
                 (s*(x+dx*.45),y+dy*.51,row+dr*.34,w,14),(s*(x+dx*.78),y+dy*.82,row+dr*.70,w*.70,11),
                 (s*(x+dx*spread),y+dy*spread,row+dr*spread,1.4,2.2)],'털가죽',axis,'털 안쪽')


def make_limbs():
    for s,label in [(-1,'오른쪽'),(1,'왼쪽')]:
        old_objects=set(active_group.objects)
        def mirrored(rows):return [(r,s*x,d,w,f,b) for r,x,d,w,f,b in rows]
        def arm_planes(i,j,p):
            x,y,row=p
            lateral=(x*s-arm_rows[i][1])/arm_rows[i][3]
            if i in (1,2,3):row+=lateral*9
            if i in (3,4,5) and j in (0,1,11):y-=7;row+=3
            if i in (4,5) and j in (5,6,7):y+=5;row-=4
            if i in (6,7,8):row-=5*lateral
            return x,y,row
        arm_rows=[(374,111,1,31,33,35),(392,122,4,43,42,44),(409,129,4,45,46,47),
                  (425,131,2,38,43,44),(443,136,0,41,47,48),(457,143,-2,39,46,46),
                  (478,152,-3,29,33,39),(490,157,-5,34,37,41),(502,162,-7,38,40,40),
                  (514,164,-10,30,30,29),(538,170,-12,17,18,18)]
        contours(label+' 이어지는 삼각근 · 상완 · 전완',mirrored(arm_rows),'피부',12,arm_planes)
        contours(label+' 전완 가죽 보호대',mirrored([(508,163,-10,37,36,33),(523,169,-11,38,33,34),
                 (548,173,-14,33,30,30),(570,179,-15,31,27,28),(589,179,-16,29,23,25)]),'가죽',10)
        for row,x,width,depth in [(517,168,38,34),(540,174,35,32),(564,179,32,29)]:
            contours(label+' 감긴 가죽 단',mirrored([(row-4,x,-15,width,depth,depth),(row+2,x,-15,width+1,depth+1,depth+1),
                     (row+7,x+1,-16,width-2,depth-2,depth-2)]),'가죽 가장자리',10,
                     lambda _,j,p:(p[0],p[1],p[2]+s*(p[0]-s*x)*.15))
        if ARMED:
            # 팔꿈치 아래의 단면과 보호대를 같은 축으로 굽혀 손목까지 연결한다.
            for obj in set(active_group.objects)-old_objects:
                for v in obj.data.vertices:
                    x,y,z=v.co/UNIT
                    row=FLOOR-z
                    t=max(0,min(1,(row-450)/53))
                    angle=(1.03 if s<0 else -.14)*t*t*(3-2*t)
                    depth=y+6
                    height=row-478
                    v.co=point(x-s*max(0,min(1,height/108))*(10 if s<0 else 24),
                               -6+depth*math.cos(angle)-height*math.sin(angle),
                               478+depth*math.sin(angle)+height*math.cos(angle))
            make_grip(s,label)
        else:
            relaxed_hand(label,mirrored)
        make_boots_and_legs(label,mirrored)


def relaxed_hand(label,mirrored):
    contours(label+' 손바닥과 장갑',mirrored([(581,178,-16,25,22,22),(598,180,-19,26,21,23),
             (616,181,-20,25,21,22),(635,178,-21,20,18,18),(643,174,-25,16,14,15)]),'가죽',10)
    for f,(x,y,row) in enumerate([(191,-13,655),(181,-18,667),(170,-23,669),(160,-27,659)]):
        contours(label+' 손가락 '+str(f+1),mirrored([(628,x,y,6.3,7,6),(row-8,x-2,y-4,5.8,6,6),
                 (row,x-5,y-6,4.8,4.5,4),(row+2,x-6,y-8,3.5,3.5,3)]),'피부',6)
    contours(label+' 분리된 엄지',mirrored([(611,157,-28,9,9,8),(623,149,-35,8,8,7),(641,147,-36,7,6,6),
             (645,151,-37,4,4,4)]),'피부',8)


def make_boots_and_legs(label,mirrored):
    contours(label+' 바지와 무릎 연결부',mirrored([(590,54,0,54,48,55),(630,57,0,53,60,57),
             (660,59,0,58,60,58),(689,59,-1,58,64,59),(714,63,-2,49,54,52),
             (737,66,3,41,47,47),(754,69,5,34,35,34)]),'바지',12,
             lambda i,j,p:(p[0],p[1]+(6 if i in (3,4) and j%3==1 else 0),p[2]+(5 if i in (2,3) and j%4==0 else 0)))
    contours(label+' 부츠 종아리와 발목',mirrored([(726,73,0,36,41,41),(752,75,1,38,41,43),(778,78,5,45,43,50),
             (798,80,7,40,43,46),(818,84,6,33,39,36),(838,90,5,30,34,33),(856,95,4,32,39,37)]),'부츠',12,
             lambda i,j,p:(p[0],p[1]-(4 if j==0 and i in (2,3,4) else 0),p[2]+(5*math.sin(j*.8) if i in (2,3) else 0)))
    contours(label+' 부츠 접힌 윗단',mirrored([(719,70,-1,47,53,51),(729,72,0,48,53,53),(766,74,2,52,53,55)]),'파우치',12,
             lambda i,j,p:(p[0],p[1],p[2]+(-12 if j in (1,8) else 3*math.sin(j*.8)) if i==2 else p[2]))
    contours(label+' 발목에서 꺾이는 발등과 앞코',mirrored([(833,91,5,28,28,35),(847,95,2,32,43,40),
             (861,98,-7,38,58,48),(872,101,-16,43,78,55),(882,102,-18,46,80,60),
             (887,102,-18,46,80,60),(895,102,-18,45,79,59)]),'부츠',12,
             lambda i,j,p:(p[0],p[1],p[2]-(6 if i in (1,2) and j in (0,1,11) else 0)),
             lambda i,j:'밑창' if i==5 else None)


def make_grip(s,label):
    # 손바닥은 자루 뒤에, 네 손가락은 눈앞을 가로질러 안쪽으로 감긴다.
    x,depth,row=(-168,-128,548) if s<0 else (151,3,608)
    palm=[(row-24,x+s*3,depth+15,20,13,18),(row-11,x+s*5,depth+11,23,16,22),
          (row+9,x+s*5,depth+10,23,16,19),(row+24,x+s*5,depth+8,17,13,15)]
    contours(label+' 손잡이를 감싼 손바닥',palm,'가죽',10)
    for j in range(4):
        r=row-14+10*j
        segments=[]
        for ox,dy,dr,w in [(18,6,-2,6),(20,-4,-1,7),(13,-13,0,7),(-2,-16,1,6),(-10,-10,2,5)]:
            segments.append([(x+s*(ox+a),depth+dy+b,r+c) for a,b,c in
                            [(0,-w*.7,-w),(w*.55,-w,0),(0,-w*.6,w),(-w*.4,w*.65,w),(-w*.45,w,-w*.65)]])
        section_mesh(label+' 굽힌 손가락 '+str(j+1),segments,'피부')
    lock(label+' 움켜쥔 엄지',[(x-s*10,depth+3,row-23,8,8),(x-s*16,depth-4,row-15,8,9),
         (x-s*14,depth-12,row-5,7,7),(x-s*8,depth-16,row,4,5)],'피부')


def make_sword():
    # 원화의 따뜻한 밝은 날과 낮은 채도의 넓은 면을 나누는 비대칭 능선.
    def blade_point(u,d,r):
        return (-168+(r-548)*.15+u,-128+(r-548)*.18+d+.65*u,r-.12*u)
    stations=[(493,-29,30),(454,-31,30),(450,-22,30),(445,-32,30),
              (405,-34,31),(401,-25,31),(395,-34,31),(341,-37,33),
              (336,-27,33),(331,-37,33),(301,-39,34),(251,-39,35),(212,-19,32),(174,4,5)]
    sections=[]
    for r,lo,hi in stations:
        mid=-6 if r>=251 else -6+(251-r)*.13
        sections.append([blade_point(u,d,r) for u,d in [(lo,-1),(mid,-10),(hi,-2),(hi-1,4),(mid,9),(lo+1,4)]])
    section_mesh('넓은 단면과 각진 홈을 가진 대검',sections,'검날',
                 lambda _,j:'검날 빛면' if j in (0,5) else '검날 옆면' if j in (2,3) else None)
    for name,rows,shade in [('검의 짙은 가죽 자루',[(487,12,12),(503,14,13),(588,13,12),(605,12,11)],'가죽'),
             ('금빛 칼자루 끝',[(594,16,16),(599,21,18),(612,20,17),(618,13,13)],'문장')]:
        sections=[]
        for r,w,d in rows:
            sections.append([blade_point(w*math.cos(a*math.tau/8),d*math.sin(a*math.tau/8),r) for a in range(8)])
        section_mesh(name,sections,shade)
    guard=[]
    for r,w,d in [(480,47,14),(485,52,18),(504,51,18),(508,45,14)]:
        guard.append([blade_point(u,v,r) for u,v in [(-w+5,-d),(w-5,-d),(w,-d+5),(w,d-5),(w-5,d),(-w+5,d),(-w,d-5),(-w,-d+5)]])
    section_mesh('각면 금빛 가드',guard,'문장')


def make_shield():
    # 방패는 안쪽 손 한 뼘 앞에서 왼팔 바깥으로 돌아가 양쪽 시점에서 면이 보인다.
    def at(u,d,r):
        d+=15*min(1,max(0,(495-r)/60))
        return (165+.75*u+.6614*d,-26+.6614*u-.75*d,r)
    outline=[(0,-141),(63,-116),(98,-83),(96,30),(71,86),(19,147),
             (0,168),(-71,88),(-94,31),(-99,-87),(-53,-116)]
    def layer(scale,depth):
        return [at(u*scale,depth,r*scale+568) for u,r in outline]
    n=len(outline)
    loops=[layer(.93,-11),layer(1,-4),layer(1,7),layer(.87,13)]
    points=[p for ring in loops for p in ring]+[at(0,31,551),at(0,-3,557)]
    faces=[]; accents={}
    for i in range(3):
        for j in range(n):
            k=(j+1)%n
            if i==0:accents[len(faces)]='가죽 가장자리'
            faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    for j in range(n):
        k=(j+1)%n
        accents[len(faces)]='방패'
        faces.append((3*n+j,3*n+k,4*n))
        accents[len(faces)]='가죽'
        faces.append((j,k,4*n+1))
    mesh('상아색 테두리와 굽은 붉은 방패판',points,faces,'방패 테두리',accents)
    # 원화의 네 방향 금색 문장. 중앙을 솟게 하여 화면 축소 시에도 밝은 능선이 남는다.
    shapes=[[(0,-91),(16,-56),(8,-39),(8,-9),(-8,-9),(-8,-39),(-16,-56)],
            [(0,107),(-13,45),(-8,31),(-8,3),(8,3),(8,31),(13,45)],
            [(-57,-13),(-41,-33),(-36,-20),(-3,-20),(-3,-6),(-36,-6),(-41,5)],
            [(57,-13),(41,5),(36,-6),(3,-6),(3,-20),(36,-20),(41,-33)]]
    for poly in shapes+[[(0,-29),(14,-13),(0,8),(-14,-13)]]:
        coords=[]
        for u,r in poly:
            relief=32-.14*abs(u)-.10*abs(r+12)
            coords.append((u,relief,568+r))
        cu=sum(v[0] for v in coords)/len(coords);cr=sum(v[2] for v in coords)/len(coords)
        boundary=[at(*v) for v in coords];inner=[at(u,d-6,r) for u,d,r in coords]
        count=len(coords)
        vertices=boundary+[at(cu,36-.06*abs(cr-555),cr)]+inner
        faces=[(j,(j+1)%count,count) for j in range(count)]
        faces.extend((j,count+1+j,count+1+(j+1)%count,(j+1)%count) for j in range(count))
        faces.append(tuple(range(count+1,2*count+1)))
        mesh('금빛 방패 문장',vertices,faces,'문장')
    contours('방패 안쪽 가죽 손잡이',[(575,151,3,10,9,9),(608,151,3,11,10,10),(642,151,3,10,9,9)],'가죽',8)
    for row in (575,642):
        patch_volume('방패 손잡이 받침',[(149,-23,row-6),(169,-20,row-6),(161,4,row),(145,7,row+6)],
                     (157,-6,row-4),6,'가죽 가장자리')


def equipment_root(group,name,grip):
    parts=list(group.objects)
    root=bpy.data.objects.new(name,None)
    root.empty_display_size=.06
    root.location=point(*grip)
    group.objects.link(root)
    for part in parts:
        part.parent=root
        part.location-=root.location
    return root


def camera_at(yaw, target, scale, elevation=0):
    direction=Vector((math.sin(yaw)*math.cos(elevation),-math.cos(yaw)*math.cos(elevation),math.sin(elevation)))
    camera.location=Vector(target)+direction*7
    camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale


def render(name,yaw,target=(0,0,1.24),scale=2.88,elevation=0,width=560,height=700):
    if '--assets-only' in sys.argv:
        return
    camera_at(yaw,target,scale,elevation)
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)


def export_candidate(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects: obj.select_set(True)
    path=OUT/f'warrior-{VARIANT}.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_animations=False)
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:20+size])
    assert not data.get('skins') and not data.get('animations') and not data.get('images')
    data.setdefault('extras',{}).update(renderScale=.9,approval='외형 검토',variant=VARIANT)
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
scene.view_settings.look='AgX - Medium High Contrast'
M={name:material(name,color) for name,color in PALETTE.items()}
for name,build in [('01 머리와 금발',make_head),('02 몸통과 의상',make_torso),('03 털가죽',make_fur),('04 팔과 하체',make_limbs)]:
    active_group=collection(name)
    build()
mounts=[]
if ARMED:
    for name,build,grip in [('05 검',make_sword,(-168,-128,548)),('06 방패',make_shield,(151,3,608))]:
        active_group=collection(name)
        build()
        mounts.append(equipment_root(active_group,name[3:]+' 손잡이 기준점',grip))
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
    if ARMED and name=='hand':
        target=point(-168,-128,548)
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
    duplicate.location.y-=.0003
render('wire-front',0)
render('wire-quarter',.62)
for duplicate in list(wire.objects):
    temporary_mesh=duplicate.data
    bpy.data.objects.remove(duplicate,do_unlink=True)
    bpy.data.meshes.remove(temporary_mesh)
bpy.data.collections.remove(wire)
data=export_candidate(body+mounts)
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
    'input':'references/characters/'+('warrior_armed_turnaround.png' if ARMED else 'warrior_turnaround.png'),'source_image_px':[1448,1086],
    'orthographic':{'height_px':700,'world_height':2.88,'ground_from_top_px':(1.44+1.24)*700/2.88},
    'mesh':{'vertices':vertices,'triangles':triangles,'objects':len(body),'materials':len({m.name for o in body for m in o.data.materials}),
            'glb_vertices':sum(data['accessors'][p['attributes']['POSITION']]['count'] for m in data['meshes'] for p in m['primitives']),
            'non_manifold_edges':non_manifold,'zero_area_faces':zero_area},
    'scope':'검·방패를 든 정적 자세' if ARMED else '중립 정적 본체',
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
