from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from app.image_queue import ImageQueue
from app.main import create_app
from app.store import Store
from tests.fakes import FakeBamyan, FakeComposio, FakeImages, ScriptedLLM


def _queue(store: Store, settings, images: FakeImages) -> ImageQueue:
    return ImageQueue(store=store, settings=settings, images=images, interval=0.01)


def _wait_for_job(client: TestClient, job_id: str, timeout: float = 8.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = client.get(f"/api/images/jobs/{job_id}")
        assert response.status_code == 200
        job = response.json()["job"]
        if job["status"] in {"completed", "failed", "cancelled"}:
            return job
        time.sleep(0.02)
    raise AssertionError("image batch did not finish in time")


@pytest.fixture
def batch_client(settings):
    images = FakeImages()
    app = create_app(
        settings=settings,
        llm=ScriptedLLM(["ok"]),
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
        images=images,
    )
    with TestClient(app) as test_client:
        yield test_client, images


def test_batch_request_is_accepted_then_runs_in_the_worker(batch_client):
    client, images = batch_client
    response = client.post(
        "/api/images/batch",
        json={"prompts": ["پرترهٔ اداری ۱", "پرترهٔ اداری ۲"], "label": "لابی"},
    )
    assert response.status_code == 202
    job = response.json()["job"]
    assert job["status"] in {"queued", "running", "completed"}
    assert job["total"] == 2

    finished = _wait_for_job(client, job["job_id"] if "job_id" in job else job["id"])
    assert finished["status"] == "completed"
    assert finished["completed"] == 2
    assert len(images.calls) == 2

    for number in (1, 2):
        url = f"/files/images/{finished['id']}/{number:02d}.png"
        served = client.get(url)
        assert served.status_code == 200
        assert served.content.startswith(b"\x89PNG")


def test_batch_validation_rejects_empty_and_oversized_requests(batch_client):
    client, _images = batch_client
    assert client.post("/api/images/batch", json={"prompts": ["   "]}).status_code == 422
    too_many = [f"تصویر {index}" for index in range(25)]
    assert client.post("/api/images/batch", json={"prompts": too_many}).status_code == 422


def test_batch_job_list_reports_queue_status(batch_client):
    client, _images = batch_client
    client.post("/api/images/batch", json={"prompts": ["یک تصویر"]})
    payload = client.get("/api/images/jobs").json()
    assert payload["queue"]["mode"] == "cloud-queue"
    assert payload["jobs"]

    status = client.get("/api/status").json()
    assert status["images"]["queue"]["mode"] == "cloud-queue"


def test_missing_job_returns_404(batch_client):
    client, _images = batch_client
    assert client.get("/api/images/jobs/img_missing").status_code == 404
    assert client.post("/api/images/jobs/img_missing/cancel").status_code == 404


async def test_queue_resumes_at_first_missing_file(settings):
    store = Store(settings.db_path)
    images = FakeImages(fail_on={1})
    queue = _queue(store, settings, images)
    job = queue.create_job(["یک", "دو", "سه"])
    assert job["status"] == "queued"

    first = await queue.run(job["id"])
    assert first["completed"] == 2
    assert first["failed"] == 1
    assert first["status"] == "completed"
    assert first["error"]
    assert len(first["files"]) == 2
    assert len(images.calls) == 3

    store.update_image_job(job["id"], status="running")
    recovered = queue.recover()
    assert job["id"] in recovered["resumed"]
    assert store.get_image_job(job["id"])["resumed_count"] == 1

    images.fail_on = set()
    second = await queue.run(job["id"])
    assert second["completed"] == 3
    assert second["failed"] == 1
    assert len(images.calls) == 4
    assert len(second["files"]) == 3


async def test_all_failed_items_mark_job_failed(settings):
    store = Store(settings.db_path)
    images = FakeImages(fail_on={0})
    queue = _queue(store, settings, images)
    job = queue.create_job(["یک"])
    finished = await queue.run(job["id"])
    assert finished["status"] == "failed"
    assert finished["completed"] == 0
    assert finished["errors"]


async def test_cancel_marks_job_cancelled(settings):
    store = Store(settings.db_path)
    queue = _queue(store, settings, FakeImages())
    job = queue.create_job(["یک"])
    cancelled = queue.cancel(job["id"])
    assert cancelled["status"] == "cancelled"
    assert queue.cancel("img_missing") is None


async def test_queue_rejects_empty_and_huge_batches(settings):
    store = Store(settings.db_path)
    queue = _queue(store, settings, FakeImages())
    with pytest.raises(ValueError):
        queue.create_job(["   "])
    with pytest.raises(ValueError):
        queue.create_job([f"p{index}" for index in range(queue.max_items + 1)])
    clamp = queue.create_job(["p"], width=9000, height=9000)
    assert clamp["width"] == 2048
    assert clamp["height"] == 2048
