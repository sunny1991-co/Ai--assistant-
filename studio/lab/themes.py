"""Read only: are these channel handles taken? (channels.list by handle: 1 unit each, no search)"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr
H = "KuchApnaSa KuchApnaSaTV KuchApnaSaHindi kuchapnasaofficial DekhoZara DekhoZaraTV DekhoZaraHindi ApniSiBaat ApniSiBaatHindi ApniSiBaatein DilWaliScreen DilSeDekho DilSeDekhoHindi RangManch RangKhidki KhidkiWaliDuniya MithiKhidki AangTV AanganTales AanganHindi MeraAangan ApnaAanganHindi ApnaAanganTV ApnaPitara PitaraHindi KhulaPitara KhulaPitaraHindi ApniSiKahani ApniSiDuniya ApniSiDuniyaHindi".split()
def one(h):
    try:
        c = cr.get("channels", {"part": "snippet,statistics", "forHandle": "@" + h}).get("items", [])
        return f"NAME @{h} | " + (f"TAKEN {c[0]['snippet']['title']} | subs {c[0]['statistics'].get('subscriberCount')} | videos {c[0]['statistics']['videoCount']}" if c else "free")
    except Exception as e: return f"NAME @{h} {type(e).__name__} {str(e)[:80]}"  # noqa: BLE001,E701
with ThreadPoolExecutor(4) as p: print("\n".join(p.map(one, H)), flush=True)
