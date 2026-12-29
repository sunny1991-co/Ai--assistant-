"""Read only: the published film as YouTube shows it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for i in ("aIx3zg2nQaA", "PEqOf70x0lg", "vqZvjuec6s8"):
    x = cr.get("videos", {"part": "snippet,status,contentDetails,statistics", "id": i})["items"][0]; s = x["snippet"]
    print("ONE", x["statistics"], i, x["status"]["privacyStatus"], s["publishedAt"], x["contentDetails"]["duration"], s["categoryId"], s.get("defaultAudioLanguage"), len(s.get("tags", [])), "tags |", s["title"], "|", s["channelTitle"], "| max thumb", "maxres" in s["thumbnails"]); print("ONE", s["description"][:420].replace("\n", " / "))
