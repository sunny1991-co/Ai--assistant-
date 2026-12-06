"""Opt-in low-request room continuity experiment; image edits, not native motion video."""
import base64
import io
import json
import os
from pathlib import Path
import urllib.request
import urllib.error
import uuid
from PIL import Image
import media

MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
SIZE = (576, 1024)

def reference_bytes(path):
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((504, 504), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=92)
        return buf.getvalue()

def multipart(prompt, refs, boundary):
    chunks = []
    for key, value in (("prompt", prompt), ("width", str(SIZE[0])), ("height", str(SIZE[1]))):
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    for i, ref in enumerate(refs):
        chunks.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="room.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode(), reference_bytes(ref), b"\r\n"])
    return b"".join(chunks) + f"--{boundary}--\r\n".encode()

def generate(prompt, refs, destination):
    acc, token = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_API_TOKEN")
    if not acc or not token:
        raise RuntimeError("Missing configured Cloudflare credentials")
    boundary = "room-" + uuid.uuid4().hex
    body = multipart(prompt, refs, boundary)
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{MODEL}", body,
        {"Authorization": "Bearer " + token, "Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Reference image request stopped (HTTP {exc.code}); no paid fallback or retry") from None
    raw = base64.b64decode(data["result"]["image"], validate=True)
    with Image.open(io.BytesIO(raw)) as im:
        if im.size != SIZE:
            raise RuntimeError(f"Unexpected reference output size: {im.size}")
        tmp = destination.with_suffix(".tmp")
        im.convert("RGB").save(tmp, format="JPEG", quality=95)
        tmp.replace(destination)

def make_images(work, lines, style):
    if not 5 <= len(lines) <= 6 or len({line["image"] for line in lines}) != len(lines):
        raise ValueError("Reference Short must have 5–6 distinct sequential stages")
    previous = first = None
    dirty = False
    for index, line in enumerate(lines):
        dest = Path(media.image_file(str(work), line["image"]))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and not dirty:
            with Image.open(dest) as im:
                valid = im.size == SIZE
                im.verify()
            if not valid:
                dest.unlink()
        if not dest.exists() or dirty:
            dirty = True  # rebuild dependent later stages after a missing image
            dest.unlink(missing_ok=True)
            refs = [] if index == 0 else [previous] if index == 1 else [previous, first]
            anchor = ("Establish a realistic Indian room seen from a fixed wide-angle doorway camera, show the entire space. "
                      if not refs else "Edit image 0 in place. Preserve its camera, walls, door, window, floor geometry and every unchanged object. "
                      + ("Image 1 is the original geometry reference, not the current furniture state. " if len(refs) == 2 else ""))
            generate(style + anchor + line["image"] + ". Full portrait composition, no collage, no words.", refs, dest)
        first = first or dest
        previous = dest

def render_scene(image, audio, duration, dst, width, height, previous, run):
    """Fixed framing. Never crop a full-room view or imply a real timelapse."""
    fps = 25
    duration = max(1/fps, round(duration * fps) / fps)
    vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
          f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p")
    loop = ["-loop", "1", "-framerate", str(fps)]
    if previous and str(previous) != str(image):
        seconds = min(.32, duration / 3)
        mix = f"A*(1-clip(T/{seconds:.4f},0,1))+B*clip(T/{seconds:.4f},0,1)"
        graph = f"[0:v]{vf}[a];[1:v]{vf}[b];[a][b]blend=all_expr='{mix}':shortest=1[v]"
        inputs = [*loop,"-i",previous,*loop,"-i",image,"-i",audio,"-filter_complex_threads","2","-filter_complex",graph,"-map","[v]","-map","2:a"]
    else:
        inputs = [*loop,"-i",image,"-i",audio,"-filter_threads","2","-vf",vf,"-map","0:v","-map","1:a"]
    run(*inputs,"-af","apad","-t",f"{duration:.3f}","-r",str(fps),"-c:v","libx264","-preset","veryfast","-crf","19","-threads","2","-c:a","aac","-ar","48000","-ac","2","-b:a","128k",dst)
