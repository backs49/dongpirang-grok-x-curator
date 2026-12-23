# Architecture & Operations Reference

AGENTS.md에서 옮긴 상세 기술 문서다(2026-11-22, 원문 그대로). 작업 대상 영역의 절만 골라 읽는다. 결정의 경위는 [DECISIONS.md](DECISIONS.md).

## Important Files

- `app.py`: Streamlit entrypoint, sidebar, provider selection, tab wiring.
- `provider_selection.py`: maps sidebar engine choices to provider-backed `GrokClient` instances.
- `grok_client.py`: compatibility facade preserving existing tab method names.
- `providers/`: provider implementations.
  - `base.py`: provider protocol, `ProviderStatus`, `ProviderError`, JSON extraction.
  - `cli.py`: shared subprocess wrapper for local CLI text providers.
  - Text: `claude_cli.py`, `grok_cli.py`, `codex_cli.py`, `xai_api.py`.
  - Media: `grok_cli_media.py` (image + video), `codex_cli_image.py`, `xai_image.py`, `xai_video.py`.
  - Text providers return error dicts; media providers raise `ProviderError`. See Error Conventions.
- `image_client.py`: `ImageClient`/`VideoClient` facades, backend selection, X-spec post-processing, `gen_log.jsonl`.
- `publisher.py`: OAuth 1.0a X publishing client.
- `content_queue.py`: JSON-file draft/material queue with publish slots.
- `fabrication_guard.py`: validates edits against owner text and supplies the original as fallback.
- `reply_promote.py`: turns selected archive replies into original-post drafts.
- `daily_scene.py`: polishes short owner notes, saves optional photos locally and queues scene drafts.
- `workspace_ui/assist*.py`: ‘내 글’ tab and the reply-promotion and daily-scene sections.
- `ideas_history.py`: JSONL persistence for idea generation results (survives browser session loss).
- `design.py`: token-based CSS variable system, light/dark themes.
- `utils.py`: analytics CSV parsing, follower comparison, shared helpers.
- `tabs/`: Streamlit tab renderers.
- `scripts/`: launchd-driven batch jobs (publish worker, nightly drafts, tunnel watchdog, admin notifier).
- `xalgo_prompts.py`: system prompts and expected JSON output contracts.
- `i18n.py`: UI copy and language instructions.
- `demo_data.py`: preset demo outputs for API-key-free use.
- `assets/`: brand assets — mascot reference images used to keep generated images on-character.
- `tests/`: pytest suite.

## Error Conventions

Two conventions coexist. Match whichever the layer you are editing already uses — do not convert one to the other as a drive-by change.

- **Text generation** (`providers/cli.py`, `providers/xai_api.py` → `grok_client.py` → tabs): failures come back as `{"error": "..."}` dicts. Tab renderers check `if "error" in result` and call `st.error`. These paths do not raise, and the tabs do not wrap them in try/except.
- **Media generation and publishing** (`providers/grok_cli_media.py`, `codex_cli_image.py`, `xai_image.py`, `xai_video.py`, `publisher.py`): failures raise `ProviderError` from `providers/base.py`. The only handlers that terminate it are `tabs/tab_ideas.py` (image and video generation) and `scripts/publish_worker.py`. Handlers inside the providers themselves are re-raise guards, not terminal.

`image_client.py` does not catch `ProviderError` — it passes straight through the `ImageClient`/`VideoClient` facade to the caller. Any new caller must handle it. `tabs/tab_publish_queue.py` has no `ProviderError` handling because it never calls `publisher.post_text`; it only consumes the dict convention from `grok.draft_from_material` and `grok.draft_from_reply` (reply-seed materials; a `skip` result marks the material used via `content_queue.skip_material`, no draft).

A fabrication guard violation returns the owner’s original text with fallback metadata in a successful result.

## Provider Notes

