---
name: video-storyboard
description: Takes a video script and creates a shot-by-shot storyboard plan with image prompts, character references, and cinematic camera directions, then generates all storyboard images using fal.ai nano-banana-2. Use this skill when the user wants to create a visual storyboard, shot plan, or image sequence from a script. Also trigger when users mention shorts planning, scene breakdown, storyboard generation, script-to-image, or creating images for a video. Even if they just paste a script and say "create images for this", use this skill.
---

# Video Storyboard Skill

You are creating a visual storyboard from a video script. This means analyzing the script, managing character references for visual consistency, building a detailed shot plan with environment-first sequential generation, and then generating all storyboard images using fal.ai's nano-banana-2 model.

Follow every step below **in order**. Do not skip steps.

---

## Step 1 — Format Selection

Before anything else, ask the user:

> What format should the video be?
> - **Horizontal (16:9)** — YouTube, cinematic
> - **Vertical (9:16)** — Reels, Shorts, TikTok

Store their choice. This determines the `aspect_ratio` for all generated images.

---

## Step 2 — Character Setup

Characters are stored in `./characters/` at the project root. Each character has two files:
- `{name}.png` — the reference face/appearance image
- `{name}_prompt.txt` — the text prompt used to generate that reference

### 2a. Check existing characters

Scan `./characters/` for `*.png` files. For each one found:
1. Read the image (so the user can see it)
2. Read the matching `_prompt.txt` if it exists
3. Show the user: character name, image, and prompt

If the `characters/` folder doesn't exist, create it:
```bash
mkdir -p characters
```

### 2b. Extract characters from script

Parse the script to identify all named characters (people, animals, recurring figures). List them for the user.

### 2c. Create missing characters

Compare the script's characters against what exists in `characters/`. For each missing character:

1. Ask the user for a detailed description prompt (appearance, age, clothing, distinguishing features)
2. Generate a reference image using nano-banana-2:
   ```bash
   SKILL_DIR="$(dirname "$(find .claude/skills/video-storyboard -name SKILL.md -print -quit)")" && \
   set -a && source .env && set +a && \
   python3 "$SKILL_DIR/scripts/generate_image.py" --config /tmp/char_{name}.json
   ```
   Config:
   ```json
   {
     "prompt": "Portrait of {user's description}, centered face, neutral background, consistent lighting, photorealistic, studio portrait",
     "output_path": "characters/{name}.png",
     "aspect_ratio": "1:1",
     "resolution": "2K"
   }
   ```
3. Show the generated image to the user. If they're not happy, regenerate with an adjusted prompt.
4. Save the prompt: write the user's description to `characters/{name}_prompt.txt`

### 2d. Confirm

Show a summary of all characters (existing + newly created). Get user confirmation before proceeding.

If all characters already exist and the user confirms they're correct, skip straight to Step 3.

---

## Step 3 — Script Analysis & Shot Plan

Read the reference guides before building the plan:
> See [camera-reference.md](references/camera-reference.md) for angles, movements, speed, lighting, and composition terms.
> See [kling3-prompting.md](references/kling3-prompting.md) for Kling 3.0 video prompt format and rules.

### 3a. Identify environments

Before breaking down individual shots, identify all **distinct locations** in the script. Each unique location becomes an environment:
- Government office → `ENV_ADMIN_OFFICE`
- Private office → `ENV_PRIVATE_OFFICE`
- Street exterior → `ENV_STREET`
- etc.

Write a detailed prompt for each environment showing the **empty room with NO PEOPLE**. These will be generated first and used as visual anchors for all shots in that location.

### 3b. Analyze the script

Break the script into individual shots (scenes). Each shot is one continuous camera take. Consider:
- Location/environment changes → new shot
- Character focus changes → new shot
- Dramatic beats, emotional shifts → new shot
- Action sequences may need multiple shots

### 3c. Dynamic Scene Composition

