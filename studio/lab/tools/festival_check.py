import swisseph as swe, datetime as dt
LAT,LON=28.6139,77.209
swe.set_topo(LON,LAT,216)
def tithi(j): 
    s=swe.calc_ut(j,0)[0][0]; m=swe.calc_ut(j,1)[0][0]; return ((m-s)%360)/12
def rs(d,what): 
    j=swe.julday(d.year,d.month,d.day,-5.5); return swe.rise_trans(j,0,what|swe.BIT_DISC_CENTER*0,(LON,LAT,216))[1][0]
def ist(j): 
    y,m,d,h=swe.revjul(j+5.5/24); return f"{int(h):02d}:{int(h%1*60):02d}"
n=lambda t:("शु" if t<15 else "कृ")+str(int(t%15)+1)
for name,a in [("Makar",(1,13)),("Vasant",(2,10)),("Shivratri",(3,5)),("Holi",(3,20)),("Navratri1",(4,6)),("RamNavami",(4,14)),("Hanuman",(4,19)),("Akshaya",(5,8)),("GuruP",(7,17)),("Rakhi",(8,16)),("Janm",(8,24)),("Ganesh",(9,3)),("Navratri2",(9,29)),("Dussehra",(10,8)),("Karwa",(10,17)),("Dhanteras",(10,26)),("Diwali",(10,28)),("Chhath",(11,3))]:
    for k in range(3 if name!="Dhanteras" else 5):
        d=dt.date(2027,*a)+dt.timedelta(k); r=rs(d,swe.CALC_RISE); s=rs(d,swe.CALC_SET); noon=(r+s)/2; mid=s+(rs(d+dt.timedelta(1),swe.CALC_RISE)-s)/2; print(name,d.strftime("%d %b %a"),"sunrise",n(tithi(r)),"noon",n(tithi(noon)),"aparahna",n(tithi(r+(s-r)*.7)),"dusk",n(tithi(s+.03)),"midnight",n(tithi(mid)))
swe.set_sid_mode(swe.SIDM_LAHIRI)
j=swe.julday(2027,1,14,0)
while swe.calc_ut(j,0,swe.FLG_SIDEREAL)[0][0]<270 : j+=1/1440
print("Sun in Makar",swe.revjul(j+5.5/24))
