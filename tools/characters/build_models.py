"""시안 기반 로우폴리 캐릭터를 생성한다. 외부 모델·패키지를 사용하지 않는다."""
import base64
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/characters'
TAU = math.tau


def sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def norm(v):
    length = math.sqrt(sum(x*x for x in v))
    return [x/length for x in v] if length else [0, 1, 0]


class Model:
    def __init__(self, name):
        self.name = name
        self.parts = []
        self.materials = {}

    def part(self, name, color, vertices, faces, group='본체'):
        positions, normals = [], []
        for face in faces:
            for i in range(1, len(face)-1):
                a, b, c = [vertices[j] for j in [face[0], face[i], face[i+1]]]
                normal = norm(cross(sub(b, a), sub(c, a)))
                if sum(x*x for x in cross(sub(b, a), sub(c, a))) < 1e-12:
                    continue
                positions.extend(a+b+c)
                normals.extend(normal*3)
        self.materials.setdefault(color, len(self.materials))
        self.parts.append(dict(name=name, color=color, positions=positions, normals=normals, group=group))

    def loft(self, name, color, rings, sides=8, group='의상'):
        # ring = (x,y,z,반폭,반깊이). 단면을 이어 실제 닫힌 입체 메시를 만든다.
        vertices = []
        for x, y, z, rx, rz in rings:
            vertices.extend([[x+rx*math.cos(TAU*i/sides), y, z+rz*math.sin(TAU*i/sides)] for i in range(sides)])
        faces = [list(reversed(range(sides))), list(range((len(rings)-1)*sides, len(rings)*sides))]
        for k in range(len(rings)-1):
            for i in range(sides):
                j = (i+1) % sides
                faces.append([k*sides+i, (k+1)*sides+i, (k+1)*sides+j, k*sides+j])
        self.part(name, color, vertices, faces, group)

    def ellipsoid(self, name, color, center, radius, sides=8, rows=5, group='본체'):
        rings = []
        for j in range(rows+1):
            a = math.pi*j/rows
            rings.append((center[0], center[1]-radius[1]*math.cos(a), center[2],
                          max(.001, radius[0]*math.sin(a)), max(.001, radius[2]*math.sin(a))))
        self.loft(name, color, rings, sides, group)

    def beam(self, name, color, a, b, r1, r2=None, sides=6, group='장비'):
        axis = norm(sub(b,a))
        right = norm(cross(axis, [0,0,1] if abs(axis[2]) < .9 else [0,1,0]))
        up = cross(axis, right)
        vertices = []
        for center, radius in [(a,r1),(b,r1 if r2 is None else r2)]:
            for i in range(sides):
                vertices.append([center[k]+radius*(right[k]*math.cos(TAU*i/sides)+up[k]*math.sin(TAU*i/sides)) for k in range(3)])
        faces = [list(reversed(range(sides))), list(range(sides,2*sides))]
        faces.extend([[i,(i+1)%sides,(i+1)%sides+sides,i+sides] for i in range(sides)])
        self.part(name,color,vertices,faces,group)

    def panel(self, name, color, points, thickness=.035, group='의상'):
        vertices = [[x,y,z-thickness/2] for x,y,z in points]+[[x,y,z+thickness/2] for x,y,z in points]
        n=len(points)
        faces=[list(reversed(range(n))),list(range(n,2*n))]
        faces.extend([[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)])
        self.part(name,color,vertices,faces,group)

    def export(self):
        binary=bytearray()
        views, accessors, meshes, nodes = [], [], [], []
        groups = ['본체','의상','장비']
        for group in groups:
            nodes.append(dict(name=group,children=[]))
        for part in self.parts:
            attrs={}
            for kind,values in [('POSITION',part['positions']),('NORMAL',part['normals'])]:
                views.append(dict(buffer=0,byteOffset=len(binary),byteLength=len(values)*4,target=34962))
                binary.extend(struct.pack('<'+'f'*len(values),*values))
                accessor=dict(bufferView=len(views)-1,componentType=5126,count=len(values)//3,type='VEC3')
                if kind=='POSITION':
                    accessor.update(min=[min(values[i::3]) for i in range(3)],max=[max(values[i::3]) for i in range(3)])
                accessors.append(accessor)
                attrs[kind]=len(accessors)-1
            meshes.append(dict(name=part['name'],primitives=[dict(attributes=attrs,material=self.materials[part['color']])]))
            nodes[groups.index(part['group'])]['children'].append(len(nodes))
            nodes.append(dict(name=part['name'],mesh=len(meshes)-1))
        materials=[]
        for color in self.materials:
            rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
            materials.append(dict(name=color,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],metallicFactor=0,roughnessFactor=1),doubleSided=True))
        doc=dict(asset=dict(version='2.0',generator='해적 키우기 시안 기반 메시 생성기'),
                 scene=0,scenes=[dict(nodes=[0,1,2])],nodes=nodes,meshes=meshes,materials=materials,
                 buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors,
                 extras=dict(pivot='발바닥 (0,0,0)',forward='+Z',up='+Y',reference='references/characters/character_concept_reference.png',
                             rig='미적용. 본체·의상·장비를 분리한 정적 검토 모델',
                             attachmentHints=dict(pelvis=[0,.95,0],spine=[0,1.35,0],head=[0,1.83,0])))
        header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
        header+=b' '*((-len(header))%4)
        glb=struct.pack('<III',0x46546c67,2,28+len(header)+len(binary))+struct.pack('<II',len(header),0x4e4f534a)+header+struct.pack('<II',len(binary),0x004e4942)+binary
        (OUT/(self.name+'.glb')).write_bytes(glb)
        return glb, dict(triangles=sum(len(p['positions'])//9 for p in self.parts),meshes=len(meshes),materials=len(materials),bytes=len(glb),parts=[p['name'] for p in self.parts])


SKIN='#D8A077'
LEATHER='#50362A'
GOLD='#C79A49'
IVORY='#E5CFAB'


def base(m, width, cloth, legs=True):
    m.loft('몸통',cloth,[(0,.92,0,width*.74,.21),(0,1.18,0,width,.24),(0,1.53,0,width*1.1,.21),(0,1.61,0,width*.73,.18)],10,'본체')
    m.beam('목',SKIN,[0,1.54,0],[0,1.7,0],.12,group='본체')
    m.ellipsoid('머리',SKIN,[0,1.83,.01],[.21,.25,.19],10,5)
    if legs:
        for sign in [-1,1]:
            x=width*.48*sign
            m.loft('바지',LEATHER,[(x,.22,0,.12,.13),(x,.56,0,.14,.14),(x,.98,0,.18,.18)],8,'본체')
            m.loft('부츠',LEATHER,[(x,.025,.07,.14,.23),(x,.13,.07,.15,.23),(x,.43,0,.12,.13)],8)
    m.loft('허리 벨트',LEATHER,[(0,.94,0,width*.85,.235),(0,1.04,0,width*.87,.24)],10)
    m.panel('벨트 버클',GOLD,[[-.105,.94,.253],[.105,.94,.253],[.105,1.07,.253],[-.105,1.07,.253]])
    m.panel('버클 속',LEATHER,[[-.055,.966,.28],[.055,.966,.28],[.055,1.042,.28],[-.055,1.042,.28]])


def warrior():
    m=Model('warrior')
    base(m,.41,'#8F4430')
    for s in [-1,1]:
        m.beam('상완',SKIN,[s*.43,1.45,0],[s*.65,1.15,.04],.18,.16,8,'본체')
        m.beam('팔뚝 보호대',LEATHER,[s*.65,1.15,.04],[s*.64,.98,.27],.17,.13,8)
        m.ellipsoid('장갑',LEATHER,[s*.64,.97,.28],[.14,.14,.13],8,3,'장비')
        m.ellipsoid('어깨 털',IVORY,[s*.4,1.56,0],[.32,.16,.27],8,3,'의상')
        for i in range(5):
            x=s*(.23+i*.075)
            m.beam('털 갈래',IVORY,[x,1.54,.16],[x+s*.08,1.36-(i%2)*.07,.24],.085,.006,5,'의상')
        m.panel('허리 가죽 겹옷','#6D3E2B',[[s*.05,.97,.24],[s*.35,.95,.21],[s*.4,.62,.26],[s*.15,.53,.29]],.04)
        m.panel('장화 무릎 보호구','#765039',[[s*.02,.44,.15],[s*.28,.43,.15],[s*.29,.58,.14],[s*.06,.62,.14]])
    m.panel('사선 가슴 스트랩',LEATHER,[[-.32,1.58,.20],[-.43,1.46,.24],[.28,1.01,.25],[.38,1.13,.24]])
    m.ellipsoid('금발 머리','#D5A64E',[0,1.99,-.015],[.22,.11,.2],10,3,'의상')
    for x in [-.15,-.06,.04,.13]:
        m.beam('앞머리','#E9C36B',[x,2.02,.12],[x+.025,1.92,.22],.085,.005,5,'의상')
    m.beam('묶은 머리',GOLD,[0,2.04,-.11],[.06,2.21,-.23],.12,.04,7,'의상')
    m.loft('각진 수염','#8F5B2E',[(0,1.52,.14,.10,.08),(0,1.68,.17,.16,.10),(0,1.78,.16,.16,.08)],7)
    for j in range(4):
        m.ellipsoid('금발 땋은 머리', '#E9C36B',[.19,1.82-j*.075,.13],[.045,.057,.05],5,3,'의상')
    # 검은 오른손 옆에 세워 휴식 포즈에서도 전체 폭과 날의 두께가 보이게 한다.
    m.beam('검 손잡이',LEATHER,[-.64,.83,.28],[-.64,1.14,.28],.06,sides=8)
    m.beam('검 가드',GOLD,[-.88,1.12,.28],[-.39,1.12,.28],.07,sides=4)
    m.panel('대검 날','#B9B7AC',[[-.83,1.18,.28],[-.45,1.18,.28],[-.45,2.19,.28],[-.62,2.39,.28],[-.83,2.19,.28]],.10,'장비')
    m.panel('대검 날 밝은 면','#EEE1BB',[[-.83,1.18,.34],[-.76,1.18,.34],[-.56,2.27,.34],[-.62,2.39,.34],[-.83,2.19,.34]],.006,'장비')
    shield=[[.35,1.30,.44],[.66,1.43,.48],[.96,1.28,.44],[.9,.79,.44],[.65,.52,.48],[.4,.79,.44]]
    m.panel('방패 테두리',IVORY,shield,.10,'장비')
    m.panel('방패 붉은 면','#8F4430',[[.42,1.26,.51],[.66,1.36,.55],[.89,1.23,.51],[.83,.83,.51],[.65,.64,.55],[.47,.83,.51]],.025,'장비')
    m.panel('방패 금색 문양',GOLD,[[.62,.77,.58],[.69,.77,.58],[.69,.98,.58],[.81,.98,.58],[.81,1.04,.58],[.69,1.04,.58],[.69,1.19,.58],[.65,1.26,.58],[.61,1.19,.58],[.61,1.04,.58],[.50,1.04,.58],[.50,.98,.58],[.62,.98,.58]],.012,'장비')
    return m


def sniper():
    m=Model('sniper');base(m,.28,'#765039')
    # 후드는 뒤쪽을 덮고 앞에 열린 얼굴을 남기는 곡면 껍질이다.
    hood(m,'#59613A',GOLD)
    cape(m,'#41492E',GOLD,.36)
    for s in [-1,1]:
        m.beam('긴 소매',IVORY,[s*.27,1.47,0],[s*.4,1.15,.12],.11,.09,8,'의상')
        m.ellipsoid('소매 팔꿈치',IVORY,[s*.39,1.18,.11],[.105,.12,.095],8,4,'의상')
        m.panel('무릎 가죽 보호구','#765039',[[s*.04,.39,.13],[s*.23,.39,.13],[s*.24,.57,.14],[s*.05,.61,.14]],.04)
        m.beam('팔 보호대',LEATHER,[s*.4,1.15,.12],[s*.47,1.16,.3],.10,.075,8)
        m.ellipsoid('가죽 장갑',LEATHER,[s*.47,1.16,.31],[.085,.11,.085],8,3,'장비')
    m.beam('화살통','#765039',[-.25,.91,-.25],[-.36,1.67,-.27],.13,.15,8)
    for j in range(4):
        x=-.47+j*.075;y=1.88+(j%2)*.09
        m.beam('화살',LEATHER,[x,1.4,-.27],[x,y,-.27],.012,sides=4)
        m.panel('붉은 화살깃','#A84232',[[x-.04,y,-.27],[x+.02,y-.03,-.27],[x+.035,y-.19,-.27],[x-.025,y-.16,-.27]],.014,'장비')
    points=[[.57,.15,.29],[.75,.44,.29],[.68,.85,.29],[.55,1.17,.29],[.7,1.55,.29],[.75,1.94,.29],[.57,2.24,.29]]
    for i in range(len(points)-1):m.beam('장궁 몸통',LEATHER,points[i],points[i+1],.046,sides=5)
    for i in [0,2,3,5]:m.beam('활 금색 장식',GOLD,points[i],points[i+1],.06,sides=4)
    m.beam('활시위','#D9BE8E',points[0],points[-1],.006,sides=4)
    m.panel('벨트 주머니','#765039',[[-.31,.98,.23],[-.13,.98,.23],[-.12,.72,.26],[-.34,.72,.26]],.09)
    for x in [-.13,-.045,.065]:m.beam('밝은 앞머리','#EAD39A',[x,1.99,.13],[x-.025,1.78,.21],.07,.006,5,'의상')
    return m


def hood(m,color,trim):
    vertices=[]
    for y,rx,rz in [(1.63,.24,.22),(1.89,.27,.25),(2.05,.20,.18),(2.14,.04,.04)]:
        vertices.extend([[rx*math.cos(a),y,rz*math.sin(a)] for a in [math.pi*.15+math.pi*1.7*i/9 for i in range(10)]])
    faces=[]
    for k in range(3):
        for j in range(9):faces.append([k*10+j,(k+1)*10+j,(k+1)*10+j+1,k*10+j+1])
    # 열린 면은 +Z. 생성 단면은 얼굴 반대 방향을 향하도록 회전한다.
    vertices=[[-z,y,x] for x,y,z in vertices]
    m.part('후드',color,vertices,faces,'의상')
    for edge in [0,9]:
        for k in range(3):m.beam('후드 금색 가장자리',trim,vertices[k*10+edge],vertices[(k+1)*10+edge],.022,sides=4,group='의상')


def cape(m,color,trim,width):
    # 등 중심으로 볼륨을 갖는 세로 패널. 바닥에서 떨어진 발 기준 구조.
    left=[[-width,1.55,-.10],[-width*1.05,1.20,-.25],[-width*1.5,.55,-.39],[-width*1.8,.23,-.42]]
    right=[[-x,y,z] for x,y,z in left]
    for i in range(3):
        m.panel('망토 주름',color,[left[i],left[i+1],[0,left[i+1][1]-.05,left[i+1][2]-.10],[0,left[i][1],left[i][2]-.10]],.025)
        m.panel('망토 주름',color,[right[i],[0,right[i][1],right[i][2]-.10],[0,right[i+1][1]-.05,right[i+1][2]-.10],right[i+1]],.025)
        m.beam('망토 금색 테두리',trim,left[i],left[i+1],.018,sides=4,group='의상')
        m.beam('망토 금색 테두리',trim,right[i],right[i+1],.018,sides=4,group='의상')


def mage():
    m=Model('mage');base(m,.29,'#52405F',False)
    for s in [-1,1]:m.loft('신발',LEATHER,[(s*.18,.025,.1,.12,.20),(s*.18,.16,.08,.13,.18)],8)
    m.loft('긴 로브','#52405F',[(0,.10,0,.58,.31),(0,.36,0,.50,.29),(0,.97,0,.27,.21),(0,1.36,0,.31,.22)],12)
    m.loft('로브 밑단 금색','#CDA259',[(0,.10,0,.59,.32),(0,.16,0,.58,.32)],12)
    m.panel('아이보리 전면 안감','#E6D5BB',[[-.13,.20,.31],[.13,.20,.31],[.11,1.3,.23],[-.10,1.3,.23]],.025)
    m.panel('로브 전면 금 테두리',GOLD,[[-.17,.19,.33],[0,.10,.34],[.18,.19,.33],[.14,1.26,.25],[-.14,1.26,.25]],.025)
    m.panel('로브 전면 아이보리',IVORY,[[-.10,.24,.35],[0,.18,.36],[.11,.24,.35],[.09,1.2,.27],[-.09,1.2,.27]],.02)
    m.panel('전면 기하학 문양','#796087',[[0,.30,.38],[.065,.4,.38],[0,.54,.38],[-.065,.4,.38]],.015)
    for s in [-1,1]:
        m.beam('넓은 소매','#52405F',[s*.28,1.47,0],[s*.61,1.17,.13],.13,.27,8,'의상')
        m.beam('소매 아이보리 안감',IVORY,[s*.60,1.18,.13],[s*.64,1.15,.15],.23,.24,8,'의상')
        m.ellipsoid('손',SKIN,[s*.66,1.24,.25],[.09,.12,.09],7,3,'본체')
        m.panel('로브 어깨 금테',GOLD,[[s*.04,1.56,.2],[s*.28,1.54,.16],[s*.36,1.44,.19],[s*.12,1.35,.25]],.028)
    for i in range(7):
        a=TAU*i/7
        x=.2*math.cos(a);z=.14*math.sin(a)
        if z>.08:continue
        m.beam('긴 백발',IVORY,[x,1.99,z],[x*1.5,1.5,z+.035],.075,.04,5,'의상')
    for s in [-1,1]:
        for i in range(3):m.beam('앞쪽 백발',IVORY,[s*.16,1.98-i*.12,.13],[s*(.22+i*.03),1.79-i*.12,.22],.075,.025,6,'의상')
    m.loft('넓은 모자 챙','#52405F',[(0,2.02,0,.63,.42),(0,2.06,0,.63,.42),(0,2.09,0,.27,.22)],12)
    m.loft('모자 챙 테두리',GOLD,[(0,2.02,0,.64,.43),(0,2.035,0,.64,.43)],12)
    m.loft('꺾인 마법사 모자','#52405F',[(0,2.07,0,.3,.24),(-.04,2.26,0,.24,.19),(-.15,2.43,0,.15,.12),(-.32,2.46,0,.08,.08),(-.43,2.30,0,.01,.01)],9)
    m.loft('모자 금색 띠',GOLD,[(0,2.09,0,.3,.245),(-.025,2.15,0,.285,.23)],9)
    m.beam('지팡이',LEATHER,[-.66,.04,.26],[-.72,2.08,.26],.043,sides=8)
    for s in [-1,1]:
        points=[[-.72,1.96,.26],[-.72+s*.27,2.14,.26],[-.72+s*.34,2.43,.26],[-.72+s*.22,2.57,.26]]
        for i in range(3):m.beam('개방형 지팡이 프레임',LEATHER,points[i],points[i+1],.04,sides=5)
        m.beam('프레임 금색 끝',GOLD,points[-2],points[-1],.045,.005,5)
    m.beam('지팡이 금색 고리',GOLD,[-.72,1.96,.26],[-.72,2.04,.26],.09,sides=6)
    for j,(x,y,size) in enumerate([(-.72,2.38,.17),(-.88,2.76,.07),(-.43,2.67,.06)]):
        m.loft('부유 크리스털 '+str(j),'#A16BE8',[(x,y-size*1.65,.26,.001,.001),(x,y,.26,size,size*.62),(x,y+size*1.65,.26,.001,.001)],5,'장비')
    for y in [.53,.66]:m.beam('허리 두루마리',IVORY,[.3,y,.3],[.54,y,.31],.06,sides=8)
    m.panel('마법사 주머니','#765039',[[.18,.98,.27],[.37,.98,.27],[.39,.77,.31],[.19,.77,.31]],.07)
    return m


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    models=[warrior(),sniper(),mage()]
    stats={};embedded={}
    for m in models:
        glb,info=m.export();stats[m.name]=info
        embedded[m.name]=base64.b64encode(glb).decode()
    (OUT/'models.js').write_text('// GLB 원본과 동일한 바이너리. 파일 직접 열기도 지원한다.\nwindow.CharacterGLB = '+json.dumps(embedded,separators=(',',':'))+';\nwindow.CharacterModelStats = '+json.dumps(stats,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    (OUT/'manifest.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:{x:v for x,v in s.items() if x!='parts'} for k,s in stats.items()},ensure_ascii=False))
