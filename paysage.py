"""Nocturne • illustration vectorielle originale du bureau, sans téléchargement."""
from math import sin, pi
from random import Random


PAYSAGES = {"Nocturne": 0, "Boréale": -75, "Crépuscule": 86}


def recolorer(svg, angle):
    import colorsys
    import re

    def pivoter(m):
        rgb = bytes.fromhex(m[1])
        h, s, v = colorsys.rgb_to_hsv(*(c/255 for c in rgb))
        if h < .4 or s < .12:
            return m[0]
        couleur = colorsys.hsv_to_rgb((h + angle/360) % 1, s, v)
        return "#" + bytes(round(c*255) for c in couleur).hex()

    return re.sub(r"#([a-f0-9]{6})", pivoter, svg) if angle else svg


def dessiner(chemin, nom="Nocturne"):
    rng = Random(486)
    rnd = rng.uniform
    ciel = ['''<svg xmlns="http://www.w3.org/2000/svg" width="2160" height="1350" viewBox="0 0 1920 1200">
<defs>
 <linearGradient id="sky" x2="0" y2="1">
 <stop stop-color="#0b0925"/><stop offset=".23" stop-color="#25185d"/>
 <stop offset=".50" stop-color="#5a38b2"/><stop offset=".76" stop-color="#b472e5"/>
 <stop offset="1" stop-color="#ffbac5"/></linearGradient>
 <radialGradient id="sun"><stop stop-color="#ffdeab"/><stop offset=".46" stop-color="#ff999a" stop-opacity=".58"/>
 <stop offset="1" stop-color="#fe7ad1" stop-opacity="0"/></radialGradient>
 <radialGradient id="glow"><stop stop-color="#ffebfa" stop-opacity=".32"/>
 <stop offset="1" stop-color="#e7adff" stop-opacity="0"/></radialGradient>
 <linearGradient id="mist" x2=".24" y2="1">
 <stop stop-color="#43dfff" stop-opacity="0"/><stop offset=".67" stop-color="#926aff" stop-opacity=".25"/>
 <stop offset="1" stop-color="#e7a9ff" stop-opacity=".82"/></linearGradient>
 <linearGradient id="water" x2="0" y2="1">
 <stop stop-color="#a96ee1"/><stop offset=".35" stop-color="#563aae"/>
 <stop offset="1" stop-color="#141138"/></linearGradient>
 <linearGradient id="tail"><stop stop-color="#f8eeff" stop-opacity="0"/><stop offset="1" stop-color="#f8eeff"/></linearGradient>
</defs>
<rect width="1920" height="805" fill="url(#sky)"/>
<ellipse cx="1188" cy="767" rx="1000" ry="516" fill="url(#sun)"/>''']
    add = ciel.append
    for _ in range(940):
        x, y = rnd(0, 1920), rnd(0, 660)
        r = 0.42 + rng.random()**6 * 1.53
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#f3edff" opacity="{rnd(.26,.97)*(1-y/760):.2f}"/>')
        if r > 1.79:
            add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="url(#glow)"/>')
    # Voiles de lumière et deux étoiles filantes.
    for i in range(48):
        add(f'<path d="M-50 {470+i*3} C500 {80+6*i} 680 {420-i} 1130 {-60-i*5} L-50 -560Z" fill="url(#mist)" opacity=".006"/>')
    add('''<path d="M623 134 l-310 144 37 -19Z" fill="url(#tail)" transform="rotate(180 468 206)" opacity=".74"/>
<path d="M1454 224l260 -123 -258 126Z" fill="url(#tail)" opacity=".72"/>
<circle cx="1240" cy="360" r="290" fill="url(#glow)"/>
<circle cx="1240" cy="360" r="155" fill="url(#glow)"/>
<path d="M1240 271 A89 89 0 1 0 1329 360 A76 76 0 0 1 1240 271" fill="#fff5ec"/>''')

    def ridge(points, shade, rough, forest=0, floor=805):
        line = []
        def split(x, y, u, v):
            if u-x < 3:
                line.append((int(x), min(int(y),floor-2)))
                return
            m = (x+u)/2
            n = (y+v)/2 + rnd(-1, 1)*rough*(u-x)**.66
            split(x, y, m, n)
            split(m, n, u, v)
        for a,b in zip(points,points[1:]):
            split(*a,*b)
        d = ' '.join(f'{x},{y}' for x,y in line)
        add(f'<path d="M{d} L{points[-1][0]} {points[-1][1]} V{floor} H{points[0][0]}Z" fill="{shade}"/>')
        if forest:
            trees = []
            for x,y in line:
                if rng.random() < .31:
                    continue
                h = int(forest*rnd(.25,1.42)*min(1,(floor-y)/32))
                w = max(1,int(h*.20))
                trees.append(f'M{x} {y-h}l{-w} {h+5}h{2*w}Z')
            add(f'<path d="{"".join(trees)}" fill="{shade}"/>')

    ridge([(0,545),(610,635),(810,560),(907,629),(986,611),(1072,657),(1170,626),(1360,692),(1920,499)],'#a365b8',.72)
    ridge([(0,490),(490,680),(681,618),(870,670),(1005,718),(1176,668),(1270,680),(1460,583),(1575,625),(1920,420)],'#8051ac',.72)
    ridge([(0,510),(150,560),(425,416),(608,556),(692,542),(780,615),(937,682),(1100,758),(1376,696),(1500,630),(1710,583),(1920,480)],'#5d3d9d',.87)
    ridge([(0,407),(205,555),(310,519),(550,660),(615,651),(730,709),(944,774),(1100,793),(1190,751),(1380,720),(1742,548),(1920,531)],'#422d80',.63,9)
    add('''<rect y="797" width="1920" height="403" fill="url(#water)"/>
<ellipse cx="1200" cy="787" rx="740" ry="150" fill="url(#sun)" opacity=".61"/>''')
    for _ in range(1280):
        y = rng.random()**2
        x = rng.gauss(1210,60+y*260) if rng.random()<.30 else rnd(0,1920)
        color = "#ffd8d4" if abs(x-1210)<220 else "#e4caff"
        add(f'<rect x="{x:.0f}" y="{798+402*y:.1f}" width="{rnd(4,64):.0f}" height="{rnd(.5,2.4):.1f}" fill="{color}" opacity="{rnd(.04,.44)*(1-y):.2f}"/>')
    ridge([(0,506),(136,608),(321,665),(551,755),(714,761),(928,812)],'#281e5d',.5,23,817)
    ridge([(1280,818),(1494,769),(1684,687),(1920,638)],'#302164',.48,25,822)
    ridge([(0,687),(300,769),(394,810),(633,869)],'#17153f',.42,50,875)
    ridge([(1410,886),(1640,820),(1776,760),(1920,733)],'#1c1749',.42,44,890)
    ridge([(0,884),(280,977),(476,1037),(660,1128),(1100,1230),(1470,1094),(1722,1004),(1920,927)],'#0a0a23',.52,0,1240)

    def pin(x,y,h):
        path = [f'M{x} {y-h}']
        for sign, steps in [(-1,range(1,60)),(1,range(59,0,-1))]:
            for i in steps:
                w = h*(i/60)**.68*sign*.156
                for frac in [rnd(.39,.73),rnd(.72,1.08)]:
                    path.append(f'L{x+w*frac:.0f} {y-h+h*i/64+abs(w)*frac*.59:.0f}')
        add(f'<path d="{"".join(path)}Z" fill="#0a0a23"/>')
    for _ in range(126):
        x = int(rnd(-30,540))
        h = int(rnd(30,300)*(1-x/620))
        pin(x,int(910+x*.37),h)
        pin(1920-x,int(956+x*.39),int(h*.92))
    pin(126,962,558)
    pin(231,1009,383)
    pin(1857,1020,499)
    pin(1687,1050,363)
    add("</svg>")
    chemin.write_text(recolorer("\n".join(ciel), PAYSAGES[nom]), encoding="utf-8")
