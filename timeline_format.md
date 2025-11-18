# Timeline Format Specification

This document defines the **Timeline** model used by the YouTube Short Agent.

The Timeline is the main contract between:

- `planning_service` → decides what happens when  
- `audio_service` → adds clicks + background music  
- `render_service` → turns the plan into an actual video file

No implementation details are included here, only structure and meaning.

---

## 1. Overview

A **Timeline** represents a single generated Short.

It answers these questions:

- How long is the final video?
- At each point in time, **who is speaking** and **what is on screen**?
- Which **audio assets** (voice, music, SFX) play when, and at what volume?
- Which **assets** (images/audio files) are being used?

Conceptually, a Timeline contains:

- High-level metadata (duration, resolution, etc.)
- A list of **Segments** (dialogue blocks + visuals)
- A list of **AudioEvents** (voice track, background music, clicks, etc.)
- A list of **AssetRef** objects (paths and roles for all files used)

---

## 2. Timeline

### Fields

| Field | Type | Meaning |
|-------|------|---------|
| `id` | string | Unique identifier for this timeline |
| `metadata` | object | Resolution, duration, fps (see below) |
| `segments` | list\<Segment> | Sequential speech + visual blocks |
| `audio_events` | list\<AudioEvent> | Clicks, music, voice track, etc. |
| `assets` | list\<AssetRef> | Registry of all referenced assets |
| `notes` | string (optional) | Debugging field |

### `metadata` object

| Field | Type | Meaning |
|-------|------|---------|
| `total_duration_sec` | float | Full video length |
| `fps` | number | Frames per second |
| `width_px` | number | e.g. `1080` |
| `height_px` | number | e.g. `1920` |
| `created_at` | string (optional) | Timestamp |

---

## 3. AssetRef

Represents a file used by the timeline.

### Fields

| Field | Type | Meaning |
|-------|------|---------|
| `asset_id` | string | How other objects reference this asset |
| `kind` | `"image" \| "audio" \| "video"` | Asset type |
| `role` | string | Semantic purpose (`speaker_a_image`, `bgm`, `click_sfx`, etc.) |
| `path` | string | Local path or URL |
| `extra` | dict (optional) | `{ "speaker": "A" }` etc. |

---

## 4. Segment

Represents one spoken segment and its matching visual.

### Fields

| Field | Type | Meaning |
|-------|------|---------|
| `segment_id` | string | Unique segment identifier |
| `start_sec` | float | When segment starts |
| `end_sec` | float | When segment ends |
| `speaker` | string | `"A"`, `"B"`, `"host"`, etc. |
| `text` | string | The sentence spoken |
| `emotion` | string (optional) | `"neutral"`, `"excited"`, etc. |
| `visual_asset_id` | string | Which image to show |
| `visual_effect` | string (optional) | `"none"`, `"slow_zoom_in"` |
| `is_punchline` | bool (optional) | Marks punchline lines |

---

## 5. AudioEvent

Represents any audio playback over time.

### Fields

| Field | Type | Meaning |
|-------|------|---------|
| `event_id` | string | Unique ID |
| `type` | `"voice_track" \| "bgm" \| "sfx_click"` | Category |
| `asset_id` | string | Which audio file |
| `start_sec` | float | Start time |
| `end_sec` | float | End time |
| `gain_db` | float | Volume adjustment |
| `ducking_group` | string (optional) | Group control |

**Typical usage summary**

| Type | Duration | Example Use |
|------|----------|-------------|
| `voice_track` | full video length | Recorded voice |
| `bgm` | full video length | Background music |
| `sfx_click` | ~0.1 sec | Speaker change click |

---

## 6. Service Responsibilities

### `planning_service`

✔ Takes script + STT timestamps + assets  
✔ Produces a `Timeline` with **segments + visuals assigned**

### `audio_service`

✔ Adds:

- background music AudioEvent  
- voice track AudioEvent  
- click sounds at speaker swap points

### `render_service`

✔ Consumes final timeline  
✔ Builds the actual `.mp4`

---

