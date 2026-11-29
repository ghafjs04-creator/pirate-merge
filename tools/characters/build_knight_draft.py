"""미적용 기사 초안의 보존용 제작 원본. 외부 패키지 없이 메시·스킨·클립을 재생성한다.
python tools/characters/build_knight_draft.py (인게임 묶음에 포함하지 않음)
기존 warrior_animated.glb 및 prototype.glb는 읽거나 덮어쓰지 않는다.
"""
import json
import math
import struct
from pathlib import Path
from build_models import Model

ROOT = Path(__file__).resolve().parents[2]
PLATE, EDGE, DARK = '#596D80', '#81909A', '#303E4B'
GOLD, CLOTH, LEATHER, VISOR = '#B49B62', '#D3CDB7', '#514236', '#17232D'

# 공통 관절. 위치는 발바닥 원점의 바인드 포즈 월드 좌표다.
BONES = [
    ('골반', None, (0, 1.02, 0)), ('척추', 0, (0, 1.20, 0)),
    ('가슴', 1, (0, 1.43, 0)), ('목', 2, (0, 1.70, 0)), ('머리', 3, (0, 1.88, 0)),
    ('오른어깨', 2, (-.31, 1.59, 0)), ('오른팔', 5, (-.40, 1.54, 0)),
    ('오른팔꿈치', 6, (-.49, 1.23, .025)), ('오른손', 7, (-.49, 1.01, .13)),
    ('왼어깨', 2, (.31, 1.59, 0)), ('왼팔', 9, (.40, 1.54, 0)),
    ('왼팔꿈치', 10, (.49, 1.23, .025)), ('왼손', 11, (.49, 1.01, .13)),
    ('오른허벅지', 0, (-.17, 1.01, 0)), ('오른무릎', 13, (-.17, .56, .015)),
    ('오른발', 14, (-.17, .13, .015)), ('왼허벅지', 0, (.17, 1.01, 0)),
    ('왼무릎', 16, (.17, .56, .015)), ('왼발', 17, (.17, .13, .015)),
    ('망토', 2, (0, 1.57, -.20)),
]


class Knight(Model):
    def __init__(self):
        super().__init__('warrior_v2')
        self.binding = 0

    def part(self, *args, **kwargs):
        super().part(*args, **kwargs)
        self.parts[-1]['binding'] = self.binding

    def bind(self, bone):
        self.binding = bone


