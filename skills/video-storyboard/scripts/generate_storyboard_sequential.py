#!/usr/bin/env python3
"""Generate storyboard images SEQUENTIALLY with environment-first + chaining.

Strategy:
  Phase 0: Generate environment images (empty rooms, no characters)
  Phase 1: Upload all references to fal CDN (characters + environments)
  Phase 2: Generate shots SEQUENTIALLY — each shot receives:
           character refs + environment ref + previous shot output
  Phase 3: Report summary

This replaces the parallel generation approach. Sequential generation ensures
visual consistency by chaining each shot's output as reference for the next.

Usage:
    python3 generate_storyboard_sequential.py \
        --plan "script 1/plan.json" \
        --characters-dir characters/ \
        --output-dir "script 1/images/"
"""

import os
import sys
import json
import argparse
import time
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


# ── Helpers ──────────────────────────────────────────────────────────────────

def find_character_image(characters_dir: Path, name: str) -> Path | None:
    """Find character image with any common extension."""
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = characters_dir / f"{name}{ext}"
        if path.exists():
            return path
    return None


def find_shot(shots: list, shot_id: str) -> dict | None:
    """Find a shot by ID."""
    for s in shots:
        if s["id"] == shot_id:
            return s
    return None


def find_env(environments: list, env_id: str) -> dict | None:
    """Find an environment by ID."""
    for e in environments:
        if e["id"] == env_id:
            return e
    return None


def save_plan(plan: dict, plan_path: Path):
    """Save plan.json (crash recovery — saves after each shot)."""
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False))


def generate_image(
    label: str,
    prompt: str,
    aspect_ratio: str,
    resolution: str,
    image_urls: list[str] | None = None,
) -> str:
    """Generate a single image. Returns fal CDN URL."""
    print(f"  [gen] {label}: submitting...")

    def on_queue_update(update):
        if hasattr(update, "logs"):
            for log in update.logs:
                msg = log.get("message", "").strip()
                if msg:
                    print(f"  [fal:{label}] {msg}")

    use_edit = image_urls and len(image_urls) > 0

    if use_edit:
        print(f"  [gen] {label}: using /edit endpoint with {len(image_urls)} refs")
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
        print(f"  [gen] {label}: using base text-to-image endpoint")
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
    print(f"  [gen] {label}: done")
    return fal_url


