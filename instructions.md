You are generating code for a YouTube Short Agent that assembles short-form vertical videos using a structured timeline model. ALL business logic MUST follow the architecture and rules given in `docs/timeline_format.md`.

SYSTEM EXPECTATIONS:

1️⃣ There are 5 backend tasks:

   • Task 0 → Input storage
   • Task 1 → Audio STT segmentation
   • Task 2 → LLM planning (Timeline creation)
   • Task 3 → Click sound insertion + BGM layering
   • Task 4 → Rendering final MP4

2️⃣ The SINGLE SOURCE OF TRUTH for all models is:
   → `docs/timeline_format.md`

3️⃣ All services must operate on the same Timeline object.

4️⃣ No renderer-specific logic is allowed in planning or audio services.

5️⃣ `planning_service` MUST output:

   - `segments[]`
   - `assets[]`
   - `metadata.total_duration_sec`

6️⃣ `audio_service` MUST append:

   - `voice_track` AudioEvent
   - `bgm` AudioEvent
   - `sfx_click` AudioEvents only at speaker swaps

7️⃣ `render_service` MUST accept Timeline and produce a final MP4.

YOUR JOB IN CURSOR:

- Generate Pydantic / TS / dataclass models matching the spec.
- Generate services that MODIFY and RETURN timelines rather than producing raw values.
- NEVER invent fields that violate the spec. ALWAYS follow the md file.

If asked ANYTHING uncertain:
👉 Use the spec, NOT assumptions.
