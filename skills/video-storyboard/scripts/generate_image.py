#!/usr/bin/env python3
"""Generate a single storyboard image using fal-ai/nano-banana-2.

Supports both base (text-to-image) and /edit (with reference images) endpoints.
If image_urls is provided in the config, the /edit endpoint is used automatically.

Usage:
    python3 generate_image.py --config /tmp/img_config.json

Config JSON format:
    {
        "prompt": "Cinematic description...",
        "output_path": "storyboards/project/S01_start.png",
        "aspect_ratio": "16:9",
        "resolution": "2K",
        "image_urls": ["https://..."]   // optional — triggers /edit endpoint
    }
"""

import os
import sys
import json
import argparse
from pathlib import Path

try:
    import fal_client
except ImportError:
    print("ERROR: fal-client not installed. Run: pip3 install fal-client")
    sys.exit(1)

try:
    import httpx

    def download_file(url, dest):
        with httpx.Client(follow_redirects=True, timeout=120) as client:
            resp = client.get(url)
            resp.raise_for_status()
            Path(dest).write_bytes(resp.content)
except ImportError:
    import urllib.request

    def download_file(url, dest):
        urllib.request.urlretrieve(url, dest)


def generate(prompt, output_path, aspect_ratio="16:9", resolution="2K", image_urls=None):
    if not os.environ.get("FAL_KEY"):
        print("ERROR: FAL_KEY environment variable not set.")
        sys.exit(1)

    use_edit = image_urls and len(image_urls) > 0
    model = "fal-ai/nano-banana-2/edit" if use_edit else "fal-ai/nano-banana-2"

    print(f"[image] Model: {model}")
    print(f"[image] Prompt: {prompt[:120]}{'...' if len(prompt) > 120 else ''}")
    print(f"[image] Aspect: {aspect_ratio} | Resolution: {resolution}")
    if use_edit:
        print(f"[image] Reference images: {len(image_urls)}")

    def on_queue_update(update):
        if hasattr(update, "logs"):
            for log in update.logs:
                print(f"[fal] {log.get('message', '')}")

    arguments = {
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
        "output_format": "png",
        "num_images": 1,
    }

    if use_edit:
        arguments["image_urls"] = image_urls

    result = fal_client.subscribe(
        model,
        arguments=arguments,
        with_logs=True,
        on_queue_update=on_queue_update,
    )

    images = result.get("images", [])
    if not images:
        print(f"ERROR: No images returned. Response: {json.dumps(result, indent=2)}")
        sys.exit(1)

    image_url = images[0]["url"]
    print(f"[image] Generated: {image_url[:80]}...")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    download_file(image_url, output_path)

    size_kb = Path(output_path).stat().st_size // 1024
    print(f"[image] Saved ({size_kb} KB): {output_path}")
    return output_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, help="Path to JSON config file")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text())

    prompt = config.get("prompt", "").strip()
    output_path = config.get("output_path", "").strip()
    if not prompt or not output_path:
        print("ERROR: 'prompt' and 'output_path' are required in config.")
        sys.exit(1)

    generate(
        prompt=prompt,
        output_path=output_path,
        aspect_ratio=config.get("aspect_ratio", "16:9"),
        resolution=config.get("resolution", "2K"),
        image_urls=config.get("image_urls"),
    )


if __name__ == "__main__":
    main()
