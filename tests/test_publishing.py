from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from pathlib import Path

import pytest

from app.composio_client import ComposioError, Connection
from app.media_worker import MediaWorker
from app.publishing import PublishError, PublishingQueue
from app.store import Store
from app.video_studio import VideoStudio


class UnconfiguredComposio:
    configured = False

    def __init__(self):
        self.calls: list[tuple] = []

    async def get_connection(self, toolkit: str):
        return None

    async def execute(self, toolkit: str, slug: str, arguments: dict):
        self.calls.append((toolkit, slug, arguments))
        raise AssertionError("execute must not be called without credentials")


class ConnectedComposio:
    configured = True

    def __init__(self, *, result: dict | None = None, error: Exception | None = None):
        self.result = result or {"url": "https://example.com/video", "id": "ext_1"}
        self.error = error
        self.calls: list[tuple] = []

    async def get_connection(self, toolkit: str):
        return Connection(toolkit=toolkit, account_id="ca_test", status="ACTIVE")

    async def execute(self, toolkit: str, slug: str, arguments: dict):
        self.calls.append((toolkit, slug, arguments))
        if self.error:
            raise self.error
        return self.result


def _make_video_ready(store: Store, settings) -> dict:
    job = store.create_video_job(prompt="ویدیوی آماده برای انتشار آزمایشی", scene_count=1)
    video = settings.videos_dir / job["id"] / "final.mp4"
    video.parent.mkdir(parents=True, exist_ok=True)
    video.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"x" * 64)
    store.update_video_job(
        job["id"], status="completed", video_path=str(video), progress=100
    )
    return store.get_video_job(job["id"])


