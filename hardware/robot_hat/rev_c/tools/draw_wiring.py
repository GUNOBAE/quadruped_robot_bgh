#!/usr/bin/env python3
"""Draw an exact labelled wiring illustration, not a generated PCB rendering."""
from pathlib import Path
from xml.sax.saxutils import escape
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/images'
OUT.mkdir(parents=True, exist_ok=True)

def draw(korean=False):
    items=[]
    def add(s): items.append(s)
    def txt(x,y,s,size=22,color='#152435',weight=400,anchor='start'):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
    def rect(x,y,w,h,fill,stroke='#cbd5df',r=16):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
    def path(d,col,w=6,dash=None):
        add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def dot(x,y,col,r=8):add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>')
    t = lambda en,ko:ko if korean else en
    add('<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">')
    add('<rect width="1600" height="900" fill="#f4f7fb"/><g font-family="Noto Sans CJK KR,DejaVu Sans,sans-serif">')
    txt(48,58,'REV C / SERVO DISTRIBUTION',20,'#52667c',600)
    txt(48,108,t('One servo connects with its complete factory plug.','서보 하나는 원래의 3핀 플러그 하나로 연결한다.'),36,weight=700)
    txt(48,145,t('Example: FL_COXA. Electrical connection diagram; not to scale.','예시: FL_COXA. 전기적 연결도이며 실제 축척 도면은 아니다.'),21,'#52667c')

    rect(48,202,342,205,'#ffffff')
    txt(70,242,t('MAIN CONTROLLER / Rev B','메인 컨트롤러 / Rev B'),25,weight=700)
    txt(70,279,'PCA9685 U11 · CH0',22)
    txt(70,314,'100 Ω → J2 pin 1',22,'#7654c4',600)
    txt(70,365,t('Existing circuit is unchanged.','기존 회로와 채널 매핑 유지.'),19,'#52667c')

    rect(484,202,526,478,'#eaf5ef','#6cab87')
    txt(506,240,t('FRONT DISTRIBUTOR','앞쪽 분배 PCB'),25,'#185f3b',700)
    txt(506,274,t('J2.1 → J101.3 / FL_COXA','J2.1 → J101.3 / FL_COXA'),20,'#185f3b')
    # Low-current command path: exact main/source/port assignment.
    path('M 390,310 H 854','#7654c4',6)
    txt(407,296,'6P GH',17,'#7654c4',600)
    txt(522,342,t('3.3 V PWM signal','3.3 V PWM 제어 신호'),21,'#7654c4',600)
    txt(400,382,t('Ready-made 1:1 cable','양끝 완성된 1:1 케이블'),18,'#52667c')

    rect(48,490,342,197,'#fff4e6','#d7aa6b')
    txt(70,530,t('EXTERNAL LEG BUCK','외부 다리용 벅 컨버터'),24,'#85531c',700)
    txt(70,565,t('Vout = servo-rated voltage','출력 = 서보 정격에 맞춘 전압'),19)
    txt(70,598,'OUT +',22,'#d24a42',700)
    txt(70,654,'OUT − / GND',22,'#343c49',700)
    path('M 268,590 H 598 V 400 H 854','#d24a42',11)
    path('M 282,650 H 716 V 490 H 854','#343c49',11)
    txt(608,428,'VLEG',21,'#d24a42',700)
    txt(735,543,'GND',21,'#343c49',700)
    txt(506,622,t('J90: local drive-power input','J90: 로컬 구동 전원 입력'),21,'#185f3b')
    txt(1084,698,t('HEAD V+: separate J91 input (not shown).','HEAD V+: 별도 J91 입력 사용 (그림 밖).'),18,'#185f3b')

    # Port order is displayed consistently: GND at the outside edge below.
    rect(828,286,112,231,'#243649','#243649',8)
    for n,y,label,col in [(3,310,'PWM','#e79a35'),(2,400,'V+','#df554d'),(1,490,'GND','#8b6246')]:
        if n==1:add(f'<rect x="846" y="482" width="16" height="16" fill="#f4d675"/>')
        else:dot(854,y,'#f4d675',8)
        txt(879,y+7,str(n),21,'#ffffff',700)
        path(f'M 941,{y} H 1120',col,7)
        txt(965,y-15,label,20,col,700)
    txt(818,566,'J101 · FL_C',23,'#185f3b',700)
    txt(816,594,t('GND at outer edge','GND는 바깥쪽'),17,'#185f3b')

    rect(1120,286,156,231,'#303743','#303743',9)
    for n,y,col in [(3,310,'#e79a35'),(2,400,'#df554d'),(1,490,'#8b6246')]:
        add(f'<rect x="1134" y="{y-10}" width="20" height="20" rx="2" fill="#111820" stroke="#d8dde4"/>')
        txt(1171,y+7,str(n),21,'#ffffff',700)
        path(f'M 1276,{y} H 1370',col,7)
    txt(1084,229,t('ORIGINAL 3-PIN PLUG','원래의 3핀 플러그'),23,weight=700)
    txt(1084,262,t('Keep all three contacts.','세 접점을 모두 사용한다.'),20,'#52667c')
    rect(1370,273,180,260,'#455363','#455363',12)
    rect(1408,248,105,48,'#d1d8df','#d1d8df',7)
    txt(1460,578,'SPT5435LV',22,'#152435',700,'middle')
    txt(1460,608,t('leg servo','다리 서보'),21,'#52667c',400,'middle')
    txt(1084,650,t('Brown / red / orange: verify the actual lead.','갈색 / 빨강 / 주황: 실물 리드선을 확인.'),18,'#52667c')

    # The electrical reference comes through the existing power harness.
    path('M 180,407 V 446 H 24 V 714 H 282 V 650','#596775',3,'8 7')
    dot(282,650,'#343c49',6)
    txt(48,766,t('Common GND already exists in the external power harness. The GH cable carries PWM only.',
                 '공통 GND는 기존 전원 하네스로 연결한다. GH 케이블에는 PWM만 흐른다.'),21,'#334a60')
    rect(48,800,1502,68,'#e6edf5','#cbd5df',10)
    txt(70,828,t('Drive V+ ≠ 3.3 V PWM. Motor current returns to the local buck, not through the Pi header.',
                 '구동 V+ ≠ 3.3 V PWM. 모터 전류는 로컬 벅으로 돌아가며 Pi 헤더를 통과하지 않는다.'),21,weight=600)
    txt(70,853,t('Bare headers are not keyed. Confirm GND / V+ / PWM; restore previously removed contacts before use.',
                 '베어 헤더는 역삽입을 막지 못한다. GND / V+ / PWM 확인 후, 예전에 뺀 접점은 원위치에 복구한다.'),18,'#52667c')
    add('</g></svg>')
    name='servo-wiring-ko' if korean else 'servo-wiring'
    p=OUT/(name+'.svg');p.write_text('\n'.join(items))
    subprocess.run(['inkscape',str(p),'--export-type=png',f'--export-filename={OUT/(name+".png")}', '--export-width=1600'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

if __name__=='__main__':
    draw(False);draw(True)
