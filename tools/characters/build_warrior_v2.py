"""전사 V2의 수정 가능한 제작 원본. 외부 패키지 없이 메시·스킨·클립을 재생성한다.
python tools/characters/build_warrior_v2.py && python tools/characters/bundle_models.py
기존 warrior_animated.glb 및 prototype.glb는 읽거나 덮어쓰지 않는다.
"""
import json
import math
import struct
from pathlib import Path
from build_models import Model

ROOT = Path(__file__).resolve().parents[2]
SKIN, SKIN_SHADE = '#C8956D', '#AD7854'
LEATHER, DARK, RED = '#855033', '#493429', '#943F2D'
GOLD, CLOTH, EDGE = '#BE9551', '#E3D0A9', '#B8B19B'
HAIR, HAIR_LIGHT, BEARD = '#DDA64D', '#EBC06A', '#775035'

# 공통 관절. 위치는 발바닥 원점의 바인드 포즈 월드 좌표다.
BONES = [
    ('골반',None,(0,1.00,0)),('척추',0,(0,1.20,0)),('가슴',1,(0,1.48,0)),
    ('목',2,(0,1.74,0)),('머리',3,(0,1.98,.015)),
    ('오른어깨',2,(-.38,1.64,0)),('오른팔',5,(-.49,1.58,0)),
    ('오른팔꿈치',6,(-.78,1.40,.07)),('오른손',7,(-.83,1.76,.15)),
    ('왼어깨',2,(.38,1.64,0)),('왼팔',9,(.49,1.58,0)),
    ('왼팔꿈치',10,(.69,1.30,.06)),('왼손',11,(.65,1.05,.28)),
    ('오른허벅지',0,(-.24,.98,0)),('오른무릎',13,(-.28,.53,.025)),
    ('오른발',14,(-.32,.13,.035)),('왼허벅지',0,(.24,.98,0)),
    ('왼무릎',16,(.28,.53,.025)),('왼발',17,(.32,.13,.035)),
    ('허리 겹옷',0,(0,1.0,.10)),
]


class WarriorV2(Model):
    def __init__(self):
        super().__init__('warrior_v2')
        self.binding = 0

    def part(self, name, color, vertices, faces, group='본체'):
        # 오목한 털단·땋은 머리·방패 문양도 실루엣을 보존하도록 귀 자르기 삼각분할.
        triangles=[]
        for face in faces:
            polygon=list(face)
            normal=[sum((vertices[a][(k+1)%3]-vertices[b][(k+1)%3])*(vertices[a][(k+2)%3]+vertices[b][(k+2)%3]) for a,b in zip(face,face[1:]+face[:1])) for k in range(3)]
            axis=max(range(3),key=lambda k:abs(normal[k]));axes=[k for k in range(3) if k!=axis]
            point=lambda i:[vertices[i][k] for k in axes]
            def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            signed=sum(point(a)[0]*point(b)[1]-point(b)[0]*point(a)[1] for a,b in zip(face,face[1:]+face[:1]));sign=1 if signed>=0 else -1
            while len(polygon)>3:
                found=False
                for j,index in enumerate(polygon):
                    previous=polygon[j-1];following=polygon[(j+1)%len(polygon)]
                    a,b,c=point(previous),point(index),point(following)
                    if sign*turn(a,b,c)<=1e-10:continue
                    def inside(p):return all(sign*v>=-1e-10 for v in [turn(a,b,p),turn(b,c,p),turn(c,a,p)])
                    if any(inside(point(v)) for v in polygon if v not in [previous,index,following]):continue
                    triangles.append([previous,index,following]);polygon.pop(j);found=True;break
                if not found:
                    triangles.extend([[polygon[0],polygon[i],polygon[i+1]] for i in range(1,len(polygon)-1)]);polygon=[];break
            if len(polygon)==3:triangles.append(polygon)
        super().part(name,color,vertices,triangles,group)
        self.parts[-1]['binding'] = self.binding

    def bind(self, bone):
        self.binding = bone


