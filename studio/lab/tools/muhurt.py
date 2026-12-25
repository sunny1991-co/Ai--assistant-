"""muhurt.py YYYY-MM-DD [lat lon]: what the day holds, with clock times (IST, Delhi if no place is given; Lahiri). Needs pyswisseph."""
import sys, swisseph as s
D=sys.argv[1]; la,lo=map(float,sys.argv[2:4]) if len(sys.argv)>3 else (28.6139,77.2090); y,m,d=map(int,D.split("-")); s.set_sid_mode(s.SIDM_LAHIRI); F=s.FLG_MOSEPH|s.FLG_SIDEREAL
N="अश्विनी भरणी कृत्तिका रोहिणी मृगशिरा आर्द्रा पुनर्वसु पुष्य आश्लेषा मघा पूर्वाफाल्गुनी उत्तराफाल्गुनी हस्त चित्रा स्वाति विशाखा अनुराधा ज्येष्ठा मूल पूर्वाषाढ़ा उत्तराषाढ़ा श्रवण धनिष्ठा शतभिषा पूर्वाभाद्रपद उत्तराभाद्रपद रेवती".split()
R="मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split(); W="सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार रविवार".split()
T="प्रतिपदा द्वितीया तृतीया चतुर्थी पंचमी षष्ठी सप्तमी अष्टमी नवमी दशमी एकादशी द्वादशी त्रयोदशी चतुर्दशी".split()
j0=s.julday(y,m,d,-5.5); lon=lambda j,b:s.calc_ut(j,b,F)[0][0]
def clock(j): h=(j-j0)*24*60; h=int(h+.5); return f"{h//60%24:02d}:{h%60:02d}"+(" (अगले दिन)" if h>=1440 else "")
rise=lambda k:s.rise_trans(j0,s.SUN,k,(lo,la,0),0,0,s.FLG_MOSEPH)[1][0]
up,down=rise(s.CALC_RISE),rise(s.CALC_SET); L=down-up; wd=int(j0+.5+.3)%7
nak=lambda j:int(lon(j,s.MOON)/(360/27)); tit=lambda j:int(((lon(j,s.MOON)-lon(j,s.SUN))%360)/12); sign=lambda j:int(lon(j,s.MOON)/30)
def ends(f):
    a=up; v=f(a)
    while f(a)==v and a<up+1.5: a+=1/96
    lo_,hi=a-1/96,a
    for _ in range(22): mid=(lo_+hi)/2; lo_,hi=(mid,hi) if f(mid)==v else (lo_,mid)
    return v,hi
n,ne=ends(nak); t,te=ends(tit); r,re_=ends(sign); part={0:2,1:7,2:5,3:6,4:4,5:3,6:8}[wd]
name=(T+["पूर्णिमा"])[t] if t<15 else (T+["अमावस्या"])[t-15]
print(D,W[wd]); print("सूर्योदय",clock(up),"सूर्यास्त",clock(down)); print("तिथि","शुक्ल" if t<15 else "कृष्ण",name,"तक",clock(te)); print("नक्षत्र",N[n],"तक",clock(ne),"फिर",N[(n+1)%27]); print("चंद्र राशि",R[r],"तक",clock(re_) if re_-up<1.2 else "पूरे दिन")
if wd!=2: print("अभिजित",clock(up+L*7/15),"से",clock(up+L*8/15))
print("राहु काल",clock(up+L*(part-1)/8),"से",clock(up+L*part/8))
S={6:(18,11,20,25,12,0,7),0:(21,3,4,7,16),1:(0,25,2,8),2:(3,16,12,2,4),3:(26,16,0,6,7),4:(26,16,0,6,21),5:(21,3,14)}[wd]          # Sarvartha Siddhi: weekday and nakshatra
end=min(ne,up+1)
if n in S: print("सर्वार्थ सिद्धि योग",clock(up),"से",clock(end))
elif (n+1)%27 in S and ne<up+1: print("सर्वार्थ सिद्धि योग",clock(ne),"से",clock(up+1))
if n==7 and wd in (3,6): print({3:"गुरु पुष्य",6:"रवि पुष्य"}[wd],clock(up),"से",clock(end))