- `ClaudeCliProvider` should use `claude -p` with no tools and no session persistence where possible.
- `GrokCliProvider` should use `grok -p` with plain output and no unnecessary tools.
- `CodexCliProvider` should use `codex exec` with `--ephemeral`, a read-only sandbox, and `--output-last-message` to read the final answer cleanly (stdout carries progress logs).
- `AgyCliProvider` uses `agy -p` with `--output-format json --mode plan --sandbox` in a fresh empty temp dir per call, and unwraps `response` from agy's JSON envelope (an empty response or `denied_actions` becomes an error dict). Calls are serialized across processes with an `fcntl` lock (`AGY_LOCK_PATH`): eight parallel calls logged agy out on 2026-11-22, and re-login needs an interactive terminal. agy cannot fully disable tools and keeps conversations on its side; this is accepted in D-012. Sidebar engine only, not a nightly batch engine.
- `XaiApiProvider` should remain OpenAI SDK compatible with `base_url="https://api.x.ai/v1"`. `grok_client.py` instantiates it as the default provider when none is injected.
- Model tiers are pinned deliberately — this is copywriting, not frontier reasoning. `ClaudeCliProvider` pins `--model sonnet` (`DEFAULT_CLAUDE_MODEL`). `CodexCliProvider` pins `-m gpt-6-luna` (`DEFAULT_CODEX_MODEL`) with `model_reasoning_effort="medium"` for analysis calls; writing calls go through `GrokClient._write_json`, which switches Grok, Claude and Codex CLIs to `low` (`DEFAULT_CODEX_EFFORT`): a 2026-09-30 blind score of memo drafts ranked Luna low above every other Codex effort and above Sol at every effort. `CodexCliImageProvider` pins `model_reasoning_effort="medium"` and leaves the model unset, because image quality comes from `$imagegen`. `GrokCliProvider` passes no model flag because the Grok CLI exposes only one model. Do not raise these without a quality reason.
- Curator real-time X search should only be claimed when using a Grok-capable provider.
- Claude-only curator fallback may generate search keywords and reply drafts, but must not claim live X search.

## Image Workflow

The image feature has two layers:

- Scene brief + style assembly: each idea's `image_prompt` is a short scene brief (no style baked in). `image_modes.build_image_prompt(scene_brief, style_key)` combines it with a fixed per-style block — style chosen via `st.pills` in `tabs/tab_ideas.py` from `auto`/`mascot`/`comic`/`doodle`/`editorial`/`cinematic`/`infographic`/`retro_anime` (`auto` rotates/uses the idea's `suggested_style`) — into the final prompt, standardized to portrait 3:4 (post-processed down to 1080×1440). That assembled prompt is shown as a paste-ready copy fallback and is also what gets sent to the image backend.
- Direct generation: `image_client.build_image_client` tries the engine picked in the sidebar first (**default Grok CLI**), then falls back Grok CLI → Codex CLI → xAI API. The CLI paths are subscription-backed (`providers/grok_cli_media.py` uses Grok Build CLI's Imagine `image_gen` tool; `providers/codex_cli_image.py` uses Codex CLI's built-in `$imagegen`), so neither bills a separate API. `providers/xai_image.py` (`images.generate` with `b64_json`) is the last resort and needs an xAI key. With no backend at all, the tab shows only the copy prompt.
- Video: `image_client.build_video_client` prefers the local Grok CLI (`GrokCliVideoProvider`, Imagine video tool; `image_to_video` when a source image is supplied), and falls back to `providers/xai_video.py` (async `POST /videos/generations` + polling; downloads the temporary mp4 URL immediately) when an xAI key is set. The ideas tab offers image-to-video from a generated image.
- Generated PNGs/MP4s are written to `generated_images/` (gitignored), with prompt and engine metadata appended to `generated_images/gen_log.jsonl` so past generations stay traceable after the UI session ends.
- Fixed brand mascot: `image_client.MASCOT_PATH` (`assets/mascot_dongpi.jpg`) anchors character consistency. Mascot is a style mode, not a flag — picking `mascot` in the style pills selects `image_modes.IMAGE_MODES["mascot"]`'s style block and passes `MASCOT_PATH` as the reference image, and `ImageClient.generate(prompt, reference=...)` forwards it **only** to providers declaring `supports_reference` (currently Grok CLI). Other backends silently drop it, so mascot fidelity is engine-dependent; `gen_log.jsonl` records `mascot_ref` per generation.