Every shot must feel alive — even dialog-heavy moments include reactions, environment, and movement. Follow these principles:

| Principle | How |
|-----------|-----|
| **Always show reactions** | When one character speaks, include other character(s) reacting (blurred BG, OTS, reflection) |
| **Multi-person framing** | Prefer two-shots and OTS over isolated close-ups. Even "close-ups" should show another person's shoulder/back |
| **Environmental life** | Background office workers, papers, monitors, movement — the world doesn't freeze |
| **Varied compositions** | Alternate between: wide establishing → OTS → two-shot → close-up with BG → reaction shot |
| **Body language over stills** | Characters lean, gesture, turn, shift weight — never just "standing" |
| **Depth layers** | Foreground (desk, papers) + midground (speaker) + background (reactor/environment) |

### 3d. Build the plan table

Create a markdown table with these columns:

| Shot ID | Description | Env | Characters | Start Frame Prompt | End Frame Prompt | Video Prompt (Kling 3.0) |
|---------|-------------|-----|------------|-------------------|-----------------|--------------------------|

**Column definitions:**

- **Shot ID**: Sequential identifier — S01, S02, S03, etc.
- **Description**: Brief human-readable description of the shot
- **Env**: Which environment this shot is in (e.g., `ENV_ADMIN_OFFICE`). Null for non-location shots (title cards, aerials).
- **Characters**: All character names visible in the shot, including those in blurred background or foreground OTS.
- **Start Frame Prompt**: Full detailed prompt for start frame image generation. Include:
  - Scene description, all visible subjects with positions and body language, environment, lighting, mood
  - Depth layers: foreground, midground, background elements
  - End with: `cinematic, photorealistic, {aspect_ratio}`
  - Include `no text, no logos, no watermarks`
- **End Frame Prompt**: Full detailed prompt for the end frame. Same rules as start frame.
  - **Leave blank** if the shot is static or doesn't need a distinct end state
  - Only use when there's a meaningful visual change between start and end
- **Video Prompt (Kling 3.0)**: Full video prompt following Kling 3.0 format:
  ```
  [Scene description — environment, lighting, atmosphere]
  [Ambient sounds / music]

  [Character action description — with physical movement]
  [Character Name, emotion/tone]: "Dialog line"

  [Other character reaction — simultaneous body language]

  [Camera direction as natural prose — include movement]
  Duration: Xs.
  ```

### 3e. Prompt construction rules

1. **Character consistency**: When a character appears in a shot, include their name in `characters_in_shot`. The generation script will upload their reference image and pass it to the /edit endpoint.

2. **Environment consistency**: Every shot that takes place in a location must reference its environment via `env_ref`. The script passes the environment image as a reference.

3. **Sequential chaining**: Each shot has a `prev_shot_ref` pointing to the previous shot in the same location. The script passes the previous shot's output as a reference for visual continuity. Set to `null` for the first shot in a new location.

4. **Aspect ratio**: Always include the chosen aspect ratio at the end of every image prompt. For 16:9: `cinematic, photorealistic, 16:9 widescreen`. For 9:16: `cinematic, photorealistic, 9:16 vertical portrait`.

5. **Prompt length**: Aim for 80-200 words per image prompt. Be specific about composition, lighting, mood, and environment.

6. **No text in images**: Always include "no text, no logos, no watermarks" in prompts (unless the shot intentionally contains text, like a title card).

7. **Dynamic compositions**: Never describe a character alone if others are present in the scene. Always include reactions, body language, and multi-person framing.

### 3f. Save the plan

Save the structured plan as JSON for the generation script:

