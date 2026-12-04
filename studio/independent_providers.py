"""Independent image routing. Optional paid fallback is disabled unless explicitly configured."""
import os
from pathlib import Path
import media

class ImageProviders:
    def __init__(self, fallback_limit=None):
        # Token alone does not authorize spending. Explicit per-run request ceiling required.
        self.token = os.getenv("INDEPENDENT_HF_TOKEN", "")
        self.limit = int(os.getenv("INDEPENDENT_HF_MAX_IMAGES", "0") if fallback_limit is None else fallback_limit)
        if not 0 <= self.limit <= 8:
            raise ValueError("INDEPENDENT_HF_MAX_IMAGES must be 0..8")
        self.attempts = 0
        self.cf_available = True

    def hf_image(self, prompt, destination):
        from huggingface_hub import InferenceClient
        client = InferenceClient(provider="fal-ai", api_key=self.token, timeout=120)
        # Fixed model and provider; no unrestricted provider switching or retries.
        im = client.text_to_image(prompt, model="black-forest-labs/FLUX.1-schnell")
        if min(im.size) < 512:
            raise RuntimeError("Fallback image is too small")
        tmp = Path(destination).with_suffix(".tmp")
        im.convert("RGB").save(tmp, format="JPEG", quality=95)
        tmp.replace(destination)

    def make_images(self, work, lines, style):
        for line in lines:
            dst = Path(media.image_file(str(work), line["image"]))
            if dst.exists():
                continue
            if self.cf_available:
                try:
                    media.make_images(str(work), [line], style=style)
                    continue
                except RuntimeError as exc:
                    # Never treat policy refusals, invalid credentials or arbitrary failures as quota.
                    if "daily free picture limit" not in str(exc).lower():
                        raise
                    self.cf_available = False
                    print("Cloudflare limit reached; quota circuit open for this run.", flush=True)
            if not self.token or self.attempts >= self.limit:
                raise RuntimeError("IMAGE_QUOTA_PAUSED: Cloudflare unavailable; optional fallback disabled or request ceiling reached. Resume after quota reset.")
            self.attempts += 1
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                self.hf_image(style + line["image"], dst)
            except Exception as exc:
                # Do not expose credentials, full provider response or retry paid calls.
                raise RuntimeError("HF fallback stopped: " + type(exc).__name__) from None
            print(f"Optional HF image {self.attempts}/{self.limit} saved.", flush=True)
