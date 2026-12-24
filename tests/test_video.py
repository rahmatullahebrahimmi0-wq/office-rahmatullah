from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from pathlib import Path

import pytest

from app.images import ImageResult
from app.main import create_app
from app.media_worker import MediaWorker
from app.publishing import PublishingQueue
from app.store import Store
from app.video_studio import FFmpegComposer, VideoError, VideoStudio
from tests.fakes import FakeComposio


class FakeImageStudio:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.calls: list[str] = []

    def status(self) -> dict:
        return {"provider": "fake-images"}

    async def generate(self, prompt: str, width: int = 1024, height: int = 1024):
        self.calls.append(prompt)
        if self.fail:
            raise RuntimeError("image backend down")
        return ImageResult(
            content=b"\x89PNG\r\n\x1a\n" + b"x" * 64,
            content_type="image/png",
            provider="fake",
            model="fake-flux",
            prompt=prompt,
        )

    async def aclose(self) -> None:
        return None


class FakeTTS:
    def __init__(self, *, available: bool = True, fail: bool = False):
        self._available = available
        self.fail = fail
        self.calls: list[str] = []

    def available(self) -> bool:
        return self._available

    async def synthesize(self, text: str, output: Path, voice: str) -> dict:
        self.calls.append(text)
        if self.fail:
            raise RuntimeError("edge-tts network error")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"ID3" + b"x" * 64)
        return {"path": str(output), "voice": voice, "bytes": output.stat().st_size}


class FakeComposer:
    def __init__(self, *, available: bool = True, fail: bool = False):
        self._available = available
        self.fail = fail
        self.calls = 0

    def available(self) -> bool:
        return self._available

    async def compose(self, **kwargs) -> dict:
        self.calls += 1
        if self.fail:
            raise VideoError("composer failed", stage="compose")
        output: Path = kwargs["output"]
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"x" * 128)
        return {"path": str(output), "bytes": output.stat().st_size}


def _studio(settings, tmp_path, **kwargs) -> VideoStudio:
    store = kwargs.pop("store", None) or Store(tmp_path / "video.db")
    return VideoStudio(
        settings=settings,
        store=store,
        images=kwargs.pop("images", FakeImageStudio()),
        llm=None,
        tts=kwargs.pop("tts", FakeTTS()),
        composer=kwargs.pop("composer", FakeComposer()),
    )


def _make_video_ready(store: Store, tmp_path: Path) -> dict:
    job = store.create_video_job(prompt="ویدیوی آزمایشی دربارهٔ فناوری", scene_count=1)
    video = tmp_path / "ready.mp4"
    video.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"x" * 64)
    store.update_video_job(
        job["id"], status="completed", video_path=str(video), progress=100
    )
    return store.get_video_job(job["id"])


@pytest.mark.asyncio
async def test_video_pipeline_produces_mp4_and_checkpoints(settings, tmp_path):
    store = Store(tmp_path / "video.db")
    studio = _studio(settings, tmp_path, store=store)
    job = studio.create_job(
        prompt="یک ویدیوی کوتاه دربارهٔ هوش مصنوعی و آیندهٔ کار", title="آزمون", scene_count=2
    )
    assert job["status"] == "queued"
    assert job["pipeline"] == "ffmpeg+edge-tts+generated-scenes"

    done = await studio.run(job["id"])
    assert done["status"] == "completed"
    assert done["completed_stages"] == [1, 2, 3, 4, 5]
    assert done["progress"] == 100
    assert done["voice_status"].startswith("real:")
    assert len(done["script"]) == 2
    assert len(done["assets"]) == 2
    assert Path(done["video_path"]).exists()
    assert Path(done["manifest_path"]).exists()
    assert Path(done["audio_path"]).exists()
    assert done["error"] == ""
    manifest = Path(done["manifest_path"]).read_text(encoding="utf-8")
    assert "ffmpeg+edge-tts+generated-scenes" in manifest


@pytest.mark.asyncio
async def test_video_resume_skips_finished_stages(settings, tmp_path):
    store = Store(tmp_path / "video.db")
    studio = _studio(settings, tmp_path, store=store)
    job = studio.create_job(prompt="ویدیوی آزمایشی برای بازیابی پس از ری‌استارت", scene_count=2)
    first = await studio.run(job["id"])
    assert first["status"] == "completed"

    store.update_video_job(
        job["id"],
        status="running",
        completed_json="[1, 2]",
        next_stage_idx=3,
        finished_at="",
    )
    bomb = FakeImageStudio(fail=True)
    studio.images = bomb
    studio.tts = FakeTTS()
    composer = FakeComposer()
    studio.composer = composer
    resumed = await studio.run(job["id"])
    assert resumed["status"] == "completed"
    assert bomb.calls == []
    assert composer.calls == 1
    assert resumed["completed_stages"] == [1, 2, 3, 4, 5]