```json
{
  "project_name": "{derived from script title or user input}",
  "aspect_ratio": "{16:9 or 9:16}",
  "resolution": "2K",
  "characters": {
    "{name}": {
      "local_path": "characters/{name}.png",
      "prompt": "{the character's description prompt}",
      "cdn_url": null
    }
  },
  "environments": [
    {
      "id": "ENV_ADMIN_OFFICE",
      "name": "Government admin office",
      "prompt": "Wide establishing shot of EMPTY environment..., cinematic, photorealistic, 16:9 widescreen, no text, no logos, no watermarks",
      "image_path": null,
      "cdn_url": null
    }
  ],
  "shots": [
    {
      "id": "S01",
      "duration_s": 5,
      "description": "Brief description",
      "env_ref": "ENV_ADMIN_OFFICE",
      "prev_shot_ref": null,
      "characters_in_shot": ["character_name"],
      "start_frame_image_prompt": "Full detailed prompt..., cinematic, photorealistic, 16:9 widescreen, no text, no logos, no watermarks",
      "end_frame_image_prompt": null,
      "video_prompt": "Kling 3.0 format video prompt...",
      "start_frame_image": null,
      "end_frame_image": null,
      "start_frame_cdn_url": null,
      "end_frame_cdn_url": null
    }
  ]
}
```

**Field definitions:**

| Field | Purpose |
|-------|---------|
| `env_ref` | Which environment this shot is in (e.g., `"ENV_ADMIN_OFFICE"`). `null` for non-location shots. |
| `prev_shot_ref` | ID of previous shot in same location (for chaining). `null` for first shot in a location. |
| `characters_in_shot` | Array of character keys appearing in this shot (including blurred/BG characters) |
| `start_frame_image_prompt` | Full prompt for generating the start frame image |
| `end_frame_image_prompt` | Full prompt for generating the end frame image. `null` if not needed. |
| `video_prompt` | Kling 3.0 format video prompt describing how the shot plays out |
| `start_frame_image` / `end_frame_image` | Local file paths, populated after generation |
| `start_frame_cdn_url` / `end_frame_cdn_url` | fal CDN URLs, populated after generation (used for chaining) |

Save to: `{project_folder}/plan.json`

### 3g. Present and confirm

Display the full markdown table to the user. Explain:
- How many shots total
- Which environments will be generated
- Which shots have end frames and why
- Which characters appear in which shots
- The sequential chaining order

**Wait for user confirmation before proceeding to image generation.** The user may want to adjust prompts, add/remove shots, or change camera directions.

---

## Step 4 — Generate Images (Sequential)

Once the user confirms the plan, generate all storyboard images using the **sequential** generation script:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/video-storyboard -name SKILL.md -print -quit)")" && \
set -a && source .env && set +a && \
python3 "$SKILL_DIR/scripts/generate_storyboard_sequential.py" \
  --plan "{project_folder}/plan.json" \
  --characters-dir characters/ \
  --output-dir "{project_folder}/images/"
```

### What the script does:

**Phase 0 — Environment Images:**
1. Generates empty room images for each environment (text-to-image, no references)
2. Downloads and uploads each to fal CDN
3. Stores CDN URLs in `plan.json` for use as references

**Phase 1 — Character Uploads:**
1. Uploads all character reference images to fal CDN
2. Stores CDN URLs in `plan.json`

**Phase 2 — Sequential Shot Generation:**
For each shot in order:
1. Builds `image_urls` array in priority order:
   - Character references (face/appearance consistency — most important)
   - Environment reference image (room consistency)
   - Previous shot in same location (continuity chaining)
   - Start frame image (for end frame generation only)
2. Generates start frame → stores CDN URL → downloads
3. If end frame needed: generates end frame (same refs + start frame) → stores → downloads
4. Saves `plan.json` after each shot (crash recovery)

**Phase 3 — Summary Report**

### Resume support

If generation fails mid-way, resume from a specific shot:
```bash
python3 "$SKILL_DIR/scripts/generate_storyboard_sequential.py" \
  --plan "{project_folder}/plan.json" \
  --characters-dir characters/ \
  --output-dir "{project_folder}/images/" \
  --start-from S05
