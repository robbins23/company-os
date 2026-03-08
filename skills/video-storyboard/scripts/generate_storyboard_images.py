#!/usr/bin/env python3
"""Generate all storyboard images in parallel using fal-ai/nano-banana-2.

Workflow:
  Phase 1: Upload character reference images to fal CDN
  Phase 2: Generate all start/end images (parallel where possible)
  Phase 3: Download and save results

Shots WITH character/environment attachments use the /edit endpoint.
Shots WITHOUT attachments use the base text-to-image endpoint.
End images that reference their start image are generated after the start image completes.

Usage:
    python3 generate_storyboard_images.py \
        --plan storyboards/my-video/plan.json \
        --characters-dir characters/ \
        --output-dir storyboards/my-video/ \
        --max-workers 8
"""

import os
import sys
import json
import argparse
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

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


# ── Phase 1: Upload reference images ────────────────────────────────────────

def find_character_image(characters_dir: Path, name: str) -> Path | None:
    """Find character image with any common extension (.png, .jpg, .jpeg, .webp)."""
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = characters_dir / f"{name}{ext}"
        if path.exists():
            return path
    return None


def upload_references(characters_dir: Path, character_names: list[str]) -> dict[str, str]:
    """Upload character reference images to fal CDN. Returns {name: cdn_url}."""
    mapping = {}
    for name in character_names:
        local_path = find_character_image(characters_dir, name)
        if not local_path:
            print(f"  [warn] Character image not found for: {name} in {characters_dir}")
            continue
        print(f"  [upload] {name}: uploading {local_path}...")
        cdn_url = fal_client.upload_file(str(local_path))
        mapping[name] = cdn_url
        print(f"  [upload] {name}: ✓ {cdn_url[:80]}...")
    return mapping


# ── Phase 2: Image generation ────────────────────────────────────────────────

def generate_image(
    shot_id: str,
    image_type: str,  # "start" or "end"
    prompt: str,
    aspect_ratio: str,
    resolution: str,
    image_urls: list[str] | None = None,
) -> tuple[str, str, str, int]:
    """Generate a single image. Returns (shot_id, image_type, fal_url, size_kb)."""
    label = f"{shot_id}_{image_type}"
    print(f"  [gen] {label}: submitting...")

    def on_queue_update(update):
        if hasattr(update, "logs"):
            for log in update.logs:
                msg = log.get("message", "").strip()
                if msg:
                    print(f"  [fal:{label}] {msg}")

    use_edit = image_urls and len(image_urls) > 0

    if use_edit:
        result = fal_client.subscribe(
            "fal-ai/nano-banana-2/edit",
            arguments={
                "prompt": prompt,
                "image_urls": image_urls,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "output_format": "png",
                "num_images": 1,
            },
            with_logs=True,
            on_queue_update=on_queue_update,
        )
    else:
        result = fal_client.subscribe(
            "fal-ai/nano-banana-2",
            arguments={
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "output_format": "png",
                "num_images": 1,
            },
            with_logs=True,
            on_queue_update=on_queue_update,
        )

    images = result.get("images", [])
    if not images:
        raise ValueError(f"No images returned for {label}: {result}")

    fal_url = images[0]["url"]
    print(f"  [gen] {label}: ✓ ready")
    return shot_id, image_type, fal_url, 0


