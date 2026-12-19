"""Owner (15 Dec): "kahani bhi automatic chale, pehle Google par search ho aur phir us par videos ban kar bhejo,
shorts aur long dono". Mon/Wed/Fri 06:00 IST (kahani-auto.yml): Gemini with Google Search grounding finds a story
idea people are searching for now, never one already made; episode.py then makes the ~10 minute episode and three
Shorts from it.

Only an IDEA is taken from the web: the story is told afresh by episode.py (no copied text, no plot of a TV serial,
film or recent book). The sources Google showed are kept in the run log for the owner to see.

    python3 studio/kahani_topic.py            → prints the idea on the last line; writes $GITHUB_OUTPUT idea=...
"""
import json
import os
import re
import subprocess
import sys

REPO = os.environ.get("GITHUB_REPOSITORY", "sunny1991-co/Ai--assistant-")


def made_titles():
    """Titles of episodes and kahani Shorts already published (so the same story is not made twice)."""
    try:
        out = subprocess.run(["gh", "api", f"repos/{REPO}/releases?per_page=100", "--jq", ".[].name"],
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [re.sub(r"^sanatan:\s*(एपिसोड|कहानी)\s*(नमूना\s*)?", "", l).strip()
            for l in out.splitlines() if re.match(r"^sanatan:\s*(एपिसोड|कहानी)", l)]


def prompt(made):
    done = "\n".join(f"- {t}" for t in made[:60]) or "- (अभी कोई नहीं)"
    return f"""आप "सनातन रहस्य" (हिंदी भक्ति-कथा YouTube चैनल) के लिए अगली कहानी का विषय चुन रहे हैं।
Google Search से देखिए कि भारत में इन दिनों लोग कौन-सी भक्ति / पौराणिक / लोक-कथाएँ या नैतिक कहानियाँ खोज रहे हैं
(आने वाले त्योहार, व्रत, मंदिर, देवी-देवता, संत-भक्त की कथाएँ)।
नियम:
- केवल परंपरा की कथाएँ या लोक-कथाएँ जो सबकी साझा विरासत हैं; किसी TV सीरियल, फ़िल्म, या हाल की किताब की कहानी नहीं।
- परिवार के साथ देखने लायक़; डर, हिंसा का विस्तार, या किसी समुदाय पर टिप्पणी नहीं।
- ये कहानियाँ पहले बन चुकी हैं, इन्हें या इनसे मिलती-जुलती न चुनें:
{done}
5 अलग विकल्प दीजिए, सबसे अच्छा पहले। केवल JSON लौटाइए:
{{"ideas": [{{"idea": "कथा का विचार, 4-12 शब्द, हिंदी में", "why": "लोग अभी क्यों खोज रहे हैं, 1 वाक्य"}}, ...]}}"""


def similar(a, b):
    """Rough Hindi word overlap, so "गरीब भक्त और भगवान" and "भगवान और गरीब भक्त" count as the same."""
    wa, wb = set(re.findall(r"[ऀ-ॿ]{2,}", a)), set(re.findall(r"[ऀ-ॿ]{2,}", b))
    stop = {"और", "की", "का", "के", "में", "से", "कथा", "कहानी"}
    wa, wb = wa - stop, wb - stop
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.6


def pick(reply, made):
    data = json.loads(reply[reply.find("{"):reply.rfind("}") + 1])
    for x in data.get("ideas", []):
        idea = " ".join(str(x.get("idea", "")).split())
        if 3 <= len(idea.split()) <= 14 and re.search(r"[ऀ-ॿ]", idea) and not any(similar(idea, t) for t in made):
            return idea, x.get("why", "")
    return None, ""


def main(ask=None):
    key = os.environ.get("GEMINI_API_KEY_KAHANI") or os.environ.get("GEMINI_API_KEY")
    cf = (os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN"))
    sarvam_key = os.environ.get("SARVAM_API_KEY")
    if not (key or all(cf) or sarvam_key) and ask is None:
        raise SystemExit("Gemini/Cloudflare/Sarvam key नहीं मिली")
    made = made_titles()
    if ask is None:
        import writer
        def ask(p):
            # 16 and 18 Dec: the Gemini quota was used up and no Kahani was made; Cloudflare, then Sarvam, pick
            # the topic then (without Google Search)
            if key:
                try:
                    text, found, label = writer.gemini(p, key)            # Google Search grounding first
                    print(f"खोज: {label}", flush=True)
                    for f in found[:8]:
                        print(f"  स्रोत: {f['name']} — {f['url']}", flush=True)
                    return text
                except Exception as exc:  # noqa: BLE001
                    print("Gemini नहीं चला, backup से विषय:", str(exc)[:120], flush=True)
            if all(cf):
                try:
                    return writer.cloudflare(p, *cf)[0]
                except Exception as exc:  # noqa: BLE001
                    print("Cloudflare नहीं चला:", str(exc)[:120], flush=True)
            if sarvam_key:
                return writer.sarvam(p, sarvam_key)[0]
            raise SystemExit("कोई AI नहीं चला (Gemini quota खत्म, backup key नहीं)")
    idea, why = pick(ask(prompt(made)), made)
    if not idea:
        raise SystemExit("नया विषय नहीं मिला (सब पहले बन चुके या उत्तर ठीक नहीं था)")
    print(f"चुना गया विषय: {idea} — {why}", flush=True)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"idea={idea}\n")
    print(idea)
    return idea


if __name__ == "__main__":
    main()
