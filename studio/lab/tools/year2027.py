"""All sign changes, turns (retrograde) and eclipses of 2027, Lahiri, IST; for the films "<sign> 2027". python year2027.py > ../rashi/year-2027.txt"""
import swisseph as s, datetime as D
s.set_sid_mode(s.SIDM_LAHIRI); S="मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split(); F=s.FLG_MOSEPH|s.FLG_SIDEREAL|s.FLG_SPEED
P={"सूर्य":0,"बुध":2,"शुक्र":3,"मंगल":4,"गुरु":5,"शनि":6,"राहु":s.MEAN_NODE}; pos=lambda j,p:s.calc_ut(j,p,F)[0]
def ist(j): y,m,d,h=s.revjul(j+5.5/24); return (D.datetime(y,m,d)+D.timedelta(hours=h)).strftime("%d %b %H:%M")
a=s.julday(2027,1,1,-5.5); b=a+365
def cut(f,x,y):
    v=f(x)
    for _ in range(40):
        m=(x+y)/2
        if f(m)==v:x=m
        else:y=m
    return y
for n,p in P.items():
    sg=lambda j:int(pos(j,p)[0]//30); vk=lambda j:pos(j,p)[3]<0; L=[]; j=a; print(n,"| 1 Jan:",S[sg(a)],"वक्री" if vk(a) and p<7 else "")
    while j<b:
        if sg(j)!=sg(j+.5): t=cut(sg,j,j+.5); L.append((t,"-> "+S[sg(t)]))
        if p<7 and vk(j)!=vk(j+.5): t=cut(vk,j,j+.5); L.append((t,"वक्री" if vk(t+.01) else "मार्गी"))
        j+=.5
    print("   "+"; ".join(ist(t)+" "+w for t,w in sorted(L)))
j=a
while 1:
    r=s.sol_eclipse_when_glob(j,s.FLG_MOSEPH); t=r[1][0]
    if t>b: break
    lo=s.sol_eclipse_when_loc(t-1,(77.2,28.6,200),s.FLG_MOSEPH); print("सूर्य ग्रहण",ist(t),"दिल्ली से दिखेगा" if abs(lo[1][0]-t)<.3 else "दिल्ली से नहीं"); j=t+5
j=a
while 1:
    r=s.lun_eclipse_when(j,s.FLG_MOSEPH); t=r[1][0]
    if t>b: break
    print("चंद्र ग्रहण",ist(t),{4:"पूर्ण",16:"आंशिक",64:"उपच्छाया"}.get(r[0]&84,r[0])); j=t+5