def geometry():
    m = WarriorV2()
    def tube(name,color,points,radii,sides=10,group='본체'):
        # 자세에 맞춘 연속 단면. 굽힌 팔과 근육의 볼륨을 한 메시로 연결한다.
        vertices=[]
        for j,p in enumerate(points):
            a=points[max(0,j-1)];b=points[min(len(points)-1,j+1)]
            d=[b[k]-a[k] for k in range(3)];length=math.sqrt(sum(x*x for x in d));d=[x/length for x in d]
            right=[d[1],-d[0],0];length=math.hypot(*right);right=[x/length for x in right]
            up=[d[1]*right[2]-d[2]*right[1],d[2]*right[0]-d[0]*right[2],d[0]*right[1]-d[1]*right[0]]
            r=radii[j];r=(r,r) if isinstance(r,(int,float)) else r
            for i in range(sides):
                angle=math.tau*i/sides
                vertices.append([p[k]+r[0]*math.cos(angle)*right[k]+r[1]*math.sin(angle)*up[k] for k in range(3)])
        faces=[list(reversed(range(sides))),list(range((len(points)-1)*sides,len(points)*sides))]
        for j in range(len(points)-1):
            for i in range(sides):faces.append([j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i])
        m.part(name,color,vertices,faces,group)
    def body_weights(p):
        w=max(0,min(1,(p[1]-1.08)/.38));return [(0,1-w),(2,w)]
    m.bind(body_weights)
    m.loft('가죽 갑옷과 연결된 몸통',LEATHER,[(0,.96,0,.31,.20),(0,1.13,0,.33,.22),
           (0,1.32,0,.41,.24),(0,1.53,0,.45,.24),(0,1.67,0,.36,.20),(0,1.72,0,.19,.15)],12,'본체')
    m.bind(2)
    # 가죽 갑옷의 전면은 별도 재단 면으로 두께와 가슴의 입체 볼륨을 만든다.
    m.part('적갈색 가죽 흉부의 재단 면',RED,
        [[-.36,1.58,.20],[0,1.65,.25],[.36,1.58,.20],[-.34,1.32,.245],[0,1.37,.29],[.34,1.32,.245],[-.25,1.09,.21],[0,1.11,.25],[.25,1.09,.21]],
        [[0,1,4,3],[1,2,5,4],[3,4,7,6],[4,5,8,7]],'의상')
    m.beam('노출된 목',SKIN,[0,1.64,0],[0,1.84,.005],.14,.15,10,'본체')
    # 비대칭 교차 스트랩은 가죽 갑옷의 표면을 따라 재단한다.
    m.panel('가슴 주 스트랩',DARK,[[-.32,1.07,.26],[-.43,1.17,.24],[.28,1.70,.20],[.38,1.63,.23]],.055)
    m.panel('반대쪽 가슴 스트랩',LEATHER,[[-.39,1.58,.23],[-.32,1.66,.21],[.34,1.16,.26],[.26,1.08,.27]],.045)
    m.panel('가슴 스트랩 금속 버클',GOLD,[[-.09,1.48,.31],[-.04,1.43,.32],[.08,1.55,.28],[.03,1.60,.27]],.035)
    m.panel('버클 안 가죽',DARK,[[-.055,1.485,.337],[-.035,1.465,.34],[.045,1.55,.30],[.025,1.57,.295]],.012)
    for side,upper,elbow,hand in [(-1,6,7,8),(1,10,11,12)]:
        shoulder=list(BONES[upper][2]);joint=list(BONES[elbow][2]);wrist=list(BONES[hand][2])
        def mix(a,b,t):return [a[k]*(1-t)+b[k]*t for k in range(3)]
        def arm_weights(p,u=upper,e=elbow,a=shoulder,b=joint,c=wrist):
            def projection(v,x,y):
                d=[y[k]-x[k] for k in range(3)];t=max(0,min(1,sum((v[k]-x[k])*d[k] for k in range(3))/sum(q*q for q in d)))
                point=mix(x,y,t);return sum((v[k]-point[k])**2 for k in range(3)),t
            d,t=projection(p,a,b);f,s=projection(p,b,c)
            weight=.5*max(0,min(1,(t-.62)/.38)) if d<f else .5+.5*max(0,min(1,s/.38))
            return [(u,1-weight),(e,weight)]
        m.bind(arm_weights)
        points=[shoulder,mix(shoulder,joint,.32),mix(shoulder,joint,.70),joint,mix(joint,wrist,.23),mix(joint,wrist,.7),wrist]
        tube('연결된 굵은 팔과 팔꿈치',SKIN,points,[(.20,.19),(.215,.20),(.185,.17),(.15,.145),(.175,.16),(.145,.13),(.11,.105)],10)
        m.bind(elbow)
        tube('두꺼운 가죽 팔 보호구',DARK,[mix(joint,wrist,.37),mix(joint,wrist,.57),mix(joint,wrist,.84)],[.182,.174,.138],8,'의상')
        tube('팔 보호구 가죽 띠',LEATHER,[mix(joint,wrist,.40),mix(joint,wrist,.48)],[.185,.182],8,'의상')
        m.bind(hand)
        m.ellipsoid('주먹의 면과 손등',SKIN,[wrist[0],wrist[1],wrist[2]+.02],[.13,.115,.115],8,3,'장비')
        # 털은 둥근 구 대신 찢어진 재단 윤곽과 세 겹의 각진 덩어리를 쓴다.
        m.bind(5 if side<0 else 9)
        m.loft('털 어깨의 두꺼운 윗면',CLOTH,[(side*.40,1.57,-.01,.28,.24),(side*.40,1.69,-.02,.31,.26),(side*.36,1.78,-.025,.18,.19)],10)
        for i in range(5):
            x=side*(.17+i*.105);y=1.62-(i%2)*.035
            m.part('어깨 털의 앞쪽 각진 갈래',CLOTH,
                [[x-side*.085,y+.09,.15],[x+side*.09,y+.075,.15],[x+side*.13,y-.09,.19],
                 [x+side*.055,y-.03,.23],[x-side*.045,y-.16,.20],[x-side*.065,y+.015,.25],[x,y+.07,.26]],
                [[0,1,6],[1,2,3,6],[3,4,5,6],[5,0,6]],'의상')
        for i in range(3):
            x=side*(.21+i*.15)
            m.panel('어깨 털 뒤 겹침',CLOTH,[[x-.10,1.72,-.18],[x+.10,1.70,-.18],[x+.11,1.53,-.23],[x,1.56,-.26],[x-.07,1.48,-.23]],.035)
    # 레퍼런스의 넓고 각진 얼굴. 눈·입의 세부 묘사는 생략한다.
    m.bind(4)
    m.loft('각진 머리',SKIN,[(0,1.78,.03,.13,.12),(0,1.86,.03,.205,.175),(0,2.05,.025,.205,.18),(0,2.16,.01,.155,.14)],8,'본체')
    m.part('코의 간결한 면',SKIN_SHADE,[[-.045,1.99,.19],[.045,1.99,.19],[.035,1.91,.25],[-.035,1.91,.25],[0,2.005,.22]],[[0,4,3],[4,1,2,3],[3,2,1,0]],'본체')
    m.loft('덩어리로 재단한 금발 머리',HAIR,[(0,2.05,-.025,.215,.19),(0,2.18,-.04,.21,.19),(0,2.24,-.05,.145,.14)],10)
    vertices=[]
    for y,rx,rz in [(1.87,.18,.165),(2.015,.225,.20),(2.17,.21,.19)]:
        for i in range(9):
            angle=math.pi+math.pi*i/8
            vertices.append([rx*math.cos(angle),y-(.035 if i%2 and y<1.9 else 0),-.025+rz*math.sin(angle)])
    m.part('뒤통수와 목덜미의 각진 금발',HAIR,vertices,[[j*9+i,j*9+i+1,(j+1)*9+i+1,(j+1)*9+i] for j in range(2) for i in range(8)],'의상')
    m.panel('각진 앞머리',HAIR_LIGHT,[[-.235,2.11,.10],[-.16,2.21,.15],[.02,2.23,.19],[.20,2.16,.13],[.23,2.08,.13],[.12,2.09,.22],[.055,2.045,.225],[-.02,2.105,.23],[-.10,2.07,.22],[-.15,2.115,.22]],.065)
    m.loft('뒤로 모은 머리 매듭',DARK,[(0,2.20,.08,.105,.095),(0,2.27,.075,.10,.09)],8)
    # 위로 모인 머리 끝은 서로 다른 면을 가진 커스텀 쐐기다.
    for i,(x,z,dx,dy) in enumerate([(-.075,.08,-.09,.17),(0,.07,.08,.23),(.07,.09,.21,.12)]):
        m.part('묶은 금발의 각진 끝',HAIR_LIGHT if i==1 else HAIR,
            [[x-.07,2.24,z-.07],[x+.07,2.24,z-.06],[x+.08,2.27,z+.06],[x-.06,2.27,z+.07],
             [x+dx,2.27+dy,z-.035],[x+dx+.06,2.24+dy,z+.04]],
            [[0,1,4],[1,2,5,4],[2,3,5],[3,0,4,5],[0,3,2,1]],'의상')
    m.loft('각진 수염 바탕',BEARD,[(0,1.65,.12,.08,.11),(0,1.76,.115,.15,.16),(0,1.87,.11,.155,.15),(0,1.91,.10,.12,.13)],8)
    for side in [-1,1]:
        m.panel('수염의 갈라진 면',BEARD,[[side*.02,1.91,.245],[side*.13,1.88,.225],[side*.13,1.75,.25],[side*.07,1.66,.235],[side*.015,1.72,.27]],.035)
        m.panel('각진 구레나룻',HAIR,[[side*.16,2.09,.12],[side*.23,2.08,.08],[side*.22,1.86,.12],[side*.16,1.80,.15]],.045)
        for j in range(5):
            y=1.99-j*.085;x=side*(.205+.012*math.sin(j*2))
            m.loft('땋은 금발의 교차 마디',HAIR_LIGHT if j%2==0 else HAIR,
                [(x,y-.10,.17,.035,.04),(x+side*.015,y-.05,.17,.064,.055),(x,y,.16,.038,.04)],6)
        m.loft('땋은 머리 가죽 매듭',DARK,[(side*.20,1.53,.17,.045,.044),(side*.20,1.59,.17,.048,.045)],6)
        m.part('땋은 머리 끝',HAIR_LIGHT,[[side*.16,1.54,.14],[side*.24,1.54,.14],[side*.25,1.42,.17],[side*.20,1.46,.23],[side*.16,1.45,.20]],[[0,1,3],[1,2,3],[2,4,3],[4,0,3],[0,4,2,1]],'의상')
    m.bind(0)
    m.loft('넓은 가죽 벨트',DARK,[(0,.98,0,.335,.225),(0,1.105,0,.337,.228)],12)
    m.panel('금속 허리 버클',GOLD,[[-.105,.965,.25],[.105,.965,.25],[.105,1.12,.25],[-.105,1.12,.25]],.045)
    m.panel('버클 안쪽',DARK,[[-.06,.995,.282],[.06,.995,.282],[.06,1.09,.282],[-.06,1.09,.282]],.018)
    m.bind(19)
    m.panel('적갈색 허리 겹옷',RED,[[-.28,.99,.22],[.28,.99,.22],[.31,.66,.25],[.19,.69,.28],[.12,.49,.26],[.01,.57,.29],[-.10,.50,.27],[-.21,.64,.26],[-.30,.60,.24]],.055)
    for side in [-1,1]:
        m.panel('허리 안쪽 털단',CLOTH,[[side*.05,.62,.30],[side*.22,.70,.29],[side*.22,.55,.31],[side*.17,.59,.32],[side*.11,.45,.32],[side*.07,.52,.33]],.03)
        for j in range(3):
            x=side*(.24+j*.085);z=.15-j*.11
            m.panel('겹친 가죽 허리 보호구',LEATHER if j%2 else DARK,[[x-side*.08,1.01,z],[x+side*.08,.98,z],[x+side*.13,.70-j*.04,z+.04],[x+side*.04,.63-j*.04,z+.08],[x-side*.055,.72,z+.07]],.065)
        m.panel('허리 보호구의 가죽 덧댐',LEATHER,[[side*.23,.94,.21],[side*.34,.91,.20],[side*.40,.69,.24],[side*.29,.67,.26]],.045)
    # 다리는 넓은 자세와 묵직한 가죽 부츠 실루엣을 유지한다.
    for side,thigh,knee,foot in [(-1,13,14,15),(1,16,17,18)]:
        x=side*.24
        def leg_weights(p,t=thigh,k=knee):
            w=max(0,min(1,(.64-p[1])/.20));return [(t,1-w),(k,w)]
        m.bind(leg_weights)
        m.loft('연결된 가죽 바지',DARK,[(side*.31,.19,.03,.125,.12),(side*.29,.45,.025,.16,.14),
               (side*.27,.58,.01,.18,.155),(side*.24,.81,0,.205,.18),(x,.99,0,.19,.17)],10,'본체')
        m.bind(thigh)
        m.panel('허벅지 가죽의 각진 겹침',LEATHER,[[side*.08,.86,.17],[side*.36,.87,.14],[side*.43,.63,.16],[side*.34,.57,.23],[side*.15,.65,.23]],.055)
        m.bind(knee)
        m.loft('무릎 가죽 띠',LEATHER,[(side*.29,.43,.025,.172,.16),(side*.28,.57,.025,.18,.16)],8)
        m.panel('무릎 보호구 재단 끝',DARK,[[side*.13,.50,.19],[side*.41,.50,.17],[side*.43,.40,.19],[side*.34,.43,.21],[side*.27,.37,.22],[side*.16,.42,.21]],.04)
        m.loft('정강이 가죽 부츠',DARK,[(side*.32,.10,.045,.145,.14),(side*.31,.29,.03,.158,.155),(side*.30,.44,.025,.15,.14)],8)
        m.bind(foot)
        m.loft('넓은 각진 부츠 발',DARK,[(side*.32,.015,.10,.17,.255),(side*.32,.10,.10,.17,.25),(side*.32,.20,.045,.13,.16)],8)
        m.panel('부츠 앞 가죽 면',LEATHER,[[side*.17,.12,.29],[side*.46,.12,.29],[side*.44,.19,.18],[side*.20,.19,.18]],.018)
    # 대검은 손잡이·가드·날이 독립 부품이며 날 중앙에 실제 돌출 능선을 둔다.
    m.bind(8)
    axis=[.866,.5,0];perp=[-.5,.866,0];guard=[-.59,1.90,.15]
    def at(t,u=0,z=0):return [guard[k]+axis[k]*t+perp[k]*u+(z-.18*max(0,t) if k==2 else 0) for k in range(3)]
    m.beam('대검 가죽 손잡이',DARK,at(-.57),at(-.035),.059,sides=8)
    for j in range(4):m.beam('손잡이 가죽 감기',LEATHER,at(-.47+j*.09),at(-.44+j*.09),.062,sides=8)
    m.beam('대검 금속 폼멜',GOLD,at(-.65),at(-.55),.09,sides=6)
    m.beam('넓은 대검 가드',GOLD,at(0,-.26),at(0,.26),.065,sides=6)
    vertices=[]
    for t,width in [(.07,.155),(.36,.165),(1.45,.17),(1.72,.06)]:
        for u,z in [(-width,0),(-width*.72,.035),(0,.075),(width*.72,.035),(width,0),(0,-.065)]:vertices.append(at(t,u,z))
    faces=[list(reversed(range(6))),list(range(18,24))]
    for j in range(3):
        for i in range(6):faces.append([j*6+i,j*6+(i+1)%6,(j+1)*6+(i+1)%6,(j+1)*6+i])
    m.part('면을 세운 대형 검날',EDGE,vertices,faces,'장비')
    # 볼록한 붉은 방패의 테두리와 중심면을 분리해 평평한 판처럼 보이지 않게 한다.
    m.bind(12)
    outline=[(.34,1.41,.39),(.68,1.49,.39),(.98,1.33,.38),(.94,.93,.41),(.73,.49,.47),(.40,.77,.43)]
    center=[.67,1.065,.56]
    inner=[[center[k]+(p[k]-center[k])*.84 for k in range(3)] for p in outline]
    n=len(outline);vertices=[list(p) for p in outline]+inner+[[p[0],p[1],p[2]-.08] for p in outline]
    faces=[]
    for i in range(n):j=(i+1)%n;faces.extend([[i,j,n+j,n+i],[i,2*n+i,2*n+j,j]])
    faces.append(list(range(2*n,3*n)))
    m.part('대형 방패의 금속 테두리',GOLD,vertices,faces,'장비')
    m.part('붉은 방패의 볼록한 여섯 면',RED,inner+[center],[[i,(i+1)%n,n] for i in range(n)],'장비')
    glyph=[(.66,1.36,.58),(.76,1.21,.58),(.71,1.19,.585),(.71,1.13,.59),(.83,1.14,.58),(.88,1.07,.58),(.83,1.0,.59),(.71,1.04,.60),(.71,.89,.60),(.67,.77,.60),(.63,.89,.60),(.63,1.04,.60),(.50,1.0,.59),(.45,1.07,.58),(.50,1.14,.58),(.63,1.13,.59),(.63,1.19,.585),(.58,1.21,.58)]
    def shield_surface(x,y):
        for i in range(n):
            a,b,c=inner[i],inner[(i+1)%n],center
            denominator=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/denominator
            v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/denominator
            if min(u,v,1-u-v)>=-1e-6:return u*a[2]+v*b[2]+(1-u-v)*c[2]+.016
        return .45
    m.panel('방패의 금색 문양',GOLD,[[x,y,shield_surface(x,y)] for x,y,_ in glyph],.025,'장비')
    return m


