"""Offline queue idempotency and Drive reconciliation tests."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import app
import dwb
import history
import live_queue


SESSION = "a" * 32
WORKER = "b" * 32
REQUEST = "c" * 32
RELATIVE = "DWBKit/QueueTests"


class LocalDriveFixture:
    def __init__(self, root):
        self.root = Path(root)
        self.relative = RELATIVE
        self.data = {
            "project": {"local": str(self.root), "relative": self.relative},
            "sessions": {
                SESSION: {"local": str(self.root), "relative": self.relative}
            },
        }

    def settings(self):
        return self.data["project"]

    def route(self, session, relative=None):
        return self.data["sessions"][session]

    def folder(self, session, relative=None):
        route = self.route(session, relative)
        return Path(route["local"]) / route["relative"] / "live" / session


class LiveQueueRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.root = (base / "project").resolve()
        self.root.mkdir()
        (self.root / "assets").mkdir()
        (self.root / "renders").mkdir()
        self.drive_root = base / "My Drive"
        self.drive_root.mkdir()
        self.drive = LocalDriveFixture(self.drive_root)
        self._create_project()
        self._create_session()
        self.body = {
            "op": "enqueue",
            "request": REQUEST,
            "session": SESSION,
            "version": 1,
            "shot": "S01",
        }

    def tearDown(self):
        self.temp.cleanup()

    def _create_project(self):
        image_bytes = b"controlled-test-image-bytes"
        image_hash = hashlib.sha256(image_bytes).hexdigest()
        asset = "assets/" + image_hash + ".png"
        (self.root / asset).write_bytes(image_bytes)
        plan = {
            "version": 1,
            "title": "Queue Test",
            "target": dwb.DEFAULT_TARGET,
            "shots": [{
                "id": "S01",
                "title": "Opening",
                "action": "A person enters the room.",
                "camera": "Static wide shot.",
                "sound": "Quiet room tone.",
                "aspect": "16:9",
                "role": "first_frame",
                "seconds": 4,
                "image": asset,
            }],
        }
        script = "A person enters the room."
        review = {
            "revision": dwb.revision_of(plan, script),
            "status": "approved",
            "note": "",
        }
        history.commit(self.root, plan, script, review, "test", "approved fixture")

    def _create_session(self, age_seconds=0):
        state = {
            "session": {"id": SESSION, "worker": WORKER, "relative": RELATIVE},
            "jobs": [],
            "selected": {},
        }
        live_queue.save(self.root, state)
        workers = self.drive.folder(SESSION) / "workers"
        workers.mkdir(parents=True, exist_ok=True)
        pulse = {
            "worker": WORKER,
            "session": SESSION,
            "time": time.time() - age_seconds,
            "phase": "ready",
            "gpu": "l4",
            "upscale": True,
        }
        dwb.save(workers / (WORKER + ".json"), dwb.encoded(pulse))

    def _locked_enqueue(self):
        with app.MUTATIONS, dwb.locked(self.root):
            return live_queue.action(self.root, self.drive, self.body)


    def test_new_worker_heartbeat_is_discovered_after_session_restart(self):
        new_worker = "d" * 32
        workers = self.drive.folder(SESSION) / "workers"
        dwb.save(workers / (new_worker + ".json"), dwb.encoded({
            "worker": new_worker, "session": SESSION, "time": time.time() + 2.0,
            "phase": "ready", "gpu": "l4", "upscale": True,
        }))
        self.assertEqual(live_queue.worker_status(self.drive, {"id": SESSION, "worker": WORKER})["worker"], new_worker)

    def test_restart_rebinds_unpublished_job_to_replacement_worker(self):
        new_worker = "d" * 32
        workers = self.drive.folder(SESSION) / "workers"
        dwb.save(workers / (new_worker + ".json"), dwb.encoded({
            "worker": new_worker, "session": SESSION, "time": time.time() + 2.0,
            "phase": "ready", "gpu": "l4", "upscale": True,
        }))
        state = live_queue.load(self.root)
        state["jobs"].append({"id": REQUEST, "session": SESSION, "worker": WORKER,
                              "status": "sending", "shot": "S01", "version": 1,
                              "dispatch_at": time.time()})
        live_queue.save(self.root, state)
        live_queue.reconcile(self.root, self.drive)
        job = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(job["worker"], new_worker)
        self.assertEqual(job["status"], "sending")
        self.assertFalse((self.drive.folder(SESSION) / "to" / new_worker / REQUEST / "request.json").exists())

    def test_restart_marks_published_unknown_outcome_failed_without_redispatch(self):
        new_worker = "d" * 32
        workers = self.drive.folder(SESSION) / "workers"
        dwb.save(workers / (new_worker + ".json"), dwb.encoded({
            "worker": new_worker, "session": SESSION, "time": time.time() + 2.0,
            "phase": "ready", "gpu": "l4", "upscale": True,
        }))
        state = live_queue.load(self.root)
        state["jobs"].append({"id": REQUEST, "session": SESSION, "worker": WORKER,
                              "status": "running", "shot": "S01", "version": 1,
                              "published_at": time.time(), "started_at": time.time()})
        live_queue.save(self.root, state)
        old_box = self.drive.folder(SESSION) / "to" / WORKER / REQUEST
        old_box.mkdir(parents=True)
        dwb.save(old_box / "request.json", dwb.encoded({"id": REQUEST}))
        dwb.save(old_box / "claim.json", dwb.encoded({"id": REQUEST, "started_at": time.time()}))
        live_queue.reconcile(self.root, self.drive)
        job = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(job["status"], "failed")
        self.assertIn("outcome is unknown", job["error"])
        self.assertFalse((self.drive.folder(SESSION) / "to" / new_worker / REQUEST / "request.json").exists())

    def test_duplicate_request_id_is_idempotent(self):
        first = live_queue.action(self.root, self.drive, self.body)
        second = live_queue.action(self.root, self.drive, dict(self.body, priority=1))
        state = live_queue.load(self.root)
        self.assertEqual(len(state["jobs"]), 1)
        self.assertEqual(state["jobs"][0]["id"], REQUEST)
        self.assertEqual(state["jobs"][0]["priority"], 0)
        self.assertEqual(first["jobs"][0]["id"], second["jobs"][0]["id"])

    def test_enqueue_persists_valid_priority_and_rejects_invalid_values(self):
        body = dict(self.body, priority=1)
        live_queue.action(self.root, self.drive, body)
        self.assertEqual(live_queue.load(self.root)["jobs"][0]["priority"], 1)
        with self.assertRaisesRegex(ValueError, "ระดับความสำคัญ"):
            live_queue.action(self.root, self.drive, dict(self.body, request="d" * 32, priority=2))
        self.assertEqual(len(live_queue.load(self.root)["jobs"]), 1)

    def test_scheduler_dispatches_priority_then_preserves_fifo_within_level(self):
        live_queue.action(self.root, self.drive, self.body)
        state = live_queue.load(self.root)
        normal = state["jobs"][0]
        second_normal = dict(normal, id="d" * 32, shot="S02", take=2,
                             status="queued", created=normal["created"] + 2, priority=0)
        high = dict(normal, id="e" * 32, shot="S03", take=3,
                    status="queued", created=normal["created"] + 3, priority=1)
        low = dict(normal, id="f" * 32, shot="S04", take=4,
                   status="queued", created=normal["created"] + 4, priority=-1)
        normal["priority"] = 0
        state["jobs"].extend([second_normal, high, low])
        live_queue.save(self.root, state)

        with patch.dict("os.environ", {"DWBKIT_MAX_CONCURRENT": "1"}):
            live_queue.reconcile(self.root, self.drive)
            state = live_queue.load(self.root)
            self.assertEqual([job["status"] for job in state["jobs"]], ["queued", "queued", "sending", "queued"])
            high_box = self.drive.folder(SESSION) / "to" / WORKER / high["id"]
            self.assertTrue((high_box / "request.json").is_file())

            dwb.save(high_box / "result.json", dwb.encoded({
                "id": high["id"], "status": "failed", "error": "controlled test completion",
            }))
            live_queue.reconcile(self.root, self.drive)
            live_queue.reconcile(self.root, self.drive)
            state = live_queue.load(self.root)
            self.assertEqual(state["jobs"][0]["status"], "sending")
            self.assertEqual(state["jobs"][1]["status"], "queued")
            self.assertEqual(state["jobs"][3]["status"], "queued")

    def test_concurrent_duplicate_requests_are_serialized_by_production_locks(self):
        barrier = threading.Barrier(3)

        def submit():
            barrier.wait(timeout=3)
            return self._locked_enqueue()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit), pool.submit(submit)]
            barrier.wait(timeout=3)
            results = [future.result(timeout=5) for future in futures]

        self.assertEqual(len(live_queue.load(self.root)["jobs"]), 1)
        self.assertEqual([result["jobs"][0]["id"] for result in results], [REQUEST, REQUEST])

    def test_reconcile_publishes_request_once_and_preserves_job_identity(self):
        live_queue.action(self.root, self.drive, self.body)
        live_queue.reconcile(self.root, self.drive)
        box = self.drive.folder(SESSION) / "to" / WORKER / REQUEST
        request_file = box / "request.json"
        self.assertTrue(request_file.is_file())
        first_bytes = request_file.read_bytes()
        payload = dwb.read_json(request_file)
        self.assertEqual(payload["id"], REQUEST)
        self.assertEqual(payload["session"], SESSION)
        self.assertEqual(payload["shot"], "S01")

        live_queue.reconcile(self.root, self.drive)
        self.assertEqual(request_file.read_bytes(), first_bytes)
        self.assertEqual(len(live_queue.load(self.root)["jobs"]), 1)
        self.assertEqual(live_queue.load(self.root)["jobs"][0]["status"], "sending")

    def test_completed_colab_receipt_writes_generation_manifest_and_output_hash(self):
        live_queue.action(self.root, self.drive, self.body)
        live_queue.reconcile(self.root, self.drive)
        box = self.drive.folder(SESSION) / "to" / WORKER / REQUEST
        movie = box / "movie.mp4"
        movie.write_bytes(b"fake-but-verified-video")
        digest = hashlib.sha256(movie.read_bytes()).hexdigest()
        dwb.save(box / "result.json", dwb.encoded({
            "id": REQUEST, "status": "done", "bytes": movie.stat().st_size,
            "streams": ["video", "audio"], "sha256": digest,
            "render_finished_at": time.time(),
        }))
        live_queue.reconcile(self.root, self.drive)
        state = live_queue.load(self.root)
        self.assertEqual(state["jobs"][0]["status"], "done")
        manifest = self.root / "renders" / "manifests" / (REQUEST + ".json")
        self.assertTrue(manifest.is_file())
        data = dwb.read_json(manifest)
        self.assertEqual(data["provider"], "h3-colab")
        self.assertEqual(data["output"]["sha256"], digest)
        self.assertEqual(data["input_assets"][0]["sha256"], hashlib.sha256(b"controlled-test-image-bytes").hexdigest())

    def _fail_published_job(self):
        live_queue.action(self.root, self.drive, self.body)
        live_queue.reconcile(self.root, self.drive)
        box = self.drive.folder(SESSION) / "to" / WORKER / REQUEST
        dwb.save(box / "result.json", dwb.encoded({
            "id": REQUEST, "status": "failed", "error": "transient worker error",
        }))
        live_queue.reconcile(self.root, self.drive)
        return box

    def test_failed_h3_job_can_retry_same_pinned_inputs_with_new_identity(self):
        self._fail_published_job()
        original = live_queue.load(self.root)["jobs"][0]
        result = live_queue.action(self.root, self.drive, {
            "op": "retry", "id": REQUEST, "session": SESSION,
        })
        state = live_queue.load(self.root)
        self.assertEqual(len(state["jobs"]), 2)
        retry = state["jobs"][1]
        self.assertEqual(retry["status"], "queued")
        self.assertEqual(retry["attempt"], 2)
        self.assertEqual(retry["retry_of"], REQUEST)
        self.assertNotEqual(retry["id"], REQUEST)
        self.assertEqual(retry["raw"], original["raw"])
        self.assertEqual(retry["seed"], original["seed"])
        self.assertEqual(retry["input_assets"], original["input_assets"])
        self.assertEqual(result["jobs"][1]["status"], "queued")
        duplicate = live_queue.action(self.root, self.drive, {
            "op": "retry", "id": REQUEST, "session": SESSION,
        })
        self.assertEqual(len(duplicate["jobs"]), 2)  # Duplicate click does not queue another retry.
        live_queue.reconcile(self.root, self.drive)
        retry_box = self.drive.folder(SESSION) / "to" / WORKER / retry["id"]
        self.assertTrue((retry_box / "request.json").is_file())

    def test_retry_rejects_changed_input_asset_hash(self):
        self._fail_published_job()
        original = live_queue.load(self.root)["jobs"][0]
        asset = self.root / original["input_assets"][0]["path"]
        asset.write_bytes(b"changed-after-failure")
        with self.assertRaisesRegex(ValueError, "Input Asset เปลี่ยนแปลง"):
            live_queue.action(self.root, self.drive, {
                "op": "retry", "id": REQUEST, "session": SESSION,
            })
        self.assertEqual(len(live_queue.load(self.root)["jobs"]), 1)

    def test_retry_attempt_number_increases_across_failed_retry_chain(self):
        self._fail_published_job()
        first = live_queue.action(self.root, self.drive, {"op": "retry", "id": REQUEST, "session": SESSION})
        retry_id = first["jobs"][1]["id"]
        state = live_queue.load(self.root)
        retry = state["jobs"][1]
        retry.update(status="failed", error="retry also failed")
        live_queue.save(self.root, state)
        second = live_queue.action(self.root, self.drive, {"op": "retry", "id": retry_id, "session": SESSION})
        self.assertEqual(second["jobs"][2]["attempt"], 3)
        self.assertEqual(second["jobs"][2]["retry_of"], retry_id)

    def test_legacy_failed_job_without_provider_metadata_can_retry_safely(self):
        self._fail_published_job()
        state = live_queue.load(self.root)
        state["jobs"][0].pop("provider", None)
        state["jobs"][0].pop("provider_version", None)
        state["jobs"][0].pop("input_assets", None)
        live_queue.save(self.root, state)
        result = live_queue.action(self.root, self.drive, {
            "op": "retry", "id": REQUEST, "session": SESSION,
        })
        retry = live_queue.load(self.root)["jobs"][1]
        self.assertEqual(result["jobs"][1]["status"], "queued")
        self.assertEqual(retry["provider"], "h3-colab")
        self.assertEqual(retry["input_assets"][0]["sha256"], hashlib.sha256(b"controlled-test-image-bytes").hexdigest())

    def test_retry_is_only_available_for_failed_jobs(self):
        live_queue.action(self.root, self.drive, self.body)
        with self.assertRaises(FileExistsError):
            live_queue.action(self.root, self.drive, {
                "op": "retry", "id": REQUEST, "session": SESSION,
            })

    def test_stale_worker_heartbeat_prevents_enqueue(self):
        self._create_session(age_seconds=181)
        with self.assertRaisesRegex(ValueError, "รอให้ Notebook พร้อมรับเทค"):
            live_queue.action(self.root, self.drive, self.body)
        self.assertEqual(live_queue.load(self.root)["jobs"], [])

    def test_only_queued_job_can_be_cancelled(self):
        live_queue.action(self.root, self.drive, self.body)
        result = live_queue.action(
            self.root, self.drive, {"op": "cancel", "id": REQUEST}
        )
        self.assertEqual(live_queue.load(self.root)["jobs"][0]["status"], "cancelled")
        self.assertEqual(result["jobs"][0]["status"], "cancelled")

    def test_running_cancel_publishes_handshake_and_waits_for_worker_receipt(self):
        live_queue.action(self.root, self.drive, self.body)
        live_queue.reconcile(self.root, self.drive)
        box = self.drive.folder(SESSION) / "to" / WORKER / REQUEST
        state = live_queue.load(self.root)
        state["jobs"][0]["status"] = "running"
        live_queue.save(self.root, state)
        result = live_queue.action(self.root, self.drive, {"op": "cancel", "id": REQUEST})
        job = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(job["status"], "cancel_requested")
        self.assertEqual(result["jobs"][0]["status"], "cancel_requested")
        self.assertEqual(dwb.read_json(box / "cancel.json")["id"], REQUEST)
        # Repeated cancellation is idempotent and does not claim completion.
        again = live_queue.action(self.root, self.drive, {"op": "cancel", "id": REQUEST})
        self.assertEqual(again["jobs"][0]["status"], "cancel_requested")
        self.assertEqual(live_queue.load(self.root)["jobs"][0]["status"], "cancel_requested")
        dwb.save(box / "result.json", dwb.encoded({"status": "cancelled", "id": REQUEST}))
        live_queue.reconcile(self.root, self.drive)
        self.assertEqual(live_queue.load(self.root)["jobs"][0]["status"], "cancelled")

    def test_running_job_cannot_be_cancelled_as_if_still_queued(self):
        live_queue.action(self.root, self.drive, self.body)
        state = live_queue.load(self.root)
        state["jobs"][0]["status"] = "running"
        live_queue.save(self.root, state)
        with self.assertRaises(FileExistsError):
            live_queue.action(
                self.root, self.drive, {"op": "cancel", "id": REQUEST}
            )


    def test_expired_prepublication_dispatch_lease_returns_job_to_queue(self):
        live_queue.action(self.root, self.drive, self.body)
        state = live_queue.load(self.root)
        state["jobs"][0].update(status="sending", dispatch_at=time.time() - live_queue.DISPATCH_LEASE_SECONDS - 5)
        live_queue.save(self.root, state)
        # A stale worker pulse makes dispatch unavailable; reclaim is still safe
        # because request.json has never been published to Drive.
        pulse_path = self.drive.folder(SESSION) / "workers" / (WORKER + ".json")
        pulse = dwb.read_json(pulse_path)
        pulse["time"] = time.time() - 181
        dwb.save(pulse_path, dwb.encoded(pulse))
        live_queue.reconcile(self.root, self.drive)
        job = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(job["status"], "queued")
        self.assertIn("lease_expired_at", job)
        self.assertFalse((self.drive.folder(SESSION) / "to" / WORKER / REQUEST / "request.json").exists())

    def test_published_request_is_never_reclaimed_by_dispatch_lease(self):
        live_queue.action(self.root, self.drive, self.body)
        live_queue.reconcile(self.root, self.drive)
        state = live_queue.load(self.root)
        state["jobs"][0].update(status="sending", dispatch_at=time.time() - live_queue.DISPATCH_LEASE_SECONDS - 5)
        live_queue.save(self.root, state)
        live_queue.reconcile(self.root, self.drive)
        job = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(job["status"], "sending")
        self.assertTrue((self.drive.folder(SESSION) / "to" / WORKER / REQUEST / "request.json").exists())

    def test_configurable_concurrency_dispatches_only_available_slots(self):
        live_queue.action(self.root, self.drive, self.body)
        state = live_queue.load(self.root)
        second = dict(state["jobs"][0])
        second.update(id="d" * 32, shot="S01", take=2, status="queued", created=time.time())
        state["jobs"].append(second)
        live_queue.save(self.root, state)
        with patch.dict("os.environ", {"DWBKIT_MAX_CONCURRENT": "2"}):
            live_queue.reconcile(self.root, self.drive)
        jobs = live_queue.load(self.root)["jobs"]
        self.assertEqual([job["status"] for job in jobs], ["sending", "sending"])
        for job in jobs:
            request = self.drive.folder(SESSION) / "to" / WORKER / job["id"] / "request.json"
            self.assertTrue(request.is_file())

    def test_concurrency_limit_is_bounded_and_defaults_to_serial(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(live_queue.max_concurrent(), 1)
        with patch.dict("os.environ", {"DWBKIT_MAX_CONCURRENT": "99"}):
            self.assertEqual(live_queue.max_concurrent(), 8)
        with patch.dict("os.environ", {"DWBKIT_MAX_CONCURRENT": "invalid"}):
            self.assertEqual(live_queue.max_concurrent(), 1)


if __name__ == "__main__":
    unittest.main()


class TakeReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders").mkdir()
        self.job = "e" * 32
        class EmptyDrive:
            data = {}
            def settings(self): return {"local": "", "relative": ""}
        self.drive = EmptyDrive()
        live_queue.save(self.root, {"session": None, "selected": {}, "jobs": [
            {"id": self.job, "shot": "S01", "take": 1, "status": "done", "source": None}
        ]})

    def tearDown(self):
        self.temp.cleanup()

    def test_review_note_and_decision_are_persisted_per_take(self):
        result = live_queue.action(self.root, self.drive, {
            "op": "review", "id": self.job,
            "note": "จังหวะกล้องดี แต่เสียง ambience ดังไป",
            "review_status": "rejected",
        })
        row = next(job for job in result["jobs"] if job["id"] == self.job)
        self.assertEqual(row["review_note"], "จังหวะกล้องดี แต่เสียง ambience ดังไป")
        self.assertEqual(row["review_status"], "rejected")
        saved = live_queue.load(self.root)["jobs"][0]
        self.assertEqual(saved["review_status"], "rejected")
        self.assertIn("review_updated_at", saved)

    def test_review_rejects_invalid_status_and_oversized_note(self):
        with self.assertRaisesRegex(ValueError, "สถานะ Review"):
            live_queue.action(self.root, self.drive, {"op": "review", "id": self.job,
                                                "note": "ok", "review_status": "ship_it"})
        with self.assertRaisesRegex(ValueError, "4,000"):
            live_queue.action(self.root, self.drive, {"op": "review", "id": self.job,
                                                "note": "x" * 4001, "review_status": "pending"})

    def test_review_is_only_available_for_completed_native_takes(self):
        state = live_queue.load(self.root)
        state["jobs"][0]["status"] = "running"
        live_queue.save(self.root, state)
        with self.assertRaisesRegex(FileExistsError, "สถานะเทคเปลี่ยนแล้ว"):
            live_queue.action(self.root, self.drive, {"op": "review", "id": self.job,
                                                "note": "not ready", "review_status": "approved"})