@pytest.mark.asyncio
async def test_video_reports_missing_ffmpeg_honestly(settings, tmp_path):
    broken = replace(settings, video_ffmpeg_bin="definitely-not-ffmpeg")
    store = Store(tmp_path / "video.db")
    studio = VideoStudio(
        settings=broken,
        store=store,
        images=FakeImageStudio(),
        llm=None,
        tts=FakeTTS(available=False),
        composer=FFmpegComposer(broken),
    )
    job = studio.create_job(prompt="ویدیوی آزمایشی بدون اف‌اف‌امپگ", scene_count=1)
    done = await studio.run(job["id"])
    assert done["status"] == "failed"
    assert "FFmpeg" in done["error"]
    assert done["voice_status"].startswith("disabled:")
    assert done["video_path"] == ""


@pytest.mark.asyncio
async def test_media_worker_runs_video_without_any_client(settings, tmp_path):
    store = Store(tmp_path / "video.db")
    studio = _studio(settings, tmp_path, store=store)
    publishing = PublishingQueue(
        settings=settings, store=store, composio=FakeComposio()
    )
    worker = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.02),
        studio=studio,
        publishing=publishing,
        interval=0.02,
        heartbeat_interval=1.0,
    )
    await worker.start()
    try:
        job = worker.create_video_job(
            prompt="ویدیوی پس‌زمینه که بدون مرورگر باید کامل شود", scene_count=2
        )
        deadline = time.time() + 8
        while time.time() < deadline:
            current = store.get_video_job(job["id"])
            if current and current["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.03)
        current = store.get_video_job(job["id"])
        assert current["status"] == "completed"
        status = worker.status()
        assert status["video"]["completed"] >= 1
        assert status["independent_of_client"] is True
    finally:
        await worker.stop()


def _real_ffmpeg() -> str:
    import shutil

    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001 - optional test dependency
        return ""


@pytest.mark.asyncio
@pytest.mark.skipif(not _real_ffmpeg(), reason="FFmpeg is not installed")
async def test_real_ffmpeg_composition_produces_decodable_mp4(settings, tmp_path):
    import subprocess

    ffmpeg = _real_ffmpeg()
    resolved = replace(
        settings,
        video_ffmpeg_bin=ffmpeg,
        video_resolution="320x180",
        video_scene_seconds=1.0,
    )
    resolved.ensure_dirs()
    source = tmp_path / "scene.png"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=320x180:d=1",
            "-frames:v",
            "1",
            str(source),
        ],
        check=True,
    )
    png_bytes = source.read_bytes()

    class RealPngImages(FakeImageStudio):
        async def generate(self, prompt: str, width: int = 1024, height: int = 1024):
            self.calls.append(prompt)
            return ImageResult(
                content=png_bytes,
                content_type="image/png",
                provider="synthetic",
                model="color",
                prompt=prompt,
            )

    store = Store(tmp_path / "real.db")
    studio = VideoStudio(
        settings=resolved,
        store=store,
        images=RealPngImages(),
        llm=None,
        tts=FakeTTS(available=False),
        composer=FFmpegComposer(resolved),
    )
    job = studio.create_job(prompt="ویدیوی واقعی برای اعتبارسنجی FFmpeg", scene_count=1)
    done = await studio.run(job["id"])
    assert done["status"] == "completed", done["error"]
    output = Path(done["video_path"])
    assert output.exists() and output.stat().st_size > 0
    decode = subprocess.run(
        [ffmpeg, "-i", str(output), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    assert decode.returncode == 0
    assert "Video: h264" in decode.stderr


@pytest.mark.asyncio
async def test_media_worker_requeues_inflight_video_on_shutdown(settings, tmp_path):
    class SlowImages(FakeImageStudio):
        async def generate(self, prompt: str, width: int = 1024, height: int = 1024):
            await asyncio.sleep(10)
            return await super().generate(prompt, width, height)

    store = Store(tmp_path / "resume.db")
    studio = VideoStudio(
        settings=settings,
        store=store,
        images=SlowImages(),
        llm=None,
        tts=FakeTTS(available=False),
        composer=FakeComposer(),
    )
    worker = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.01),
        studio=studio,
        publishing=PublishingQueue(
            settings=settings, store=store, composio=FakeComposio()
        ),
        interval=0.01,
        heartbeat_interval=1.0,
    )
    await worker.start()
    job = worker.create_video_job(
        prompt="ویدیوی طولانی برای آزمون توقف و ادامه پس از ری‌استارت", scene_count=2
    )
    deadline = time.time() + 5
    while time.time() < deadline:
        current = store.get_video_job(job["id"])
        if current and current["status"] == "running" and current["stage"] == "images":
            break
        await asyncio.sleep(0.01)
    await worker.stop()
    stopped = store.get_video_job(job["id"])
    assert stopped["status"] == "queued"
    assert "راه‌اندازی مجدد" in stopped["error"]

    studio.images = FakeImageStudio()
    studio.tts = FakeTTS()
    studio.composer = FakeComposer()
    restarted = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.01),
        studio=studio,
        publishing=PublishingQueue(
            settings=settings, store=store, composio=FakeComposio()
        ),
        interval=0.01,
        heartbeat_interval=1.0,
    )
    await restarted.start()
    try:
        deadline = time.time() + 8
        while time.time() < deadline:
            current = store.get_video_job(job["id"])
            if current and current["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.02)
        completed = store.get_video_job(job["id"])
        assert completed["status"] == "completed"
        assert completed["resumed_count"] >= 1
        assert completed["completed_stages"] == [1, 2, 3, 4, 5]
    finally:
        await restarted.stop()


@pytest.mark.asyncio
async def test_media_worker_fails_video_after_max_resumes(settings, tmp_path):
    store = Store(tmp_path / "maxresume.db")
    job = store.create_video_job(prompt="ویدیوی گیرکرده برای آزمون سقف تلاش", scene_count=1)
    store.update_video_job(
        job["id"], status="running", resumed_count=settings.video_max_resumes
    )
    studio = VideoStudio(
        settings=settings,
        store=store,
        images=FakeImageStudio(),
        llm=None,
        tts=FakeTTS(available=False),
        composer=FakeComposer(),
    )
    worker = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.01),
        studio=studio,
        publishing=PublishingQueue(
            settings=settings, store=store, composio=FakeComposio()
        ),
        interval=0.01,
        heartbeat_interval=1.0,
    )
    await worker.start()
    try:
        current = store.get_video_job(job["id"])
        assert current["status"] == "failed"
        assert "حلقهٔ بی‌پایان" in current["error"]
    finally:
        await worker.stop()