def quat(x=0,y=0,z=0):
    # XYZ Euler -> quaternion. 애니메이션 채널에는 회전 쿼터니언만 기록한다.
    cx,cy,cz=[math.cos(v/2) for v in (x,y,z)];sx,sy,sz=[math.sin(v/2) for v in (x,y,z)]
    return [sx*cy*cz+cx*sy*sz,cx*sy*cz-sx*cy*sz,cx*cy*sz+sx*sy*cz,cx*cy*cz-sx*sy*sz]


def export(m):
    binary=bytearray();views=[];accessors=[]
    def accessor(values,kind='VEC3',component=5126):
        while len(binary)%4:binary.append(0)
        width={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[kind]
        offset=len(binary);binary.extend(struct.pack('<'+('B' if component==5121 else 'f')*len(values),*values))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(binary)-offset))
        item=dict(bufferView=len(views)-1,componentType=component,count=len(values)//width,type=kind)
        if kind!='MAT4':item.update(min=[min(values[i::width]) for i in range(width)],max=[max(values[i::width]) for i in range(width)])
        accessors.append(item);return len(accessors)-1
    nodes=[]
    for i,(name,parent,p) in enumerate(BONES):
        origin=BONES[parent][2] if parent is not None else (0,0,0)
        nodes.append(dict(name=name,translation=[p[k]-origin[k] for k in range(3)]))
        if parent is not None:nodes[parent].setdefault('children',[]).append(i)
    inverse=[]
    for _,_,p in BONES:inverse.extend([1,0,0,0,0,1,0,0,0,0,1,0,-p[0],-p[1],-p[2],1])
    skins=[dict(name='전사 공통 스켈레톤',skeleton=0,joints=list(range(len(BONES))),inverseBindMatrices=accessor(inverse,'MAT4'))]
    meshes=[];roots=[0]
    for group in ['본체','의상','장비']:
        primitives=[]
        for color in m.materials:
            parts=[p for p in m.parts if p['group']==group and p['color']==color]
            if not parts:continue
            positions=[];normals=[];joints=[];weights=[]
            for p in parts:
                positions+=p['positions'];normals+=p['normals']
                for i in range(0,len(p['positions']),3):
                    binding=p['binding'];v=p['positions'][i:i+3]
                    entries=binding(v) if callable(binding) else [(binding,1)]
                    total=sum(w for _,w in entries)
                    entries=[(j,w/total) for j,w in entries]+[(0,0)]*(4-len(entries))
                    joints.extend(j for j,_ in entries);weights.extend(w for _,w in entries)
            primitives.append(dict(attributes={'POSITION':accessor(positions),'NORMAL':accessor(normals),
                'JOINTS_0':accessor(joints,'VEC4',5121),'WEIGHTS_0':accessor(weights,'VEC4')},material=m.materials[color]))
        meshes.append(dict(name=group,primitives=primitives))
        roots.append(len(nodes));nodes.append(dict(name=group,mesh=len(meshes)-1,skin=0))
    animations=[]
    for name,duration in [('Idle',2.8),('Walk',.60),('Attack',.45)]:
        count=math.ceil(duration*30);times=[i*duration/count for i in range(count+1)]
        time_index=accessor(times,'SCALAR');samplers=[];channels=[]
        rotations={i:[] for i in range(len(BONES))};translations=[]
        for t in times:
            phase=t/duration*math.tau;v=math.sin(phase);rot={}
            if name=='Idle':
                rot={0:(0,.017*v,.009*v),1:(.012*v,0,0),2:(-.018*v,0,.008*v),
                     4:(.009*math.sin(phase+.3),.018*v,0),6:(.012*v,0,-.008*v),10:(-.012*v,0,.012*v),
                     7:(.012*v,0,0),11:(.015*v,0,0),19:(.02*math.sin(phase-.5),0,.01*v)}
                bob=.005*v
            elif name=='Walk':
                rot={0:(0,.035*v,.025*v),1:(.035,-.025*v,0),2:(.02,-.045*v,-.018*v),4:(-.025,.022*v,0),
                     6:(-.07*v,0,-.02*v),10:(.13*v,0,.015*v),7:(-.035*max(0,v),0,0),11:(-.07*max(0,-v),0,0),
                     13:(.43*v,0,0),16:(-.43*v,0,0),14:(-.63*max(0,-v),0,0),17:(-.63*max(0,v),0,0),
                     15:(.18*max(0,-v),0,0),18:(.18*max(0,v),0,0),19:(-.08+.04*math.sin(phase-.7),0,.035*v)}
                bob=-.012*abs(math.cos(phase))
            else:
                # 기존 피해는 공격 개시 즉시 발생한다. 첫 키가 접촉 자세이며 이후 회수한다.
                recovery=min(1,t/.36);hit=(1-recovery)**2
                rot={0:(0,-.12*hit,0),1:(.05*hit,-.12*hit,0),2:(.09*hit,-.22*hit,0),
                     6:(-.40*hit,-1.0*hit,-.85*hit),7:(-.12*hit,0,-.12*hit),8:(.12*hit,0,0),
                     10:(-.16*hit,0,.05*hit),11:(-.12*hit,0,0),19:(.05*hit,0,-.08*hit)}
                bob=0
            translations.extend([0,1.02+bob,0])
            for i in rotations:rotations[i].extend(quat(*rot.get(i,(0,0,0))))
        for i,values in rotations.items():
            samplers.append(dict(input=time_index,output=accessor(values,'VEC4'),interpolation='LINEAR'))
            channels.append(dict(sampler=len(samplers)-1,target=dict(node=i,path='rotation')))
        samplers.append(dict(input=time_index,output=accessor(translations),interpolation='LINEAR'))
        channels.append(dict(sampler=len(samplers)-1,target=dict(node=0,path='translation')))
        animations.append(dict(name=name,samplers=samplers,channels=channels))
    materials=[]
    for color in m.materials:
        linear=[(int(color[i:i+2],16)/255)**2.2 for i in (1,3,5)]
        metal=color in (EDGE,GOLD)
        materials.append(dict(name=color,pbrMetallicRoughness=dict(baseColorFactor=linear+[1],
            metallicFactor=.55 if metal else 0,roughnessFactor=.56 if metal else .96),doubleSided=True))
    while len(binary)%4:binary.append(0)
    doc=dict(asset=dict(version='2.0',generator='전사 V2 재생성 도구'),scene=0,scenes=[dict(nodes=roots)],
             nodes=nodes,meshes=meshes,materials=materials,skins=skins,animations=animations,
             buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors,
             extras=dict(pivot='발바닥',forward='+Z',up='+Y',renderScale=.90,proportions='레퍼런스의 넓은 상체와 큰 머리 우선',
                 designStatus='사용자 확정 레퍼런스 기반 V2 검토 모델',designReference='references/characters/character_concept_reference.png',
                 parts=[dict(name=p['name'],group=p['group']) for p in m.parts],
                 source='tools/characters/build_warrior_v2.py',impactTime=0))
    header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();header+=b' '*(-len(header)%4)
    raw=struct.pack('<III',0x46546c67,2,28+len(header)+len(binary))+struct.pack('<II',len(header),0x4e4f534a)+header+struct.pack('<II',len(binary),0x004e4942)+binary
    path=ROOT/'assets/characters/warrior/warrior_v2.glb';path.write_bytes(raw)
    print(json.dumps(dict(triangles=sum(len(p['positions'])//9 for p in m.parts),bones=len(BONES),bytes=len(raw))))


if __name__=='__main__':export(geometry())