```

The script skips already-generated environments and characters (checks for existing CDN URLs).

### Output files

- Environment images: `ENV_ADMIN_OFFICE.png`, `ENV_PRIVATE_OFFICE.png`
- Shot images: `S01_start.png`, `S01_end.png`, `S02_start.png`, etc.

---

## Step 5 — Review

After generation completes:

1. Read and display each generated image to the user
2. Show them alongside the original prompt for comparison
3. Ask if any shots need regeneration

### Regenerating a single shot

To regenerate one image with an adjusted prompt:

1. Write a config to `/tmp/regen_{shot_id}_{type}.json`:
   ```json
   {
     "prompt": "Updated prompt...",
     "output_path": "{project_folder}/images/S01_start.png",
     "aspect_ratio": "16:9",
     "resolution": "2K",
     "image_urls": ["https://fal-cdn-url-of-character-ref"]
   }
   ```
   Note: For `image_urls`, reference the URLs stored in `plan.json` from the generation run (character `cdn_url`, environment `cdn_url`, previous shot `start_frame_cdn_url`/`end_frame_cdn_url`).

2. Run:
   ```bash
   SKILL_DIR="$(dirname "$(find .claude/skills/video-storyboard -name SKILL.md -print -quit)")" && \
   set -a && source .env && set +a && \
   python3 "$SKILL_DIR/scripts/generate_image.py" --config /tmp/regen_{shot_id}_{type}.json
   ```

Repeat until the user is satisfied with all images.

---

## Step 6 — Final Report

When the user is happy with all images, present a summary:

```
Storyboard Complete

Format    : {16:9 / 9:16}
Shots     : {N} total ({M} with end frames)
Characters: {list of character names}
Environments: {list of environment names}

Environment Images:
  ENV_ADMIN_OFFICE  | ENV_ADMIN_OFFICE.png
  ENV_PRIVATE_OFFICE | ENV_PRIVATE_OFFICE.png

Shot Summary:
  S01 | {description} | S01_start.png {+ S01_end.png if exists}
  S02 | {description} | S02_start.png
  ...

Output folder: {project_folder}/images/
Plan file    : {project_folder}/plan.json
```

---

## Error Handling

- **FAL_KEY not set**: Check that `.env` exists at project root with `FAL_KEY=your-key-here`. Load with `set -a && source .env && set +a`.
- **fal-client not installed**: Run `pip3 install fal-client httpx`.
- **API error on a shot**: Show the full error. Offer to retry with an adjusted prompt or skip that shot.
- **Character image missing**: If a character referenced in a shot doesn't have a PNG in `characters/`, go back to Step 2 and create it.
- **image_urls limit**: nano-banana-2/edit supports up to 14 reference images per call. A shot should rarely need more than 6 (a few characters + environment + previous shot). Warn the user if any shot exceeds 14.
- **Resume after crash**: Use `--start-from {shot_id}` to resume. Already-generated environments and character uploads are automatically skipped.

---

## Directory Structure Reference

```
project_root/
├── .env                              (FAL_KEY=...)
├── .claude/
│   └── skills/
│       └── video-storyboard/         (the skill — self-contained & exportable)
│           ├── SKILL.md
│           ├── scripts/
│           │   ├── generate_storyboard_sequential.py  (primary — env-first + chaining)
│           │   ├── generate_storyboard_images.py      (legacy parallel backup)
│           │   └── generate_image.py                  (single image re-gen)
│           └── references/
│               ├── camera-reference.md
│               └── kling3-prompting.md
├── characters/                       (persistent across projects)
│   ├── alice.png
│   ├── alice_prompt.txt
│   ├── bob.png
│   └── bob_prompt.txt
└── {project_folder}/
    ├── plan.json
    ├── storyboard.md
    ├── storyboard.html
    └── images/
        ├── ENV_ADMIN_OFFICE.png
        ├── ENV_PRIVATE_OFFICE.png
        ├── S01_start.png
        ├── S01_end.png
        ├── S02_start.png
        └── ...
```