def test_video_api_survives_phone_disconnection(settings):
    resolved = replace(settings, media_worker_interval=0.02, media_worker_heartbeat_seconds=1.0)
    store = Store(settings.data_dir / "api-video.db")
    studio = VideoStudio(
        settings=resolved,
        store=store,
        images=FakeImageStudio(),
        llm=None,
        tts=FakeTTS(),
        composer=FakeComposer(),
    )
    publishing = PublishingQueue(
        settings=resolved, store=store, composio=FakeComposio()
    )
    app = create_app(
        settings=resolved,
        store=store,
        video_studio=studio,
        publishing=publishing,
    )
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        created = client.post(
            "/api/videos",
            json={"prompt": "ویدیوی آزمایشی برای تست قطع شدن گوشی", "scenes": 2},
        )
        assert created.status_code == 202
        payload = created.json()
        assert payload["job"]["status"] == "queued"
        video_id = payload["job_id"]

        # Simulate the phone being powered off: no HTTP request for a while.
        time.sleep(0.5)

        fetched = client.get(f"/api/videos/{video_id}").json()["video"]
        assert fetched["status"] == "completed"
        download = client.get(f"/api/videos/{video_id}/download")
        assert download.status_code == 200
        assert download.headers["content-type"].startswith("video/mp4")
        assert download.content

        listing = client.get("/api/videos").json()
        assert listing["counts"].get("completed", 0) >= 1
        assert listing["media_worker"]["online"] is True

        queued = client.post(
            f"/api/videos/{video_id}/publish",
            json={"targets": ["youtube", "facebook", "telegram", "googledrive"]},
        )
        assert queued.status_code == 202
        jobs = queued.json()["jobs"]
        assert len(jobs) == 4
        assert {job["status"] for job in jobs} == {"queued"}
        assert {job["target"] for job in jobs} == {
            "youtube",
            "facebook",
            "telegram",
            "googledrive",
        }

        health = client.get("/api/health").json()
        assert health["media_worker"]["online"] is True
        assert health["video"]["pipeline"] == "ffmpeg+edge-tts+generated-scenes"
        assert health["video"]["gpu_text_to_video"] is False
        capabilities = {item["name"]: item["status"] for item in health["capabilities"]}
        assert capabilities["video_pipeline"] in {"REAL", "PARTIAL", "DISABLED"}
        assert capabilities["gpu_text_to_video"] == "DISABLED"