def geometry():
    m = Knight()
    m.bind(lambda p: [(0, max(0, min(1, (1.46-p[1])/.40))), (2, max(0, min(1, (p[1]-1.06)/.40)))])
    m.loft('연결된 누비옷 몸통', DARK, [(0, .94, 0, .23, .145), (0, 1.12, 0, .245, .16),
           (0, 1.35, 0, .30, .175), (0, 1.56, 0, .29, .15), (0, 1.65, 0, .17, .11)], 12, '본체')
    m.bind(2)
    m.loft('각면 흉갑', PLATE, [(0, 1.15, .01, .245, .17), (0, 1.30, .01, .30, .195),
           (0, 1.50, .01, .33, .19), (0, 1.59, 0, .26, .155)], 10)
    m.loft('흉갑 하단 금테', GOLD, [(0, 1.15, .01, .246, .172), (0, 1.19, .01, .26, .18)], 10)
    m.loft('겹 목받이', EDGE, [(0, 1.58, 0, .18, .14), (0, 1.69, 0, .135, .12)], 10)
    m.panel('상체 천 장식', CLOTH, [[-.11, 1.57, .19], [.11, 1.57, .19], [.09, 1.21, .20], [0, 1.17, .215], [-.09, 1.21, .20]])
    m.bind(0)
    for j in range(3):
        y=1.13-j*.068
        m.loft('복부 겹 판금', PLATE if j%2 else EDGE, [(0,y-.05,0,.25+j*.012,.16), (0,y,0,.25+j*.01,.168)], 10)
    m.loft('가죽 허리띠', LEATHER, [(0, .99, 0, .274, .19), (0, 1.07, 0, .267, .185)], 12)
    m.panel('허리 버클', GOLD, [[-.06, .99, .203],[.06,.99,.203],[.06,1.07,.203],[-.06,1.07,.203]])
    for s in [-1,1]:
        m.panel('아이보리 분리 태버드', GOLD, [[s*.02,1.0,.20],[s*.17,1.0,.20],[s*.22,.60,.205],[s*.09,.54,.22]],.026)
        m.panel('태버드 천', CLOTH, [[s*.04,.98,.22],[s*.148,.98,.22],[s*.193,.62,.23],[s*.095,.57,.24]],.02)
        m.panel('옆 허리 갑옷', PLATE, [[s*.21,.98,.13],[s*.31,.96,.09],[s*.36,.76,.12],[s*.24,.72,.17]],.06)
    m.bind(4)
    m.loft('각진 폐쇄 투구', PLATE, [(0,1.76,.025,.125,.13),(0,1.79,.025,.172,.165),
           (0,1.98,0,.18,.155),(0,2.08,-.015,.145,.125),(0,2.13,-.02,.07,.07)], 8, '본체')
    m.panel('투구 능선', EDGE, [[-.025,1.79,.204],[.025,1.79,.204],[.035,2.03,.162],[0,2.13,.06],[-.035,2.03,.162]],.028)
    m.panel('얼굴을 가린 바이저', DARK, [[-.145,1.94,.164],[.145,1.94,.164],[.13,1.80,.18],[0,1.77,.205],[-.13,1.80,.18]],.025)
    for s in [-1,1]:
        m.panel('바이저 눈 틈', VISOR, [[s*.025,1.927,.19],[s*.135,1.934,.181],[s*.13,1.908,.19],[s*.025,1.904,.20]],.012)
        m.panel('투구 볼 판금', EDGE, [[s*.14,1.91,.17],[s*.15,1.80,.17],[s*.045,1.77,.20],[s*.035,1.88,.213]],.018)
    m.loft('투구 이마 금테', GOLD, [(0,1.969,0,.184,.162),(0,1.993,0,.181,.16)],8)
    for side, upper, elbow, hand, thigh, knee, foot in [(-1,6,7,8,13,14,15),(1,10,11,12,16,17,18)]:
        x=side*.17
        # 동일 단면의 관절 주변에 2개 본 가중치를 연결한다. 갑옷은 강체로 유지한다.
        def arm_weights(p, u=upper, e=elbow):
            w=max(0,min(1,(1.32-p[1])/.18));return [(u,1-w),(e,w)]
        m.bind(arm_weights)
        m.loft('연결된 팔 누비옷', DARK, [(side*.49,1.06,.10,.073,.075),(side*.49,1.20,.035,.095,.095),
               (side*.48,1.27,.015,.10,.095),(side*.44,1.43,0,.105,.10),(side*.39,1.55,0,.11,.11)],10,'본체')
        m.bind(upper)
        for j in range(3):
            y=1.62-j*.075
            m.loft('겹 어깨 판금', GOLD if j==0 else PLATE, [(side*(.42+j*.015),y-.07,0,.17-j*.018,.17-j*.015),
                   (side*.40,y,0,.15-j*.012,.16-j*.015)],8)
        m.loft('상완 방어구', PLATE, [(side*.47,1.31,0,.105,.105),(side*.43,1.46,0,.12,.12)],8)
        m.bind(elbow)
        m.ellipsoid('팔꿈치 관절 보호판', EDGE, [side*.49,1.23,.03],[.112,.09,.11],8,4,'의상')
        m.loft('팔뚝 건틀릿', PLATE, [(side*.49,1.04,.11,.086,.085),(side*.49,1.18,.045,.115,.11)],8)
        m.loft('손목 금테', GOLD, [(side*.49,1.035,.12,.089,.09),(side*.49,1.065,.10,.093,.095)],8)
        m.bind(hand)
        m.ellipsoid('가죽 장갑', LEATHER, [side*.49,.99,.15],[.08,.095,.078],8,4,'장비')
        def leg_weights(p,t=thigh,k=knee):
            w=max(0,min(1,(.66-p[1])/.19));return [(t,1-w),(k,w)]
        m.bind(leg_weights)
        m.loft('연결된 다리 누비옷', DARK, [(x,.17,.015,.085,.08),(x,.49,.015,.095,.09),
               (x,.58,.015,.105,.10),(x,.82,0,.13,.125),(x,.99,0,.135,.13)],10,'본체')
        m.bind(thigh)
        m.loft('허벅지 판금', PLATE, [(x,.65,.025,.118,.12),(x,.83,0,.14,.14),(x,.94,0,.14,.125)],10)
        m.bind(knee)
        m.ellipsoid('각면 무릎 보호구', EDGE, [x,.56,.075],[.128,.12,.115],8,4,'의상')
        m.loft('정강이 판금', PLATE, [(x,.16,.025,.093,.095),(x,.38,.025,.11,.115),(x,.48,.04,.115,.12)],8)
        m.panel('정강이 능선', GOLD, [[x-.016,.19,.13],[x+.016,.19,.13],[x+.02,.45,.17],[x-.02,.45,.17]],.012)
        m.bind(foot)
        m.loft('판금 장화', DARK, [(x,.015,.075,.115,.20),(x,.07,.075,.12,.205),(x,.17,.015,.095,.10)],8)
        m.loft('장화 앞 판금', PLATE, [(x,.06,.11,.12,.17),(x,.105,.11,.12,.17)],8)
    m.bind(19)
    m.loft('어깨 뒤 짧은 망토', CLOTH, [(0,.68,-.23,.32,.05),(0,.98,-.24,.30,.06),(0,1.35,-.19,.27,.06),(0,1.58,-.17,.24,.045)],10)
    m.bind(8)
    # 무기는 별도 장비 메시. 전방으로 약간 기울어진 직검.
    m.beam('검 손잡이', LEATHER,[-.49,.92,.16],[-.49,1.15,.16],.038,sides=8)
    m.beam('검 폼멜', GOLD,[-.49,.895,.16],[-.49,.945,.16],.055,sides=8)
    m.beam('검 가드', GOLD,[-.68,1.145,.16],[-.30,1.145,.16],.038,sides=6)
    m.panel('직검 금속 날', EDGE, [[-.555,1.17,.16],[-.425,1.17,.16],[-.44,1.86,.16],[-.49,2.02,.16],[-.54,1.86,.16]],.045,'장비')
    m.panel('검날 중앙 면', CLOTH, [[-.49,1.18,.187],[-.43,1.18,.187],[-.445,1.86,.187],[-.49,1.99,.187]],.008,'장비')
    m.bind(12)
    outline=[(.26,1.37,.255),(.49,1.45,.29),(.73,1.37,.255),(.70,.99,.275),(.49,.74,.31),(.29,.99,.275)]
    m.panel('방패 금속 테두리', GOLD, outline,.08,'장비')
    m.panel('청회색 방패', PLATE, [[.29,1.345,.305],[.49,1.414,.34],[.695,1.345,.305],[.667,1.01,.325],[.49,.79,.36],[.324,1.01,.325]],.045,'장비')
    m.panel('방패 아이보리 문양', CLOTH, [[.465,1.34,.373],[.515,1.34,.373],[.515,1.17,.38],[.61,1.17,.37],[.61,1.12,.37],[.515,1.12,.39],[.49,.91,.395],[.465,1.12,.39],[.37,1.12,.37],[.37,1.17,.37],[.465,1.17,.38]],.012,'장비')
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
                     4:(.009*math.sin(phase+.3),.018*v,0),6:(.012*v,0,-.07),10:(-.012*v,0,.07),
                     7:(-.10+.012*v,0,0),11:(-.16+.015*v,0,0),19:(.02*math.sin(phase-.5),0,.01*v)}
                bob=.005*v
            elif name=='Walk':
                rot={0:(0,.035*v,.025*v),1:(.035,-.025*v,0),2:(.02,-.045*v,-.018*v),4:(-.025,.022*v,0),
                     6:(-.20*v,0,-.065),10:(.16*v,0,.065),7:(-.13-.07*max(0,v),0,0),11:(-.18-.05*max(0,-v),0,0),
                     13:(.43*v,0,0),16:(-.43*v,0,0),14:(-.63*max(0,-v),0,0),17:(-.63*max(0,v),0,0),
                     15:(.18*max(0,-v),0,0),18:(.18*max(0,v),0,0),19:(-.08+.04*math.sin(phase-.7),0,.035*v)}
                bob=-.012*abs(math.cos(phase))
            else:
                # 기존 피해는 공격 개시 즉시 발생한다. 첫 키가 접촉 자세이며 이후 회수한다.
                recovery=min(1,t/.36);hit=(1-recovery)**2
                rot={0:(0,-.12*hit,0),1:(.05*hit,-.12*hit,0),2:(.09*hit,-.22*hit,0),
                     6:(-1.1*hit,0,-.07-.25*hit),7:(-.10-.20*hit,0,0),8:(.25*hit,0,0),
                     10:(-.20*hit,0,.07),11:(-.16-.25*hit,0,0),19:(.05*hit,0,-.08*hit)}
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
        metal=color in (PLATE,EDGE,GOLD)
        materials.append(dict(name=color,pbrMetallicRoughness=dict(baseColorFactor=linear+[1],
            metallicFactor=.55 if metal else 0,roughnessFactor=.56 if metal else .96),doubleSided=True))
    while len(binary)%4:binary.append(0)
    doc=dict(asset=dict(version='2.0',generator='전사 V2 재생성 도구'),scene=0,scenes=[dict(nodes=roots)],
             nodes=nodes,meshes=meshes,materials=materials,skins=skins,animations=animations,
             buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors,
             extras=dict(pivot='발바닥',forward='+Z',up='+Y',headRatio=5.8,
                 designStatus='사용자 기사 사양 기반 검토 시안. 새 V2 이미지 미제공.',
                 parts=[dict(name=p['name'],group=p['group']) for p in m.parts],
                 source='tools/characters/build_knight_draft.py',impactTime=0))
    header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();header+=b' '*(-len(header)%4)
    raw=struct.pack('<III',0x46546c67,2,28+len(header)+len(binary))+struct.pack('<II',len(header),0x4e4f534a)+header+struct.pack('<II',len(binary),0x004e4942)+binary
    path=ROOT/'assets/characters/warrior/drafts/knight_draft.glb';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    print(json.dumps(dict(triangles=sum(len(p['positions'])//9 for p in m.parts),bones=len(BONES),bytes=len(raw))))


if __name__=='__main__':export(geometry())
