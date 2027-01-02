import math,random
random.seed(3)
def star(x,y,r,c,o=1,k=.22):
    p=" ".join(f"{x+(r if i%2==0 else r*k)*math.sin(i*math.pi/4):.1f},{y-(r if i%2==0 else r*k)*math.cos(i*math.pi/4):.1f}" for i in range(8)); return f'<polygon points="{p}" fill="{c}" opacity="{o}"/>'
rays="".join(f'<polygon points="500,560 {500+900*math.sin(a-.055):.0f},{560-900*math.cos(a-.055):.0f} {500+900*math.sin(a+.055):.0f},{560-900*math.cos(a+.055):.0f}" fill="#ffd35a" opacity=".20"/>' for a in [i*.23-1.38 for i in range(13)])
def flower(x,y,r,c,c2): return "".join(f'<ellipse cx="{x}" cy="{y-r*.62}" rx="{r*.34}" ry="{r*.5}" fill="{c}" transform="rotate({i*45} {x} {y})"/>' for i in range(8))+f'<circle cx="{x}" cy="{y}" r="{r*.32}" fill="{c2}"/>'
dots="".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#ffe9a8"/>' for y in (606,846) for x in range(222,800,43))
art=f'''<defs><radialGradient id="bg" cx=".5" cy=".5" r=".75"><stop offset="0" stop-color="#7a2fd0"/><stop offset=".55" stop-color="#43168c"/><stop offset="1" stop-color="#1d0a4a"/></radialGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fffbe0"/><stop offset=".3" stop-color="#ffd94f" stop-opacity=".95"/><stop offset="1" stop-color="#ff9d1e" stop-opacity="0"/></radialGradient>
<linearGradient id="red" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2413a"/><stop offset="1" stop-color="#a5142c"/></linearGradient><linearGradient id="lid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff6a3c"/><stop offset="1" stop-color="#d32331"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe88f"/><stop offset=".5" stop-color="#f7b52c"/><stop offset="1" stop-color="#c97a10"/></linearGradient><filter id="sh"><feGaussianBlur stdDeviation="16"/></filter></defs>'''
box=f'''<circle cx="500" cy="500" r="420" fill="url(#glow)"/>{rays}
<ellipse cx="500" cy="892" rx="350" ry="34" fill="#0c0428" opacity=".6" filter="url(#sh)"/>
<g transform="rotate(-9 190 470)"><path d="M190 470 Q190 250 330 232 L690 232 Q830 250 830 470 Z" fill="url(#lid)" stroke="url(#gold)" stroke-width="26" stroke-linejoin="round"/><path d="M262 440 Q262 306 350 296 L670 296 Q758 306 758 440 Z" fill="#12a3a0"/>{flower(510,372,66,"#ffe08a","#f2413a")}{flower(350,390,40,"#ffffff","#f7b52c")}{flower(670,390,40,"#ffffff","#f7b52c")}</g>
<ellipse cx="505" cy="560" rx="318" ry="60" fill="#fff6c4"/><ellipse cx="505" cy="566" rx="270" ry="38" fill="#ffffff"/>
<rect x="175" y="570" width="660" height="312" rx="34" fill="url(#red)" stroke="url(#gold)" stroke-width="26"/><rect x="226" y="640" width="558" height="172" rx="20" fill="#12a3a0"/>{dots}
{flower(330,726,68,"#ffe08a","#f2413a")}{flower(680,726,68,"#ffe08a","#f2413a")}
<rect x="438" y="600" width="134" height="150" rx="26" fill="url(#gold)" stroke="#8a4a06" stroke-width="7"/><circle cx="505" cy="660" r="23" fill="#4a2004"/><rect x="494" y="668" width="22" height="50" rx="9" fill="#4a2004"/>
{star(505,150,92,"#fff3b0")}{star(250,190,46,"#ffffff",.95)}{star(770,170,56,"#7ff0e6")}{star(150,330,34,"#ffb3d1")}{star(866,340,40,"#fff3b0")}{star(380,90,28,"#ff9ac2")}{star(640,80,30,"#ffffff")}'''
open("a.html","w").write(f'<body style="margin:0"><svg width="1000" height="1000" viewBox="0 0 1000 1000">{art}<rect width="1000" height="1000" fill="url(#bg)"/><g transform="translate(75 62) scale(.85)">{box}</g></svg>')
sp="".join(star(random.uniform(40,2520),random.uniform(40,1400),random.uniform(8,26),random.choice(["#fff3b0","#7ff0e6","#ffb3d1","#fff"]),random.uniform(.35,.9)) for _ in range(90))
open("b.html","w").write(f'''<body style="margin:0"><svg width="2560" height="1440" viewBox="0 0 2560 1440">{art}<rect width="2560" height="1440" fill="url(#bg)"/>{sp}<rect x="480" y="490" width="1600" height="460" fill="#2a0e66" opacity=".45" rx="60" filter="url(#sh)"/><g transform="translate(540 520) scale(.4)">{box}</g>
<text x="985" y="745" font-family="Noto Sans Devanagari" font-weight="900" font-size="190" fill="#ffd75a" stroke="#2a0a50" stroke-width="16" paint-order="stroke">खुला पिटारा</text><text x="995" y="862" font-family="Noto Sans Devanagari" font-weight="700" font-size="66" fill="#fff" stroke="#2a0a50" stroke-width="8" paint-order="stroke">देखिए, आज क्या निकलता है!</text></svg>''')