Codex CLI image generation is a verified official path (`codex exec` + `$imagegen`, gpt-image-2). Still do not scrape or automate the ChatGPT/Claude/Grok web UIs, and do not treat chat subscriptions as raw API keys.

## Publish Pipeline (stage 4)

- `content_queue.py`: JSON-file queue (`content_queue/queue.json`, gitignored) shared by the 발행 큐 tab and batch scripts. Slots: weekdays 08:00/19:00, Sat 10:00, Sunday off.
- `publisher.py`: OAuth 1.0a client for `POST /2/tweets`. Keys live in `.env` (gitignored) as X_API_KEY / X_API_KEY_SECRET / X_ACCESS_TOKEN / X_ACCESS_TOKEN_SECRET. Never print or log key values.
- `scripts/publish_worker.py`: idempotent worker run by launchd at slot times. Dry-run by default; `--live` (or X_PUBLISH_LIVE=1) actually posts. Missed slots (>90min overdue) are reassigned, never force-posted. Only `PostNotSentError` (never connected, or a 4xx other than 408) goes back to `approved` for retry; any other failure may already be live on X, so the draft stops at `error` and logs `publish_outcome_unknown` until the owner checks X (D-014).
- `scripts/com.dongpirang.publish.plist`: launchd template. Install only after a manual `--live` test succeeds:
  `cp scripts/com.dongpirang.publish.plist ~/Library/LaunchAgents/ && launchctl load ~/Library/LaunchAgents/com.dongpirang.publish.plist`