@pytest.mark.asyncio
async def test_publish_blocks_without_credentials_and_never_reports_completed(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    fake = UnconfiguredComposio()
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(target="telegram", video_job_id=video["id"], chat_id="123")
    assert job["status"] == "queued"

    done = await queue.run(job["id"])
    assert done["status"] == "blocked"
    assert "COMPOSIO" in done["last_error"]
    assert fake.calls == []
    assert store.count_publish_jobs("published") == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("target", ["youtube", "facebook", "telegram", "googledrive"])
async def test_every_publish_target_blocks_without_real_credentials(settings, tmp_path, target):
    store = Store(tmp_path / f"publish-{target}.db")
    video = _make_video_ready(store, settings)
    fake = UnconfiguredComposio()
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(
        target=target, video_job_id=video["id"], chat_id="123", page_id="page_1"
    )
    assert job["status"] == "queued"

    done = await queue.run(job["id"])
    assert done["status"] == "blocked"
    assert fake.calls == []
    assert store.count_publish_jobs("published") == 0

    listed = store.list_publish_jobs(limit=10)
    assert listed[0]["status"] == "blocked"
    assert "completed" not in {item["status"] for item in listed}


def test_publish_rejects_unfinished_video(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = store.create_video_job(prompt="ویدیوی نیمه‌کاره", scene_count=1)
    queue = PublishingQueue(settings=settings, store=store, composio=ConnectedComposio())
    with pytest.raises(PublishError) as excinfo:
        queue.create_job(target="telegram", video_job_id=video["id"], chat_id="123")
    assert excinfo.value.code == "video_not_ready"


@pytest.mark.asyncio
async def test_publish_blocks_missing_target_config(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    fake = ConnectedComposio()
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(target="telegram", video_job_id=video["id"], chat_id="")
    done = await queue.run(job["id"])
    assert done["status"] == "blocked"
    assert "chat_id" in done["last_error"]
    assert fake.calls == []


@pytest.mark.asyncio
async def test_publish_success_only_after_real_provider_call(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    fake = ConnectedComposio(
        result={"url": "https://t.me/example/1", "message_id": 42}
    )
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(
        target="telegram", video_job_id=video["id"], chat_id="123", title="عنوان"
    )
    assert job["status"] == "queued"

    done = await queue.run(job["id"])
    assert done["status"] == "published"
    assert done["link"] == "https://t.me/example/1"
    assert done["external_id"] == "42"
    assert done["result"]["slug"] == "TELEGRAM_SEND_VIDEO"
    assert len(fake.calls) == 1


@pytest.mark.asyncio
async def test_publish_provider_failure_is_failed_not_published(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    fake = ConnectedComposio(error=ComposioError("provider exploded", code="tool_failed"))
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(target="telegram", video_job_id=video["id"], chat_id="123")
    done = await queue.run(job["id"])
    assert done["status"] == "failed"
    assert "provider exploded" in done["last_error"]
    assert store.count_publish_jobs("published") == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "target,expected_slug",
    [
        ("youtube", "YOUTUBE_UPLOAD_VIDEO"),
        ("facebook", "FACEBOOK_CREATE_POST"),
        ("googledrive", "GOOGLEDRIVE_UPLOAD_FILE"),
    ],
)
async def test_publish_uses_real_target_slugs(settings, tmp_path, target, expected_slug):
    store = Store(tmp_path / f"publish-{target}.db")
    video = _make_video_ready(store, settings)
    fake = ConnectedComposio(result={"url": "https://example.com/x"})
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(
        target=target,
        video_job_id=video["id"],
        chat_id="123",
        page_id="page_1",
        title="عنوان",
    )
    done = await queue.run(job["id"])
    assert done["status"] == "published"
    toolkit, slug, arguments = fake.calls[0]
    assert slug == expected_slug
    assert toolkit == target


@pytest.mark.asyncio
async def test_publish_retry_and_cancel(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    queue = PublishingQueue(settings=settings, store=store, composio=UnconfiguredComposio())
    job = queue.create_job(target="telegram", video_job_id=video["id"], chat_id="123")
    await queue.run(job["id"])

    retried = queue.retry(job["id"])
    assert retried["status"] == "queued"
    assert retried["attempts"] == 0

    cancelled = queue.cancel(job["id"])
    assert cancelled["status"] == "cancelled"

    published = store.create_publish_job(target="telegram", title="x")
    store.update_publish_job(published["id"], status="published")
    with pytest.raises(PublishError):
        queue.retry(published["id"])


@pytest.mark.asyncio
async def test_publish_blocks_source_outside_allowed_roots(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    _make_video_ready(store, settings)
    fake = ConnectedComposio()
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(target="telegram", source_path="/etc/passwd", chat_id="123")
    done = await queue.run(job["id"])
    assert done["status"] == "blocked"
    assert "مسیر فایل" in done["last_error"]
    assert fake.calls == []


@pytest.mark.asyncio
async def test_publish_blocks_missing_video_file(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    Path(video["video_path"]).unlink()
    fake = ConnectedComposio()
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    job = queue.create_job(target="telegram", video_job_id=video["id"], chat_id="123")
    done = await queue.run(job["id"])
    assert done["status"] == "blocked"
    assert "فایل ویدیو" in done["last_error"]
    assert fake.calls == []


@pytest.mark.asyncio
async def test_media_worker_requeues_inflight_publish_on_shutdown(settings, tmp_path):
    class SlowComposio(ConnectedComposio):
        async def execute(self, toolkit: str, slug: str, arguments: dict):
            await asyncio.sleep(10)
            return await super().execute(toolkit, slug, arguments)

    store = Store(tmp_path / "publish-resume.db")
    video = _make_video_ready(store, settings)
    queue = PublishingQueue(settings=settings, store=store, composio=SlowComposio())
    studio = VideoStudio(
        settings=settings, store=store, images=None, llm=None, tts=None, composer=None
    )
    worker = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.01),
        studio=studio,
        publishing=queue,
        interval=0.01,
        heartbeat_interval=1.0,
    )
    await worker.start()
    job = worker.create_publish_job(
        target="telegram", video_job_id=video["id"], chat_id="123"
    )
    deadline = time.time() + 5
    while time.time() < deadline:
        current = store.get_publish_job(job["id"])
        if current and current["status"] == "running":
            break
        await asyncio.sleep(0.01)
    await worker.stop()
    stopped = store.get_publish_job(job["id"])
    assert stopped["status"] == "queued"
    assert "راه‌اندازی مجدد" in stopped["last_error"]

    queue.composio = ConnectedComposio(result={"url": "https://example.com/resumed"})
    restarted = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.01),
        studio=studio,
        publishing=queue,
        interval=0.01,
        heartbeat_interval=1.0,
    )
    await restarted.start()
    try:
        deadline = time.time() + 8
        while time.time() < deadline:
            current = store.get_publish_job(job["id"])
            if current and current["status"] in {"published", "failed", "blocked"}:
                break
            await asyncio.sleep(0.02)
        done = store.get_publish_job(job["id"])
        assert done["status"] == "published"
        assert done["link"] == "https://example.com/resumed"
    finally:
        await restarted.stop()
        await studio.aclose()


@pytest.mark.asyncio
async def test_media_worker_publishes_without_any_client(settings, tmp_path):
    store = Store(tmp_path / "publish.db")
    video = _make_video_ready(store, settings)
    fake = ConnectedComposio(result={"url": "https://example.com/done", "id": "pub_1"})
    queue = PublishingQueue(settings=settings, store=store, composio=fake)
    studio = VideoStudio(
        settings=settings,
        store=store,
        images=None,
        llm=None,
        tts=None,
        composer=None,
    )
    worker = MediaWorker(
        store=store,
        settings=replace(settings, media_worker_interval=0.02),
        studio=studio,
        publishing=queue,
        interval=0.02,
        heartbeat_interval=1.0,
    )
    await worker.start()
    try:
        job = worker.create_publish_job(
            target="telegram", video_job_id=video["id"], chat_id="123"
        )
        deadline = time.time() + 8
        while time.time() < deadline:
            current = store.get_publish_job(job["id"])
            if current and current["status"] in {"published", "failed", "blocked"}:
                break
            await asyncio.sleep(0.03)
        current = store.get_publish_job(job["id"])
        assert current["status"] == "published"
        assert worker.status()["publish"]["published"] >= 1
    finally:
        await worker.stop()
        await studio.aclose()
