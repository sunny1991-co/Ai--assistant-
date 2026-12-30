import urllib.request,urllib.parse,json,re
from concurrent.futures import ThreadPoolExecutor
def g(u): 
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=15).read()
    except Exception as e: return str(e).encode()
x=g("https://trends.google.com/trending/rss?geo=IN").decode("utf8","replace")
it=re.findall(r"<item>.*?<title>(.*?)</title>.*?<ht:approx_traffic>(.*?)</",x,re.S); print(len(x),x[:80] if not it else ""); print("TRENDS",it)
Q=["kumbh rashi","kumbh rashi 2027","kumbh rashi january 2027","कुंभ राशि","rashifal 2027","rashi 2027","makar sankranti","kedarnath","badrinath","kyu manate hain","business story hindi","balaji wafers","2027 mein","kahani"]
def s(q): 
    b=g("https://suggestqueries.google.com/complete/search?"+urllib.parse.urlencode(dict(client="firefox",ds="yt",hl="hi",gl="IN",q=q,oe="utf-8")))
    try: return q,json.loads(b.decode("utf8","replace"))[1]
    except Exception: return q,b[:100]
with ThreadPoolExecutor(3) as p:
    for q,r in p.map(s,Q): print("•",q,"→",r)
