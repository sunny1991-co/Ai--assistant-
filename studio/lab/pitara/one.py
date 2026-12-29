"""Read only: the published film as YouTube shows it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for i in ('T2LLtJm9Uck', 'sDPVvmqEkno', 'vqZvjuec6s8'):
    x = cr.get("videos", {"part": "snippet,status,contentDetails,statistics", "id": i})["items"][0]; s = x["snippet"]
    print("ONE", x["statistics"], i, x["status"]["privacyStatus"], s["publishedAt"], x["contentDetails"]["duration"], s["categoryId"], s.get("defaultAudioLanguage"), len(s.get("tags", [])), "tags |", s["title"], "|", s["channelTitle"], "| max thumb", "maxres" in s["thumbnails"]); print("ONE", s["description"][:700].replace("\n", " / "))
# REFS: the links ChatGPT named in its reports, as YouTube counts them
R = ['9BmwlkPDWrM', 'z2-X3Clno_0', 'JF8WuiZMwNg', 'Zk67w3JO2NM', 'Hl4yxPm8ieY', 'DrcCTgwbsjc', '48W1T6Z4EF8', 'r4HusFmN4uw', 'Jc79vCNfnHI', 'SYqi_-4rbPQ', 'L6TYFyDm5Io', 'Eaq63zhmD0g', '9szhjhO9epA', 'iO28XdDz9m4', 'kp33ZprO0Ck', '7NwxMyqUyJw', '1t4dOPxKgrY', 'UukRgqzk-KE', '2txpbrjnLiY', '5cVX3eq6NUQ', 'ehUIlhKhzDA', 'rwA1QVsbD6g', 'w5ebcowAJD8', 'JoWMmUsLaKU', 'b41hUGwlqMM', 'wCcARVbL_Dk', '1I1vxu5qIUM']
got = {x["id"]: x for x in cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(R), "maxResults": 50})["items"]}
for i in R:
    x = got.get(i); print("REF", i, "GONE" if not x else (x["statistics"].get("viewCount"), x["snippet"]["publishedAt"][:10], x["contentDetails"]["duration"], x["snippet"]["channelTitle"], x["snippet"]["title"][:70]))