def download_and_save(fal_url: str, output_path: Path) -> int:
    """Download image from fal CDN and save locally. Returns size in KB."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    download_file(fal_url, str(output_path))
    size_kb = output_path.stat().st_size // 1024
    return size_kb


def build_image_urls(
    shot: dict,
    image_type: str,
    char_cdn_urls: dict,
    environments: list,
    shots: list,
) -> list[str]:
    """Build the image_urls array for a shot in priority order:
    1. Character references (face consistency — most important)
    2. Environment reference (room consistency)
    3. Previous shot chain (continuity)
    4. Start image (for end images only)
    """
    urls = []

    # 1. Character refs
    for char_name in shot.get("characters_in_shot", []):
        if char_name in char_cdn_urls:
            urls.append(char_cdn_urls[char_name])

    # 2. Environment ref
    env_ref = shot.get("env_ref")
    if env_ref:
        env = find_env(environments, env_ref)
        if env and env.get("cdn_url"):
            urls.append(env["cdn_url"])

    # 3. Previous shot chain
    prev_ref = shot.get("prev_shot_ref")
    if prev_ref:
        prev_shot = find_shot(shots, prev_ref)
        if prev_shot:
            # Prefer end image if exists, else use start
            prev_url = prev_shot.get("end_frame_cdn_url") or prev_shot.get("start_frame_cdn_url")
            if prev_url:
                urls.append(prev_url)

    # 4. For end images, also include this shot's start image
    if image_type == "end":
        start_url = shot.get("start_frame_cdn_url")
        if start_url:
            urls.append(start_url)

    return urls


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Generate storyboard images sequentially")
    parser.add_argument("--plan", required=True, help="Path to plan.json")
    parser.add_argument("--characters-dir", default="characters/", help="Path to characters folder")
    parser.add_argument("--output-dir", required=True, help="Directory to save generated images")
    parser.add_argument("--resolution", default=None, help="Override resolution (0.5K/1K/2K/4K)")
    parser.add_argument("--start-from", default=None, help="Resume from shot ID (e.g. S05)")
    args = parser.parse_args()

    # Validate FAL_KEY
    if not os.environ.get("FAL_KEY"):
        print("ERROR: FAL_KEY environment variable not set.")
        print("Run: set -a && source .env && set +a")
        sys.exit(1)

    # Load plan
    plan_path = Path(args.plan)
    plan = json.loads(plan_path.read_text())
    aspect_ratio = plan.get("aspect_ratio", "16:9")
    resolution = args.resolution or plan.get("resolution", "2K")
    shots = plan.get("shots", [])
    characters = plan.get("characters", {})
    environments = plan.get("environments", [])
    characters_dir = Path(args.characters_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*65}")
    print(f"  SEQUENTIAL STORYBOARD GENERATION — {len(shots)} shots")
    print(f"  Strategy  : Environment-first + Sequential Chaining")
    print(f"  Aspect    : {aspect_ratio} | Resolution : {resolution}")
    print(f"  Output    : {output_dir}")
    if args.start_from:
        print(f"  Resuming  : from {args.start_from}")
    print(f"{'='*65}\n")

    t0 = time.time()
    results = {}
    errors = []

    # ── Phase 0: Generate environment images ─────────────────────────────
    print("Phase 0: Generating environment images (empty rooms)...\n")

    for env in environments:
        # Skip if already generated (resume support)
        if env.get("cdn_url") and env.get("image_path") and Path(env["image_path"]).exists():
            print(f"  [skip] {env['id']}: already generated")
            continue

        env_label = env["id"]
        try:
            fal_url = generate_image(
                env_label, env["prompt"], aspect_ratio, resolution, image_urls=None
            )

            # Upload the generated env image to CDN for use as reference
            out_path = output_dir / f"{env['id']}.png"
            size_kb = download_and_save(fal_url, out_path)
            print(f"  [saved] {env['id']}.png ({size_kb} KB)")

            # Upload to CDN for reference use
            cdn_url = fal_client.upload_file(str(out_path))
            env["cdn_url"] = cdn_url
            env["image_path"] = str(out_path)
            print(f"  [cdn] {env['id']}: uploaded for reference use")

            save_plan(plan, plan_path)
        except Exception as exc:
            print(f"\n  ERROR: {env_label} failed: {exc}")
            errors.append((env_label, "env", str(exc)))

    print(f"\n  Environment images: {sum(1 for e in environments if e.get('cdn_url'))} generated\n")

    # ── Phase 1: Upload character references to fal CDN ──────────────────
    print("Phase 1: Uploading character references...\n")

    char_cdn_urls = {}
    for name, char_info in characters.items():
        # Skip if already uploaded (resume support)
        if char_info.get("cdn_url"):
            char_cdn_urls[name] = char_info["cdn_url"]
            print(f"  [skip] {name}: already uploaded")
            continue

        local_path = find_character_image(characters_dir, name)
        if not local_path:
            print(f"  [warn] {name}: image not found in {characters_dir}")
            continue

        print(f"  [upload] {name}: uploading {local_path}...")
        cdn_url = fal_client.upload_file(str(local_path))
        char_cdn_urls[name] = cdn_url
        char_info["cdn_url"] = cdn_url
        print(f"  [upload] {name}: done")

    save_plan(plan, plan_path)
    print(f"\n  Uploaded {len(char_cdn_urls)} character references.\n")

    # ── Phase 2: Generate shots SEQUENTIALLY ─────────────────────────────
    print("Phase 2: Generating shots sequentially with chaining...\n")

    skip_until_found = args.start_from is not None
    shot_count = 0

    for shot in shots:
        sid = shot["id"]

        # Resume support: skip shots until we reach start_from
        if skip_until_found:
            if sid == args.start_from:
                skip_until_found = False
            else:
                print(f"  [skip] {sid}: before start point")
                continue

        shot_count += 1
        start_prompt = (shot.get("start_frame_image_prompt") or "").strip()
        end_prompt = (shot.get("end_frame_image_prompt") or "").strip()

        if not start_prompt:
            print(f"  [skip] {sid}: no start image prompt")
            continue

        # ── Generate start image ──
        print(f"\n  --- {sid} ({shot.get('description', '')}) ---")

        start_urls = build_image_urls(shot, "start", char_cdn_urls, environments, shots)
        print(f"  [refs] {sid}_start: {len(start_urls)} reference images")

        try:
            fal_url = generate_image(
                f"{sid}_start", start_prompt, aspect_ratio, resolution, start_urls
            )

            out_path = output_dir / f"{sid}_start.png"
            size_kb = download_and_save(fal_url, out_path)
            print(f"  [saved] {sid}_start.png ({size_kb} KB)")

            # Upload start image to CDN for chaining
            cdn_url = fal_client.upload_file(str(out_path))
            shot["start_frame_image"] = str(out_path)
            shot["start_frame_cdn_url"] = cdn_url

            results[(sid, "start")] = (fal_url, str(out_path))
        except Exception as exc:
            print(f"\n  ERROR: {sid}_start failed: {exc}")
            errors.append((sid, "start", str(exc)))
            save_plan(plan, plan_path)
            continue  # Skip end image if start failed

        # ── Generate end image (if needed) ──
        if end_prompt:
            end_urls = build_image_urls(shot, "end", char_cdn_urls, environments, shots)
            print(f"  [refs] {sid}_end: {len(end_urls)} reference images")

            try:
                fal_url = generate_image(
                    f"{sid}_end", end_prompt, aspect_ratio, resolution, end_urls
                )

                out_path = output_dir / f"{sid}_end.png"
                size_kb = download_and_save(fal_url, out_path)
                print(f"  [saved] {sid}_end.png ({size_kb} KB)")

                # Upload end image to CDN for chaining
                cdn_url = fal_client.upload_file(str(out_path))
                shot["end_frame_image"] = str(out_path)
                shot["end_frame_cdn_url"] = cdn_url

                results[(sid, "end")] = (fal_url, str(out_path))
            except Exception as exc:
                print(f"\n  ERROR: {sid}_end failed: {exc}")
                errors.append((sid, "end", str(exc)))

        # Save after each shot (crash recovery)
        save_plan(plan, plan_path)

    total_time = time.time() - t0

    # ── Phase 3: Final report ────────────────────────────────────────────
    total_images = len(results)

    print(f"\n{'='*65}")
    print(f"  COMPLETE — {total_images} images in {total_time:.0f}s")
    print(f"{'='*65}")

    # Environment images
    for env in environments:
        if env.get("image_path"):
            size_kb = Path(env["image_path"]).stat().st_size // 1024
            print(f"  {env['id']:<25} {Path(env['image_path']).name:<25} {size_kb} KB")

    # Shot images
    for (sid, img_type), (_, path) in sorted(results.items()):
        size_kb = Path(path).stat().st_size // 1024
        print(f"  {sid}_{img_type:<6}  {Path(path).name:<25}  {size_kb} KB")

    if errors:
        print(f"\n  {len(errors)} errors:")
        for sid, img_type, msg in errors:
            print(f"    {sid}_{img_type}: {msg}")
        sys.exit(1)

    print(f"\n  Output: {output_dir}")
    print(f"  Plan updated: {plan_path}\n")


if __name__ == "__main__":
    main()
