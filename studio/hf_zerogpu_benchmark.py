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

def ensure_free_user(info):
    if info.get("type") != "user" or info.get("isPro") is not False or info.get("canPay") is not False:
        raise RuntimeError("Free personal account not verified; no GPU request")

def ensure_schema(schema):
    expected = ["input_image", "prompt", "steps", "negative_prompt", "duration_seconds",
                "guidance_scale", "guidance_scale_2", "seed", "randomize_seed"]
    endpoint = schema.get("named_endpoints", {}).get(ENDPOINT, {})
    actual = [p.get("parameter_name") for p in endpoint.get("parameters", [])]
    if actual != expected:
        raise RuntimeError("Video API parameter order changed; no GPU request")

def run_benchmark(image, output, token):
    from huggingface_hub import HfApi
    from gradio_client import Client, handle_file
    api = HfApi(token=token)
    ensure_free_user(api.whoami())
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
                        "Natural cinematic slow camera movement, stable geometry, realistic lighting, no text or distortion",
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
    report = {"provider": "HF ZeroGPU", "space": SPACE, "requested_seconds": 3,
              "wall_seconds_including_queue": round(elapsed, 2),
              "visual_quality_reviewed": False, **inspect_video(dest)}
    (output / "benchmark.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if os.getenv("HF_FREE_TEST_CONFIRMED") != "true" or not os.getenv("HF_TOKEN"):
        raise SystemExit("Free-account confirmation and HF_TOKEN required; no GPU request")
    try:
        run_benchmark(Path(__file__).parent / "assets/rashifal-cover.jpg", args.output, os.environ["HF_TOKEN"])
    except Exception as exc:
        raise SystemExit("Benchmark stopped: " + type(exc).__name__) from None

if __name__ == "__main__":
    main()
