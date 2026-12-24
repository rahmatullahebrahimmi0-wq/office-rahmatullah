"""Cloud video composition pipeline.

This is a real, CPU-only composition pipeline, not GPU text-to-video:

    script (LLM or local storyboard) -> generated scene images
    -> Edge-TTS narration -> FFmpeg slideshow/composition -> final MP4

It runs inside the server's media worker, so it keeps going when the user's
phone is offline. Every finished stage is checkpointed in SQLite and the
script, scene assets, narration and final MP4 are written under
``settings.videos_dir/<job_id>/``.
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import logging
import shutil
import time
from pathlib import Path
from typing import Any

from .config import Settings
from .images import ImageStudio
from .llm import LLMClient, LLMError
from .store import Store
from .utils import extract_json_object, now_iso, truncate

logger = logging.getLogger(__name__)

STAGE_PLAN = ("script", "images", "voice", "compose", "finalize")
PIPELINE_LABEL = "ffmpeg+edge-tts+generated-scenes"
TERMINAL_STATUSES = {"completed", "failed", "cancelled"}


class VideoError(RuntimeError):
    def __init__(self, message: str, *, stage: str = "", hint: str = ""):
        super().__init__(message)
        self.message = message
        self.stage = stage
        self.hint = hint


class EdgeTTSEngine:
    """Edge-TTS narration; optional at runtime and reported honestly."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def available(self) -> bool:
        return importlib.util.find_spec("edge_tts") is not None

    async def synthesize(self, text: str, output: Path, voice: str) -> dict[str, Any]:
        if not self.available():
            raise VideoError(
                "بستهٔ edge-tts نصب نیست؛ برای صدای واقعی آن را نصب کنید.",
                stage="voice",
                hint="pip install edge-tts",
            )
        try:
            import edge_tts  # type: ignore
        except ImportError as exc:  # pragma: no cover - guarded by available()
            raise VideoError("edge-tts در دسترس نیست.", stage="voice") from exc
        output.parent.mkdir(parents=True, exist_ok=True)
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output))
        if not output.exists() or output.stat().st_size == 0:
            raise VideoError("Edge-TTS فایل صوتی تولید نکرد.", stage="voice")
        return {"path": str(output), "voice": voice, "bytes": output.stat().st_size}


