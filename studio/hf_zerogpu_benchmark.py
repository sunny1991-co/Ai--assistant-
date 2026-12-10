"""One opt-in, free-account-only ZeroGPU benchmark, never a paid endpoint."""
import argparse
import json
import os
from pathlib import Path
import shutil
import time
from kaggle_mp4_import import inspect_video

SPACE = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"
ENDPOINT = "/generate_video"
SCENES = {
    "rashifal": ("assets/rashifal-cover.jpg", "Natural cinematic slow camera movement, stable geometry, realistic lighting, no text or distortion"),
    "ram-katha": ("preview_art/ram-opening-0.jpg", "Cinematic devotional Indian epic, subtle natural movement of the visible subjects and environment, gentle camera push, preserve faces, clothes, composition and identity, no new people or text"),
    "makeover": ("preview_art/makeover-0.jpg", "Slow smooth wide camera movement through the existing room, preserve all furniture, room geometry and perspective, realistic light, no object substitution or text"),
}

def scene_spec(scene):
    if scene not in SCENES:
        raise ValueError("Unknown public scene")
    path, prompt = SCENES[scene]
    image = Path(__file__).parent / path
    if not image.is_file():
        raise ValueError("Missing public scene image")
    return image, prompt

def ensure_free_user(info):
    if info.get("type") != "user" or info.get("isPro") is not False or info.get("canPay") is not False:
        raise RuntimeError("Free personal account not verified; no GPU request")

def ensure_quota(quota):
    # The provider's published duration formula for this fixed three-second
    # four-step sample reserves less than 90 GPU seconds. Use a safety margin.
    if quota.base <= 0 or quota.remaining < 90 or quota.overquota_used != 0:
        raise RuntimeError("Insufficient verified free GPU quota; no GPU request")

def ensure_schema(schema):
    expected = ["input_image", "prompt", "steps", "negative_prompt", "duration_seconds",
                "guidance_scale", "guidance_scale_2", "seed", "randomize_seed"]
    endpoint = schema.get("named_endpoints", {}).get(ENDPOINT, {})
    actual = [p.get("parameter_name") for p in endpoint.get("parameters", [])]
    if actual != expected:
        raise RuntimeError("Video API parameter order changed; no GPU request")

def run_benchmark(image, output, token, scene="rashifal"):
    expected_image, prompt = scene_spec(scene)
    if image.resolve() != expected_image.resolve():
        raise ValueError("Image must match public scene preset")
    from huggingface_hub import HfApi
    from gradio_client import Client, handle_file
    api = HfApi(token=token)
    ensure_free_user(api.whoami())
    quota = api.get_zero_gpu_quota()
    ensure_quota(quota)
    runtime = api.get_space_runtime(SPACE)
    if str(runtime.stage) != "RUNNING" or str(runtime.hardware) != "zero-a10g":
        # HF may expose a different name for ZeroGPU; stop rather than guess.
        raise RuntimeError("Expected running ZeroGPU hardware not verified; no GPU request")
    client = Client(SPACE, token=token, verbose=False)
    schema = client.view_api(print_info=False, return_format="dict")
    ensure_schema(schema)
    output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    job = client.submit(handle_file(str(image)),
                        prompt,
                        4, "flicker, blur, distorted geometry, text", 3.0, 1.0, 1.0, 42, False,
                        api_name=ENDPOINT)
    try:
        result = job.result(timeout=240)
    except Exception:
        job.cancel()
        raise RuntimeError("ZeroGPU request did not complete; no retry") from None
    elapsed = time.monotonic() - start
    video = result[0]
    if isinstance(video, dict):
        video = video.get("video")
    if not isinstance(video, str) or not Path(video).is_file():
        raise RuntimeError("No local video returned")
    dest = output / "sample.mp4"
    shutil.copyfile(video, dest)
    report = {"provider": "HF ZeroGPU", "space": SPACE, "requested_seconds": 3, "scene": scene,
              "free_gpu_seconds_before": quota.remaining,
              "wall_seconds_including_queue": round(elapsed, 2),
              "visual_quality_reviewed": False, **inspect_video(dest)}
    (output / "benchmark.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--scene", choices=tuple(SCENES), default="rashifal")
    args = p.parse_args()
    if os.getenv("HF_FREE_TEST_CONFIRMED") != "true" or not os.getenv("HF_TOKEN"):
        raise SystemExit("Free-account confirmation and HF_TOKEN required; no GPU request")
    try:
        image, _ = scene_spec(args.scene)
        run_benchmark(image, args.output, os.environ["HF_TOKEN"], args.scene)
    except RuntimeError as exc:
        # Only our fixed guard messages may be reported, not provider responses.
        allowed = ("Free personal account not verified; no GPU request",
                   "Insufficient verified free GPU quota; no GPU request",
                   "Expected running ZeroGPU hardware not verified; no GPU request",
                   "Video API parameter order changed; no GPU request",
                   "ZeroGPU request did not complete; no retry", "No local video returned")
        raise SystemExit(str(exc) if str(exc) in allowed else "Benchmark stopped: RuntimeError") from None
    except Exception as exc:
        raise SystemExit("Benchmark stopped: " + type(exc).__name__) from None

if __name__ == "__main__":
    main()
