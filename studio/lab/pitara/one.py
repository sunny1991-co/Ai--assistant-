"""Read only: titles, whole descriptions and tags of the strongest films of the two model channels."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for x in cr.get("videos", {"part": "snippet", "id": "jTJfm-e7WoY,tIsrfXtjWsk,EH8rYPDqUfM,1zDRcsfNzz8,3NEarKULADQ"})["items"]:
    s = x["snippet"]; print("ONE ==", x["id"], s["title"], "| lang", s.get("defaultAudioLanguage"), "| cat", s["categoryId"], "| tags", ", ".join(s.get("tags", []))[:500]); print("ONE", s["description"][:1500].replace("\n", " / "))
