"""gochar.py YYYY-MM-DD: where every planet stands from each Moon sign (Lahiri, IST), classical good houses, vedha left out; Moon by nakshatra parts. Needs pyswisseph."""
import sys, swisseph as s
y,m,d=map(int,sys.argv[1].split("-")); s.set_sid_mode(s.SIDM_LAHIRI); F=s.FLG_MOSEPH|s.FLG_SIDEREAL|s.FLG_SPEED
R="मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
B={"सूर्य":(s.SUN,(3,6,10,11)),"चंद्र":(s.MOON,(1,3,6,7,10,11)),"मंगल":(s.MARS,(3,6,11)),"बुध":(s.MERCURY,(2,4,6,8,10,11)),"गुरु":(s.JUPITER,(2,5,7,9,11)),"शुक्र":(s.VENUS,(1,2,3,4,5,8,9,11,12)),"शनि":(s.SATURN,(3,6,11)),"राहु":(s.MEAN_NODE,(3,6,10,11))}
def at(h): return {k:s.calc_ut(s.julday(y,m,d,h-5.5),b,F)[0] for k,(b,_) in B.items()}
for h in (9,21):
    P=at(h); print(f"\n{sys.argv[1]} {h}:00", ", ".join(f"{k} {R[int(p[0]//30)]} {p[0]%30:.1f}{' वक्री' if p[3]<0 and k!='राहु' else ''}" for k,p in P.items()))
    for i,r in enumerate(R):
        H={k:(int(p[0]//30)-i)%12+1 for k,p in P.items()}; good=[f"{k}{H[k]}" for k in H if H[k] in B[k][1]]; bad=[f"{k}{H[k]}" for k in H if H[k] not in B[k][1]]
        print(f"{r:8} {len(good)} | अच्छे: {' '.join(good)} | कमज़ोर: {' '.join(bad)}")