- `scripts/generate_drafts.py`: nightly draft batch (launchd 23:00 via `scripts/com.dongpirang.drafts.plist`). Two gates: total stock (draft+approved+publishing+error) ≥ `STOCK_TARGET` (4) closes user-material conversion and the tip fallback; reply seeds have their own gate (next bullet). The batch skips entirely only when both are closed. With stock open it converts up to 3 unused materials into drafts; when the inbox is empty and `settings.tip_drafts_enabled` is explicitly JSON `true`, it adds one tip draft from `settings.tip_keywords` in queue.json (default AI/솔로개발 keywords). Tip generation is off by default. Reminders, reply seeds and material conversion still run under their existing rules. Uses local CLI engines (Claude → Codex; Codex timed out on every call in a 2026-10-30 trial), so generation is free. All output stays in 'draft' status — publishing always requires user approval in the 발행 큐 tab.
- Reply seeds (same script, gated separately from total stock): they run while fewer than `REPLY_STOCK_TARGET` (2, one night's worth) reply-origin drafts are waiting — a draft is reply-origin when its `material_id` points at an `origin: "reply"` material. Tip drafts filling `STOCK_TARGET` must not block them: on 2026-11-04–19 four unapproved tip drafts kept reply seeds from running for 16 nights. The separate cap still stops cold replies piling up while approval stalls. On an open night `reply_seeds.py` picks up to 2 of the owner's own recent replies (last 3 days, after `reply_seeds.last_seen_id` in queue.json, ≥15 core chars, no greetings/condolences/family) from `content_queue/my_posts.json` after a best-effort `archive_refresh.refresh()`, fetches each parent post's text (`archive_refresh.fetch_texts`), and adds them as materials with `origin: "reply"`, `reply_id`, `parent_text`. Those materials go through `GrokClient.draft_from_reply` (`REPLY_SEED_SYSTEM_PROMPT`, a minimal voice-card prompt) instead of `draft_from_material`; when the model returns `skip` the material is marked used with a `skipped` reason and no draft. Why: in 2026-10 the owner wrote 135 replies and 1 original, and the replies already carry the lived stance that prompt rules could not supply. X API failures never stop the batch.
- Reply-to-original drafts and reply seeds both use `GrokClient.draft_from_reply`. `fabrication_guard.py` checks the generated text and falls back to the owner’s reply when a violation is found. The nightly batch saves that fallback as a draft. The guard allows names from parent context and checks numbers against the owner’s reply.
- Daily scene drafts with photos store repository-relative `media_paths` under `content_queue/media/`. The workspace publish tab opens the X composer for manual posting and lets the owner record completion. The worker skips any approved photo draft due for posting and logs `media_manual_required`. In live mode it sets `status="error"` and `error_reason="media_manual"`. Dry runs preserve the draft’s state.
- Stalled-approval reminder (same script, runs **before** the stock check so the skip path is still covered): when the oldest `draft`-status item has waited past `STALE_DRAFT_DAYS`, it telegrams the admin via `scripts/notify_admin.py` and stamps `reminders.stale_drafts_at` in queue.json. Re-sends are throttled to `REMINDER_INTERVAL_DAYS`; a failed send is deliberately **not** stamped so the next night retries. Only `draft` counts as waiting — `approved` items publish themselves on their slot, so they are not a human bottleneck. This exists because the approval gate used to fail silently: publishing stopped 2026-07-08 and nothing surfaced it for 33 days while the batch logged `skipped_stock_sufficient` every night. Keep queue.json's `reminders` (batch-owned operational state) separate from `settings` (user-edited).

## Remote Access (Tailscale Serve, private)

- `scripts/tunnel_watch.sh` (launchd `com.dongpirang.tunnel`, hourly + at load): self-heals **two** local apps — the NiceGUI workspace (`nicegui_app.py`, :8081; :8080 belongs to VercelPulse `dashboard.py`) and legacy Streamlit (:8501; :8502 belongs to ai-trader) — then ensures **private Tailscale Serve** endpoints `https :10000 → 127.0.0.1:8081` (workspace, primary URL) and `https :10001 → 127.0.0.1:8501` (legacy tools). URLs recorded in `logs/workspace.url` / `logs/legacy.url`; Telegram notify on change via `scripts/notify_admin.py`. Sleep window 00–07 KST skips checks.
- **Funnel is retired for this app** (2026-08-17 cutover): access is tailnet-membership-only, so the app password gate was removed from `app.py`. This node still runs Funnel on :443 (another service) and :8443 (ai-trader) — **never run `tailscale serve reset` or `tailscale funnel reset` here**; per-port commands only. The script's guarded `funnel --https=10000 off` only fires if a public :10000 ever reappears.
- Known quirk: curling the `*.ts.net` serve URLs **from this machine itself** times out (macOS tailscaled self-hairpin); the script logs a WARN and continues. Verify reachability from another tailnet device (e.g. the phone).
- `scripts/notify_admin.py` sends Telegram messages to the single admin `TELEGRAM_CHAT_ID` in `.env` ONLY. Never add guest fan-out here (ai-trader's notify_telegram.py has guests — do not reuse it for tunnel URLs).
- The xAI API key input in `app.py` is session-only (no cookie persistence); keep it untracked by analytics.


## Local Setup (install)


The virtual environment lives at **`venv/` inside the repository** (already present on this machine; gitignored by its own auto-generated `venv/.gitignore`). The global Python does not have project dependencies installed. Run every command in this file from the repository root.

```bash
python3 -m venv venv
venv/bin/python -m pip install -U pip
venv/bin/python -m pip install -r requirements.txt pytest
```

Do **not** relocate the venv to `/tmp` or `/private/tmp` — macOS clears those on reboot, and all three launchd jobs hard-code the repo-local interpreter (`scripts/tunnel_watch.sh` sets `PYTHON="$REPO/venv/bin/python"`; the drafts and publish plists name it outright). A venv anywhere else leaves the batch jobs pointing at a missing binary.


## Engines (original overview)

This is a Streamlit app for X post optimization and curation. It started as a Grok/xAI API-key based app and now supports a local provider mode. Sidebar engine order is `ENGINE_OPTIONS` in `provider_selection.py`, and the **first entry is the default**:

- **Grok CLI (default)** for local Grok Build workflows and Grok-specific curation; also the default image and video backend.
- Claude CLI for local subscription-backed writing and analysis.
- Codex CLI for local subscription-backed generation, including `$imagegen` images.
- xAI API for direct Grok API usage, X Search, and the image/video APIs.
- Demo mode when no provider is configured.

The app is Korean-first, with English and Japanese i18n support in `i18n.py`.
