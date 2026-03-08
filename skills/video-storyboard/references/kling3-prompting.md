# Kling 3.0 Video Prompting Guide

Reference for writing video prompts for Kling 3.0 (image-to-video model).

## Prompt Structure

```
[Scene description — environment, lighting, atmosphere]
[Ambient sounds / music]

[Character action description — with physical movement]
[Character Name, emotion/tone]: "Dialog line"

[Other character reaction — simultaneous body language]

[Camera direction as natural prose — include movement]
Duration: Xs.
```

## Core Rules

### Think in Shots, Not Clips
Each prompt = one continuous camera take. Define what the camera sees from start to end.

### Anchor Subjects Early
Describe characters with consistent identifiers at the top of each prompt. Use the same descriptions across shots for continuity.

### Describe Motion Explicitly
Both character motion and camera motion must be described:
- **Character**: "She turns slowly," "He leans forward," "Hands rise in appeal"
- **Camera**: "Slow dolly in," "Static with slight push," "Tracking left to right"

### Dialog Format
```
[Character Name, emotion/tone]: "Dialog line"
```
Examples:
- `[Rita, cold stern voice]: "The forms aren't complete."`
- `[TOM, anxious worried voice]: "Children are going hungry."`
- `[Tommy, sharp aggressive voice]: "She followed the procedure."`

### Timing Words
Use linking words to sequence actions within a shot:
- "Immediately," — next action happens right away
- "Pause." — hold for a beat
- "Silence." — no sound, tension builds
- "Slowly," — action takes time
- "Then," — sequential action

### Image-to-Video Mode
When using a start image as input:
- Treat the image as the anchor (starting frame)
- Prompt focuses on **motion and evolution** from that frame
- Don't re-describe what's already visible — describe what changes

## Dynamic Scene Principles

### Never Static Talking Heads
- When one character speaks, show others reacting
- Include environmental movement (background workers, papers, light)
- Use body language: leaning, gesturing, turning, shifting weight

### Multi-Person Framing
- Prefer OTS (over-the-shoulder) and two-shots over isolated close-ups
- Even close-ups should show another character's shoulder/back in foreground
- Deep focus for establishing shots, shallow DOF for intimate moments

### Depth Layers
Every shot should have:
1. **Foreground** — desk edge, papers, shoulder, object
2. **Midground** — primary subject/speaker
3. **Background** — reactor, environment, other workers

## Camera Vocabulary for Prompts

| Term | Description |
|------|-------------|
| Dolly in/out | Camera moves toward/away from subject |
| Push in | Subtle forward movement, less dramatic than dolly |
| Tracking | Camera moves laterally alongside subject |
| Crane | Camera moves vertically |
| Static | Camera doesn't move |
| Handheld | Slight natural sway, documentary feel |
| Dutch angle | Camera tilted, creates unease |
| OTS | Over-the-shoulder shot |
| Shallow DOF | Background blurred, subject sharp |
| Deep focus | Everything in focus |

## Lighting Descriptions

| Style | When to Use |
|-------|-------------|
| Flat fluorescent | Government office, institutional |
| Split warm/cool | Psychological conflict, dual nature |
| Warm desk lamp | Intimacy, vulnerability |
| Cool overhead | Authority, aggression, clinical |
| Chiaroscuro | Drama, isolation, despair |
| Golden hour | Establishing exteriors |

## Example Prompts

### Dialog Shot (OTS)
```
Government admin office. Fluorescent overhead lighting casts flat white light.
Quiet office ambiance.

Rita sits at her cluttered desk, expression icy cold.
She looks up with narrowed eyes.
[Rita, cold stern voice]: "The forms aren't complete. That's the policy."

In the foreground, Jackson's shoulder shifts nervously.

Camera: OTS from behind Jackson. Slight push in. Shallow DOF.
Duration: 5 seconds.
```

### Multi-Character Tension
```
Thomas's private office. Split warm and cool lighting.

Thomas sits center. TOM leans forward urgently to his left. Tommy stands rigid to his right.
[Thomas, strained]: "I hear you both. But we can't—"
Immediately, TOM leans further forward.
[TOM, urgent]: "We can't what?"
Tommy steps closer.
[Tommy, cold warning]: "We can't afford to be reckless."

Camera: Medium wide, slow tracking left to right across three figures.
Duration: 8 seconds.
```

### Silent Tension
```
Same office. The air goes cold.

Rita slowly turns. She locks eyes with Thomas with a menacing glare.
Her jaw sets. Papers freeze in her hand.

Pause. Two full seconds of silence.

Thomas forces an awkward smile. Rita remains unmoved.

Camera: OTS to medium two-shot. Slow pan. Dramatic shadow.
Duration: 6 seconds.
```
