"""Standalone ACE-Step 1.5 client; no paid cloud API or account automation."""
import argparse
import json
import os
import time
import urllib.request
from urllib.parse import urlsplit, urljoin
from pathlib import Path

PRESETS = {
    "bhakti": (95, "Hindi devotional, expressive Indian lead vocal, harmonium, tabla, bansuri, memorable opening chorus"),
    "hindi": (100, "Hindi melodic pop, warm expressive lead, acoustic guitar, piano, subtle percussion"),
    "sad": (72, "Hindi emotional ballad, intimate lead vocal, soft piano, strings, restrained percussion"),
    "punjabi": (112, "Punjabi folk pop, expressive Punjabi vocals, dhol, tumbi, warm bass, catchy chorus"),
    "haryanvi": (108, "Haryanvi folk pop, natural regional diction, dholak, harmonium, driving bass"),
    "dj": (128, "Indian dance pop, rhythmic lead, electronic bass, clear chorus, controlled beat drop"),
}
VOCAL = "Natural human phrasing, accurate native pronunciation, audible lyrics, no long intro, no imitation of existing singers or melodies."

LANGUAGES = {"punjabi": "pa", "haryanvi": "hi"}

def build_request(genre, lyrics, duration, thinking=False):
    """Reviewed lyrics: by default skip LLM "thinking" (much faster, no LLM needed)."""
    if genre not in PRESETS or not lyrics.strip() or not 10 <= duration <= 600:
        raise ValueError("Choose a supported genre, nonempty lyrics and 10–600 seconds.")
    bpm, style = PRESETS[genre]
    return {"task_type": "text2music", "caption": style + ". " + VOCAL,
            "lyrics": lyrics.strip(), "audio_duration": duration, "bpm": bpm,
            "audio_format": "mp3", "vocal_language": LANGUAGES.get(genre, "hi"),
            "thinking": thinking, "use_cot_caption": False, "use_cot_language": False, "batch_size": 1}

def build_auto_request(genre, topic, duration):
    params = build_request(genre, "placeholder", duration, thinking=True)
    if not topic.strip():
        raise ValueError("Enter a song topic")
    language = {"punjabi": "Punjabi (Gurmukhi)", "haryanvi": "Haryanvi (Devanagari)"}.get(genre, "Hindi (Devanagari)")
    params.pop("lyrics")
    params.update(sample_mode=True, sample_query=(f"Write an original {language} song about {topic.strip()}. "
        f"{params['caption']} Start with a short memorable sung hook, then distinct verses and chorus. "
        "Use natural idiomatic words, singable meter, and no copied lyrics. Keep vocals clear."))
    return params

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("Unexpected redirect from ACE server")

class AceClient:
    def __init__(self, base, key=None):
        self.base = base.rstrip("/")
        parsed = urlsplit(self.base)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Set an explicit ACE-Step server URL.")
        self.headers = {"Authorization": "Bearer " + key} if key else {}
        self.opener = urllib.request.build_opener(NoRedirect())
        self.last_song = None

    def request(self, path, payload=None):
        req = urllib.request.Request(self.base + path,
            data=None if payload is None else json.dumps(payload).encode("utf-8"),
            headers={**self.headers, "Content-Type": "application/json"})
        with self.opener.open(req, timeout=60) as response:
            result = json.load(response)
        if result.get("code", 200) not in (0, 200):
            raise RuntimeError(str(result.get("error") or result.get("message") or "ACE API error"))
        return result.get("data", result)

    def compose(self, params, output, timeout=900):
        self.last_song = None
        task = self.request("/release_task", params)
        task_id = task["task_id"]
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            rows = self.request("/query_result", {"task_id_list": [task_id]})
            for row in rows:
                if row.get("task_id", task_id) != task_id:
                    continue
                status = row.get("status")
                if status == 2:
                    raise RuntimeError("ACE generation failed: " + str(row.get("result")))
                if status == 1:
                    items = row["result"]
                    if isinstance(items, str):
                        items = json.loads(items)
                    for item in items:
                        if item.get("file"):
                            downloaded = self.download(item["file"], output)
                            self.last_song = {k: item[k] for k in ("lyrics", "prompt", "metas", "seed_value", "lm_model", "dit_model") if k in item}
                            return downloaded
                    raise RuntimeError("ACE returned no audio file")
            time.sleep(3)
        raise TimeoutError("ACE job did not complete; task ID: " + str(task_id))

    def download(self, path, output):
        # Keep the returned download on the configured server; do not send credentials elsewhere.
        url = urljoin(self.base + "/", path)
        origin = urlsplit(self.base)
        dest = urlsplit(url)
        if (dest.scheme, dest.netloc) != (origin.scheme, origin.netloc) or dest.path != "/v1/audio":
            raise ValueError("Unexpected ACE audio URL")
        with self.opener.open(urllib.request.Request(url, headers=self.headers), timeout=120) as response:
            data = response.read(100 * 1024 * 1024 + 1)
            if len(data) > 100 * 1024 * 1024 or not (data.startswith(b"ID3") or (len(data)>2 and data[0]==255 and data[1]&224==224)):
                raise ValueError("Expected an MP3 audio file under 100 MiB")
        Path(output).write_bytes(data)
        return output

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--genre", choices=PRESETS, default="bhakti")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--lyrics")
    source.add_argument("--topic")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--output", default="song.mp3")
    args = parser.parse_args()
    params = (build_request(args.genre, Path(args.lyrics).read_text(encoding="utf-8"), args.duration)
              if args.lyrics else build_auto_request(args.genre, args.topic, args.duration))
    print(AceClient(os.environ["ACE_STEP_URL"], os.environ.get("ACE_STEP_API_KEY")).compose(params, args.output))
