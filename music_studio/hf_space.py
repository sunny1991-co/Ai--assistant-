"""Make songs on the official ACE-Step 1.5 Hugging Face Space (free ZeroGPU quota).

Uses the Space's public Gradio API with reviewed lyrics only (no LLM thinking,
to keep each song inside the free daily GPU minutes). Each song is checked
with the same technical acceptance as the Kaggle path.
"""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ace_client import LANGUAGES, PRESETS, VOCAL  # noqa: E402

SPACE = "ACE-Music/Ace-Step-v1.5"
ENDPOINT = "/generation_wrapper"
# The Space offers two DiT models; if its default (XL) is not loaded, use the turbo one.
MODELS = ("acestep-v15-xl-turbo", "acestep-v15-turbo")
# Gradio parameter names of /generation_wrapper, read from the Space's API listing.
FIELDS = {"mode": "generation_mode", "caption": "param_4", "lyrics": "param_5", "bpm": "param_6",
          "language": "param_9", "duration": "param_15", "batch": "param_16", "format": "param_30",
          "thinking": "param_32", "scores": "param_43", "lrc": "param_44", "autogen": "param_49"}


def build_kwargs(api_params, genre, lyrics, duration):
    """Start from the Space's own defaults, then set only the fields we need."""
    if genre not in PRESETS or not lyrics.strip() or not 10 <= duration <= 180:
        raise ValueError("Choose a supported genre, nonempty lyrics and 10–180 seconds.")
    names = {p["parameter_name"]: p for p in api_params}
    missing = [n for n in FIELDS.values() if n not in names]
    if missing:
        raise RuntimeError("The Space's API changed; missing parameters: " + ", ".join(missing))
    kwargs = {n: ("" if p.get("parameter_default") is None and p.get("component") == "Textbox" else p.get("parameter_default"))
              for n, p in names.items()}
    bpm, style = PRESETS[genre]
    kwargs.update({FIELDS["mode"]: "custom", FIELDS["caption"]: style + ". " + VOCAL,
                   FIELDS["lyrics"]: lyrics.strip(), FIELDS["bpm"]: bpm,
                   FIELDS["language"]: LANGUAGES.get(genre, "hi"), FIELDS["duration"]: duration,
                   FIELDS["batch"]: 1, FIELDS["format"]: "mp3", FIELDS["thinking"]: False,
                   FIELDS["scores"]: False, FIELDS["lrc"]: False, FIELDS["autogen"]: False})
    return kwargs


def _paths(item):
    """Yield file paths from Gradio outputs: plain paths, FileData dicts or update dicts."""
    if isinstance(item, str):
        yield item
    elif isinstance(item, dict):
        for key in ("path", "value", "name"):
            if key in item:
                yield from _paths(item[key])
    elif isinstance(item, (list, tuple)):
        for sub in item:
            yield from _paths(sub)


def first_audio(*outputs):
    """Search the newest output first; return the first existing audio file."""
    for result in reversed(outputs):
        for path in _paths(list(result) if isinstance(result, (list, tuple)) else [result]):
            if path.lower().endswith((".mp3", ".wav", ".flac", ".ogg")) and Path(path).is_file():
                return Path(path)
    raise RuntimeError("The Space returned no audio file")


def status_text(result):
    """The Space's own status and details messages (outputs 9 and 10), shortened."""
    if not isinstance(result, (list, tuple)):
        return ""
    texts = [r for r in result[9:11] if isinstance(r, str) and r.strip()]
    return " | ".join(t.strip().replace("\n", " ")[:300] for t in texts)


def main():
    from gradio_client import Client
    from acceptance import inspect_audio
    sys.path.insert(0, str(HERE))
    from kaggle_submit import parse_request
    jobs = parse_request(json.loads((HERE/"hf_request.json").read_text(encoding="utf8")))
    if any(not j["lyrics_file"] for j in jobs):
        raise SystemExit("The free Space path needs reviewed lyrics_file for every song.")
    token = os.environ.get("HF_TOKEN") or None
    print("Hugging Face account:", "yes (free daily quota)" if token else "no (anonymous, smallest quota)")
    try:
        client = Client(SPACE, token=token, verbose=False)      # gradio_client >= 1.0
    except TypeError:
        client = Client(SPACE, hf_token=token, verbose=False)   # older releases
    api = client.view_api(print_info=False, return_format="dict")["named_endpoints"].get(ENDPOINT)
    if not api:
        raise SystemExit("The Space no longer offers " + ENDPOINT)
    out_root = Path("music_hf_output")
    out_root.mkdir(exist_ok=True)
    import time
    for n, job in enumerate(jobs, 1):
        out = out_root / f"song_{n}"
        out.mkdir()
        lyrics = Path(job["lyrics_file"]).read_text(encoding="utf8")
        kwargs = build_kwargs(api["parameters"], job["genre"], lyrics, job["duration"])
        report = {"technical_passed": False, "human_review": "pending", "publish_ready": False,
                  "source": "huggingface-space:" + SPACE, "genre": job["genre"], "topic": job["topic"]}
        try:
            for model in MODELS:
                kwargs["selected_model"] = model
                t = time.monotonic()
                job_handle = client.submit(api_name=ENDPOINT, **kwargs)
                try:
                    job_handle.result()
                finally:
                    outputs = list(job_handle.outputs())
                    report["generation_seconds"] = round(time.monotonic() - t)
                    messages = [m for m in (status_text(o) for o in outputs[-3:]) if m]
                    print(f"[{model}] Space updates: {len(outputs)}")
                    for msg in messages:
                        print("Space status:", msg)
                if not any("not fully initialized" in m for m in messages):
                    break
            report["model"] = model
            shutil.copy(first_audio(*outputs), out/"song.mp3")
            (out/"generated_lyrics.txt").write_text(lyrics, encoding="utf8")
            report.update(inspect_audio(out/"song.mp3", job["duration"]))
            report["technical_passed"] = True
            print(f"Song {n} ready in {report['generation_seconds']}s, {report['duration_seconds']:.0f}s audio")
        finally:
            (out/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