def download_and_save(fal_url: str, output_path: Path) -> int:
    """Download image from fal CDN and save locally. Returns size in KB."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    download_file(fal_url, str(output_path))
    size_kb = output_path.stat().st_size // 1024
    return size_kb


def main():
    parser = argparse.ArgumentParser(description="Generate storyboard images from plan.json")
    parser.add_argument("--plan", required=True, help="Path to plan.json")
    parser.add_argument("--characters-dir", default="characters/", help="Path to characters folder")
    parser.add_argument("--output-dir", required=True, help="Directory to save generated images")
    parser.add_argument("--resolution", default=None, help="Override resolution (0.5K/1K/2K/4K)")
    parser.add_argument("--max-workers", type=int, default=8, help="Max parallel workers")
    args = parser.parse_args()

    # Validate FAL_KEY
    if not os.environ.get("FAL_KEY"):
        print("ERROR: FAL_KEY environment variable not set.")
        print("Run: set -a && source .env && set +a")
        sys.exit(1)

    # Load plan
    plan = json.loads(Path(args.plan).read_text())
    aspect_ratio = plan.get("aspect_ratio", "16:9")
    resolution = args.resolution or plan.get("resolution", "2K")
    shots = plan.get("shots", [])
    characters = plan.get("characters", {})
    characters_dir = Path(args.characters_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*65}")
    print(f"  STORYBOARD IMAGE GENERATION — {len(shots)} shots")
    print(f"  Aspect   : {aspect_ratio} | Resolution : {resolution}")
    print(f"  Workers  : {args.max_workers}")
    print(f"  Output   : {output_dir}")
    print(f"{'='*65}\n")

    # ── Phase 1: Upload character references ─────────────────────────────
    print("Phase 1: Uploading character references...\n")
    character_names = list(characters.keys())
    ref_urls = upload_references(characters_dir, character_names)
    print(f"\n  Uploaded {len(ref_urls)} character references.\n")

    # ── Phase 2: Generate images ─────────────────────────────────────────
    print("Phase 2: Generating storyboard images...\n")
    t0 = time.time()

    # Separate shots into: independent start images, and end images that depend on start
    independent_jobs = []  # (shot_id, image_type, prompt, image_urls)
    dependent_end_jobs = []  # (shot_id, prompt, attachments) — needs start image URL

    for shot in shots:
        sid = shot["id"]

        # Start image
        start_prompt = shot.get("start_image_prompt", "").strip()
        if start_prompt:
            start_attachments = shot.get("start_image_attachments", [])
            start_urls = [ref_urls[name] for name in start_attachments if name in ref_urls]
            independent_jobs.append((sid, "start", start_prompt, start_urls))

        # End image
        end_prompt = shot.get("end_image_prompt", "").strip()
        if end_prompt:
            end_attachments = shot.get("end_image_attachments", [])
            # Check if end image references start image
            references_start = f"{sid}_start_image" in str(end_attachments)
            if references_start:
                # Filter out the start_image reference — we'll add the actual URL later
                char_attachments = [a for a in end_attachments if a != f"{sid}_start_image"]
                dependent_end_jobs.append((sid, end_prompt, char_attachments))
            else:
                end_urls = [ref_urls[name] for name in end_attachments if name in ref_urls]
                independent_jobs.append((sid, "end", end_prompt, end_urls))

    # Track results: {(shot_id, image_type): (fal_url, local_path)}
    results = {}
    errors = []

    # Generate independent images in parallel
    print(f"  Generating {len(independent_jobs)} independent images in parallel...\n")
    with ThreadPoolExecutor(max_workers=args.max_workers) as pool:
        futures = {}
        for sid, img_type, prompt, img_urls in independent_jobs:
            fut = pool.submit(
                generate_image, sid, img_type, prompt, aspect_ratio, resolution, img_urls
            )
            futures[fut] = (sid, img_type)

        for fut in as_completed(futures):
            sid, img_type = futures[fut]
            try:
                shot_id, image_type, fal_url, _ = fut.result()
                filename = f"{shot_id}_{image_type}.png"
                out_path = output_dir / filename
                size_kb = download_and_save(fal_url, out_path)
                results[(shot_id, image_type)] = (fal_url, str(out_path))
                print(f"  [saved] {filename} ({size_kb} KB)")
            except Exception as exc:
                print(f"\n  ERROR: {sid}_{img_type} failed: {exc}")
                errors.append((sid, img_type, str(exc)))

    # Generate dependent end images (need start image URL)
    if dependent_end_jobs:
        print(f"\n  Generating {len(dependent_end_jobs)} dependent end images...\n")
        for sid, end_prompt, char_attachments in dependent_end_jobs:
            start_result = results.get((sid, "start"))
            if not start_result:
                print(f"  [warn] {sid}: start image not available, skipping end image")
                errors.append((sid, "end", "start image not available"))
                continue

            start_fal_url = start_result[0]
            end_urls = [ref_urls[name] for name in char_attachments if name in ref_urls]
            end_urls.append(start_fal_url)  # Add start image as reference

            try:
                shot_id, image_type, fal_url, _ = generate_image(
                    sid, "end", end_prompt, aspect_ratio, resolution, end_urls
                )
                filename = f"{sid}_end.png"
                out_path = output_dir / filename
                size_kb = download_and_save(fal_url, out_path)
                results[(sid, "end")] = (fal_url, str(out_path))
                print(f"  [saved] {filename} ({size_kb} KB)")
            except Exception as exc:
                print(f"\n  ERROR: {sid}_end failed: {exc}")
                errors.append((sid, "end", str(exc)))

    total_time = time.time() - t0

    # ── Phase 3: Update plan.json with paths ─────────────────────────────
    for shot in shots:
        sid = shot["id"]
        start_result = results.get((sid, "start"))
        end_result = results.get((sid, "end"))
        if start_result:
            shot["start_image_path"] = start_result[1]
        if end_result:
            shot["end_image_path"] = end_result[1]

    Path(args.plan).write_text(json.dumps(plan, indent=2))

    # ── Final report ─────────────────────────────────────────────────────
    total_images = len(results)
    total_expected = len(independent_jobs) + len(dependent_end_jobs)

    print(f"\n{'='*65}")
    print(f"  COMPLETE — {total_images}/{total_expected} images in {total_time:.0f}s")
    print(f"{'='*65}")

    for (sid, img_type), (_, path) in sorted(results.items()):
        size_kb = Path(path).stat().st_size // 1024
        print(f"  {sid}_{img_type:<6}  {Path(path).name:<25}  {size_kb} KB")

    if errors:
        print(f"\n  {len(errors)} errors:")
        for sid, img_type, msg in errors:
            print(f"    {sid}_{img_type}: {msg}")
        sys.exit(1)

    print(f"\n  Output: {output_dir}")
    print(f"  Plan updated: {args.plan}\n")


if __name__ == "__main__":
    main()
