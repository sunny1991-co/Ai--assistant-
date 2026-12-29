"""Read only: are names and handles for the new channel already in use?"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for h in ("hindustankikahani", "hindustankikahanitv", "sachchahindustan", "sachchahindustantv", "desikidastaan", "deshkidastaan", "deshkidastaantv", "bharatkedastaan", "suniansunihindustan", "ansunahindustan", "ansunahindustantv"):
    x = cr.get("channels", {"part": "snippet,statistics", "forHandle": "@" + h}).get("items", [])
    print("HANDLE", h, [(c["snippet"]["title"], c["statistics"].get("subscriberCount"), c["statistics"].get("videoCount")) for c in x] or "FREE?")
for q in ("हिंदुस्तान की कहानी", "अनसुना हिंदुस्तान", "देश की दास्तान", "सच्चा हिंदुस्तान"):
    ids = [i["snippet"]["channelId"] for i in cr.get("search", {"part": "snippet", "type": "channel", "q": q, "maxResults": 8})["items"]]
    for c in cr.get("channels", {"part": "snippet,statistics", "id": ",".join(ids)}).get("items", []): print("NAME", q, "|", c["snippet"]["title"], c["statistics"].get("subscriberCount"), c["statistics"].get("videoCount"))