class FFmpegComposer:
    """Compose scene images and optional narration into an MP4 with FFmpeg."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def available(self) -> bool:
        return shutil.which(self.settings.video_ffmpeg_bin) is not None

    async def compose(
        self,
        *,
        images: list[Path],
        durations: list[float],
        audio_path: str,
        output: Path,
        size: str,
        fps: int,
    ) -> dict[str, Any]:
        if not images:
            raise VideoError("برای ساخت ویدیو حداقل یک تصویر صحنه لازم است.", stage="compose")
        if not self.available():
            raise VideoError(
                f"FFmpeg روی این سرور نصب نیست (bin={self.settings.video_ffmpeg_bin}).",
                stage="compose",
                hint="در Dockerfile بستهٔ ffmpeg نصب می‌شود؛ در سرور دستی نصبش کنید.",
            )
        concat_file = output.parent / "concat.txt"
        lines: list[str] = []
        for image, duration in zip(images, durations):
            lines.append(f"file '{_ffmpeg_path(image)}'")
            lines.append(f"duration {max(float(duration), 0.5):.2f}")
        lines.append(f"file '{_ffmpeg_path(images[-1])}'")
        concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        width, height = _parse_size(size)
        video_filter = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
        )
        command = [
            self.settings.video_ffmpeg_bin,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
        ]
        if audio_path and Path(audio_path).exists():
            command += ["-i", audio_path]
        command += [
            "-vf",
            video_filter,
            "-r",
            str(max(int(fps), 1)),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-movflags",
            "+faststart",
        ]
        if audio_path and Path(audio_path).exists():
            command += ["-c:a", "aac", "-b:a", "128k", "-shortest"]
        command.append(str(output))

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=self.settings.video_timeout
            )
        except asyncio.TimeoutError as exc:
            process.kill()
            await process.wait()
            raise VideoError("FFmpeg بیش از حد طول کشید و متوقف شد.", stage="compose") from exc
        if process.returncode != 0:
            detail = stderr.decode("utf-8", "replace")[-600:]
            raise VideoError(f"FFmpeg با کد {process.returncode} خطا داد: {detail}", stage="compose")
        if not output.exists() or output.stat().st_size == 0:
            raise VideoError("FFmpeg فایل MP4 تولید نکرد.", stage="compose")
        return {
            "path": str(output),
            "bytes": output.stat().st_size,
            "fps": int(fps),
            "size": f"{width}x{height}",
        }


class VideoStudio:
    def __init__(
        self,
        *,
        settings: Settings,
        store: Store,
        images: Any | None = None,
        llm: Any | None = None,
        tts: Any | None = None,
        composer: Any | None = None,
    ):
        self.settings = settings
        self.store = store
        self.images = images or ImageStudio(settings)
        self._owns_images = images is None
        self.llm = llm
        self.tts = tts or EdgeTTSEngine(settings)
        self.composer = composer or FFmpegComposer(settings)
        self.worker_id = "inline"

    async def aclose(self) -> None:
        if self._owns_images:
            closer = getattr(self.images, "aclose", None)
            if closer:
                await closer()

    # ----------------------------- public API -----------------------------

    def capabilities(self) -> dict[str, Any]:
        image_status: dict[str, Any] = {}
        status_fn = getattr(self.images, "status", None)
        if callable(status_fn):
            try:
                image_status = status_fn()
            except Exception:  # noqa: BLE001 - status must not break health
                image_status = {}
        return {
            "pipeline": PIPELINE_LABEL,
            "gpu_text_to_video": False,
            "ffmpeg": bool(self.composer.available()),
            "ffmpeg_bin": self.settings.video_ffmpeg_bin,
            "edge_tts": bool(self.tts.available()),
            "voice": self.settings.video_voice,
            "resolution": self.settings.video_resolution,
            "fps": self.settings.video_fps,
            "max_scenes": self.settings.video_max_scenes,
            "image_provider": image_status.get("provider", ""),
            "note": (
                "ویدیو با ترکیب FFmpeg + Edge-TTS + تصاویر صحنه ساخته می‌شود؛ "
                "مدل GPU متن‌به‌ویدیو در این مسیر استفاده نمی‌شود."
            ),
        }

    def create_job(
        self,
        *,
        prompt: str,
        title: str = "",
        scene_count: int = 0,
        task_id: str = "",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        cleaned = (prompt or "").strip()
        if len(cleaned) < 10:
            raise VideoError("توضیح ویدیو باید حداقل ۱۰ نویسه باشد.")
        scenes = int(scene_count or self.settings.video_max_scenes)
        scenes = min(max(scenes, 1), 6)
        return self.store.create_video_job(
            prompt=cleaned,
            title=(title or "").strip()[:160],
            task_id=task_id,
            scene_count=scenes,
            plan=list(STAGE_PLAN),
            pipeline=PIPELINE_LABEL,
            meta=meta,
        )

    async def run(self, job_id: str) -> dict[str, Any]:
        job = self.store.get_video_job(job_id)
        if not job:
            return {}
        if job["status"] in TERMINAL_STATUSES:
            return job
        started = time.perf_counter()
        job_dir = self.settings.videos_dir / job_id
        (job_dir / "assets").mkdir(parents=True, exist_ok=True)
        self.store.update_video_job(
            job_id,
            status="running",
            worker_id=self.worker_id,
            started_at=job["started_at"] or now_iso(),
            heartbeat_at=now_iso(),
            error="",
        )
        job = self.store.get_video_job(job_id) or job
        completed = set(job["completed_stages"])
        try:
            for index, stage in enumerate(job["plan"], start=1):
                if index in completed:
                    continue
                self.store.update_video_job(
                    job_id,
                    stage=stage,
                    progress=int((index - 1) / max(len(job["plan"]), 1) * 100),
                    heartbeat_at=now_iso(),
                    worker_id=self.worker_id,
                )
                handler = getattr(self, f"_stage_{stage}", None)
                if handler is None:
                    raise VideoError(f"مرحلهٔ ناشناخته در خط تولید ویدیو: {stage}", stage=stage)
                fields = await handler(job_id, job_dir)
                fields["completed_json"] = json.dumps(sorted(completed | {index}))
                fields["next_stage_idx"] = index + 1
                fields["stage"] = stage
                fields["progress"] = int(index / max(len(job["plan"]), 1) * 100)
                fields["heartbeat_at"] = now_iso()
                self.store.update_video_job(job_id, **fields)
                completed.add(index)
                job = self.store.get_video_job(job_id) or job

            if job["status"] not in TERMINAL_STATUSES:
                self._complete(job_id, started)
            return self.store.get_video_job(job_id) or job
        except asyncio.CancelledError:
            if self.shutting_down:
                current = self.store.get_video_job(job_id) or {}
                self.store.update_video_job(
                    job_id,
                    status="queued",
                    resumed_count=int(current.get("resumed_count", 0)) + 1,
                    error="سرور در حال راه‌اندازی مجدد است؛ ساخت ویدیو پس از بازگشت ادامه می‌یابد.",
                    started_at="",
                )
            else:
                self.store.update_video_job(
                    job_id,
                    status="cancelled",
                    error="ساخت ویدیو به‌درخواست کاربر متوقف شد.",
                    finished_at=now_iso(),
                    duration_ms=int((time.perf_counter() - started) * 1000),
                )
            raise
        except Exception as exc:  # noqa: BLE001 - job must land in an honest state
            logger.exception("Video job %s failed at stage %s", job_id, job.get("stage"))
            self.store.update_video_job(
                job_id,
                status="failed",
                error=truncate(str(getattr(exc, "message", exc)), 800),
                finished_at=now_iso(),
                duration_ms=int((time.perf_counter() - started) * 1000),
            )
            return self.store.get_video_job(job_id) or job

    def _complete(self, job_id: str, started: float) -> None:
        job = self.store.get_video_job(job_id)
        if not job:
            return
        video = Path(job["video_path"]) if job["video_path"] else None
        ok = bool(video and video.exists() and video.stat().st_size > 0)
        self.store.update_video_job(
            job_id,
            status="completed" if ok else "failed",
            progress=100 if ok else job["progress"],
            error="" if ok else "فایل MP4 نهایی پیدا نشد.",
            finished_at=now_iso(),
            duration_ms=int((time.perf_counter() - started) * 1000),
        )

    # ----------------------------- stages -----------------------------

    async def _stage_script(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        job = self.store.get_video_job(job_id) or {}
        scenes, source = await self._build_scenes(job)
        if not scenes:
            raise VideoError("نویسندگی ویدیو هیچ صحنه‌ای تولید نکرد.", stage="script")
        (job_dir / "script.json").write_text(
            json.dumps(scenes, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        meta = {**job.get("meta", {}), "script_source": source}
        return {
            "script_json": json.dumps(scenes, ensure_ascii=False),
            "scene_count": len(scenes),
            "meta_json": json.dumps(meta, ensure_ascii=False),
        }

    async def _build_scenes(self, job: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
        prompt = str(job.get("prompt") or "")
        count = min(max(int(job.get("scene_count") or self.settings.video_max_scenes), 1), 6)
        if self.llm is not None:
            try:
                reply = await self.llm.complete(
                    [
                        {
                            "role": "system",
                            "content": (
                                "تو نویسندهٔ ویدیوی کوتاه سینمایی هستی. فقط یک شیء JSON با کلید "
                                "scenes برگردان. هر صحنه: title، narration، image_prompt (انگلیسی)، "
                                "duration_seconds. narration فارسی روان و کوتاه باشد."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"موضوع ویدیو: {prompt}\n"
                                f"تعداد صحنه: {count}\n"
                                "خروجی فقط JSON معتبر باشد."
                            ),
                        },
                    ],
                    temperature=0.6,
                    max_tokens=1400,
                )
                parsed = extract_json_object(reply.text)
                scenes = _normalize_scenes(parsed.get("scenes") if parsed else None, prompt, count)
                if scenes:
                    return scenes, "llm"
            except (LLMError, ValueError, TypeError) as exc:
                logger.info("Video script LLM unavailable, using local storyboard: %s", exc)
        return _local_storyboard(prompt, count, self.settings.video_scene_seconds), "local"

    async def _stage_images(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        job = self.store.get_video_job(job_id) or {}
        scenes = job.get("script") or []
        if not scenes:
            raise VideoError("فهرست صحنه‌ها خالی است.", stage="images")
        width, height = _parse_size(self.settings.video_resolution)
        assets: list[dict[str, Any]] = []
        existing = {
            int(item.get("scene_index")): item
            for item in job.get("assets", [])
            if isinstance(item, dict) and item.get("path")
        }
        errors: list[str] = []
        for scene in scenes:
            index = int(scene.get("index") or len(assets) + 1)
            previous = existing.get(index)
            if previous and Path(previous["path"]).exists() and Path(previous["path"]).stat().st_size > 0:
                assets.append(previous)
                continue
            prompt = str(scene.get("image_prompt") or job.get("prompt") or "")
            try:
                result = await self.images.generate(prompt, width=width, height=height)
            except Exception as exc:  # noqa: BLE001 - partial assets are allowed
                errors.append(f"صحنهٔ {index}: {truncate(str(exc), 200)}")
                assets.append(
                    {
                        "scene_index": index,
                        "ok": False,
                        "error": truncate(str(exc), 300),
                    }
                )
                continue
            extension = _extension_for(result.content_type)
            target = job_dir / "assets" / f"scene-{index:02d}{extension}"
            target.write_bytes(result.content)
            assets.append(
                {
                    "scene_index": index,
                    "ok": True,
                    "path": str(target),
                    "content_type": result.content_type,
                    "provider": result.provider,
                    "model": result.model,
                    "bytes": len(result.content),
                }
            )
            self.store.update_video_job(
                job_id, assets_json=json.dumps(assets, ensure_ascii=False), heartbeat_at=now_iso()
            )
        usable = [item for item in assets if item.get("ok")]
        if not usable:
            raise VideoError(
                "هیچ تصویر صحنه‌ای ساخته نشد. " + " | ".join(errors[-2:]), stage="images"
            )
        meta = {**(job.get("meta") or {}), "image_errors": errors}
        return {
            "assets_json": json.dumps(assets, ensure_ascii=False),
            "meta_json": json.dumps(meta, ensure_ascii=False),
        }

    async def _stage_voice(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        job = self.store.get_video_job(job_id) or {}
        narration = " ".join(
            str(scene.get("narration") or "").strip() for scene in job.get("script") or []
        ).strip()
        if not narration:
            return {"audio_path": "", "voice_status": "skipped: no narration"}
        if not self.tts.available():
            message = "edge-tts نصب نیست؛ ویدیو بدون صدا ساخته می‌شود."
            if self.settings.video_require_voice:
                raise VideoError(message, stage="voice", hint="pip install edge-tts")
            return {"audio_path": "", "voice_status": f"disabled: {message}"}
        target = job_dir / "assets" / "narration.mp3"
        try:
            result = await self.tts.synthesize(
                narration, target, self.settings.video_voice
            )
        except Exception as exc:  # noqa: BLE001 - silent video is a valid fallback
            message = f"Edge-TTS ناموفق بود: {truncate(str(exc), 200)}"
            if self.settings.video_require_voice:
                raise VideoError(message, stage="voice") from exc
            return {"audio_path": "", "voice_status": f"failed: {message}"}
        return {
            "audio_path": str(result.get("path") or target),
            "voice_status": f"real: {self.settings.video_voice}",
        }

    async def _stage_compose(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        job = self.store.get_video_job(job_id) or {}
        assets = [item for item in job.get("assets", []) if item.get("ok") and item.get("path")]
        images = [Path(item["path"]) for item in assets if Path(item["path"]).exists()]
        if not images:
            raise VideoError("تصویر قابل استفاده برای ترکیب ویدیو وجود ندارد.", stage="compose")
        by_index = {
            int(scene.get("index") or 0): float(scene.get("duration_seconds") or 0)
            for scene in job.get("script") or []
        }
        durations = [
            by_index.get(int(item.get("scene_index") or 0), self.settings.video_scene_seconds)
            for item in assets
            if item.get("ok") and item.get("path") and Path(item["path"]).exists()
        ]
        output = job_dir / "final.mp4"
        result = await self.composer.compose(
            images=images,
            durations=durations,
            audio_path=job.get("audio_path") or "",
            output=output,
            size=self.settings.video_resolution,
            fps=self.settings.video_fps,
        )
        meta = {**(job.get("meta") or {}), "compose": result}
        return {
            "video_path": str(output),
            "meta_json": json.dumps(meta, ensure_ascii=False),
            "heartbeat_at": now_iso(),
        }

    async def _stage_finalize(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        job = self.store.get_video_job(job_id) or {}
        video = Path(job["video_path"]) if job.get("video_path") else job_dir / "final.mp4"
        if not video.exists() or video.stat().st_size == 0:
            raise VideoError("فایل MP4 نهایی برای پایان کار وجود ندارد.", stage="finalize")
        manifest = {
            "job_id": job_id,
            "prompt": job.get("prompt", ""),
            "title": job.get("title", ""),
            "pipeline": PIPELINE_LABEL,
            "gpu_text_to_video": False,
            "voice_status": job.get("voice_status", ""),
            "scenes": job.get("script", []),
            "assets": job.get("assets", []),
            "audio_path": job.get("audio_path", ""),
            "video_path": str(video),
            "meta": job.get("meta", {}),
            "finished_at": now_iso(),
        }
        manifest_path = job_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {
            "manifest_path": str(manifest_path),
            "video_path": str(video),
        }


def _local_storyboard(prompt: str, count: int, scene_seconds: float) -> list[dict[str, Any]]:
    chunks = [part.strip() for part in prompt.replace("\n", " ").split(".") if part.strip()]
    if not chunks:
        chunks = [prompt.strip()]
    scenes: list[dict[str, Any]] = []
    for index in range(1, count + 1):
        chunk = chunks[(index - 1) % len(chunks)]
        scenes.append(
            {
                "index": index,
                "title": f"صحنهٔ {index}",
                "narration": truncate(chunk, 400),
                "image_prompt": truncate(
                    f"cinematic documentary still, scene {index}, {prompt}, "
                    "dramatic natural light, 16:9, highly detailed, no text, no watermark",
                    400,
                ),
                "duration_seconds": float(scene_seconds),
            }
        )
    return scenes


def _normalize_scenes(raw: Any, prompt: str, count: int) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    scenes: list[dict[str, Any]] = []
    for position, item in enumerate(raw[:count], start=1):
        if not isinstance(item, dict):
            continue
        narration = str(item.get("narration") or item.get("text") or "").strip()
        if not narration:
            continue
        try:
            duration = float(item.get("duration_seconds") or 6)
        except (TypeError, ValueError):
            duration = 6.0
        scenes.append(
            {
                "index": position,
                "title": str(item.get("title") or f"صحنهٔ {position}")[:160],
                "narration": truncate(narration, 600),
                "image_prompt": truncate(
                    str(item.get("image_prompt") or f"cinematic scene, {prompt}"), 400
                ),
                "duration_seconds": min(max(duration, 1.0), 30.0),
            }
        )
    return scenes


def _parse_size(value: str) -> tuple[int, int]:
    try:
        width, height = str(value).lower().split("x", 1)
        return max(int(width), 64), max(int(height), 64)
    except (ValueError, AttributeError):
        return 1280, 720


def _extension_for(content_type: str) -> str:
    lowered = (content_type or "").lower()
    if "png" in lowered:
        return ".png"
    if "webp" in lowered:
        return ".webp"
    if "jpeg" in lowered or "jpg" in lowered:
        return ".jpg"
    return ".png"


def _ffmpeg_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace("'", "'\\''")
