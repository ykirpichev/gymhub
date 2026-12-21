"""Optional, per-job Modal Sandbox for the Rattle course. No remote work at import."""

import io
import json
import os
import re
import tarfile
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, wait
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

from gymhub.runner import pooled


PREBUILT = "ghcr.io/rattle-tools/rattle@sha256:63a26ab8cb51849f2247d9e47f4b2af3a6fcb786e558e908f761bcdba9cdddc8"
_RECIPE = {"prepare.sh", "export.py", "lab", "lab/BUILD.bazel", "lab/src", "lab/src/main.rt",
           "lab/proofs", "lab/proofs/Lib.antt"}


def _toolchain(modal):
    """Modal keys this layer on the pinned toolchain and the fixed lab recipe only."""
    return (modal.Image.from_registry(PREBUILT, add_python="3.13", setup_dockerfile_commands=["USER root"])
            .add_local_dir(pooled.REPO / "deploy/rattle", "/opt/prepare", copy=True,
                           ignore=lambda path: path.as_posix() not in _RECIPE)
            .run_commands("timeout 300 sh /opt/prepare/prepare.sh"))


@lru_cache(maxsize=1)
def _app(modal):
    return modal.App.lookup("gymhub-rattle", create_if_missing=True)


@lru_cache(maxsize=1)
def _prepared_image(modal, app):
    return _toolchain(modal).build(app)


def image_ref() -> str:
    ref = os.environ.get("GYMHUB_RATTLE_MODAL_IMAGE", "").strip()
    if (not pooled.dispatch_only() and re.fullmatch(r"(prebuilt|im-[\w-]+|[\w./:-]+@sha256:[0-9a-f]{64})", ref)
            and find_spec("modal")):
        return ref
    return ""


def _upload(box, folder: Path):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        archive.add(folder, arcname="work")
    proc = box.exec("sh", "-c", "cd /tmp && mkdir outputs && tar xzf -", text=False)
    data.seek(0)
    while chunk := data.read(65536):
        proc.stdin.write(chunk)
        proc.stdin.drain()
    proc.stdin.write_eof()
    proc.stdin.drain()
    if proc.wait():
        raise RuntimeError("Could not stage the Rattle job in Modal")


def _read(box, file: str, size: int) -> str:
    proc = box.exec("tail", "-c", str(size), file)
    text = proc.stdout.read()
    return text if proc.wait() == 0 else ""


def run(adapter, job, on_output, timeout: int):
    import modal

    ref = image_ref()
    if not ref:
        raise RuntimeError("Missing pinned GYMHUB_RATTLE_MODAL_IMAGE")
    action = job["action"]
    with tempfile.TemporaryDirectory(prefix="rattle-modal-") as tmp:
        folder = Path(tmp)
        if action == "validate":
            command = pooled.stage_validation(adapter.mounts[0], folder, graders=False)
        else:
            command = pooled.stage(adapter, job["slug"], "rattle", job["code"],
                                   {**(job.get("options") or {}), "action": action},
                                   job.get("user_progress") if action == "test" else None, folder, graders=False)
        app = _app(modal)
        if ref == "prebuilt":
            # The first build can take longer than a job lease. Renew it while
            # Modal resolves the shared image, before creating a paid Sandbox.
            with ThreadPoolExecutor(max_workers=1) as builder:
                build = builder.submit(_prepared_image, modal, app)
                while not wait([build], timeout=10).done:
                    if on_output("Rattle · preparing the shared proof image on Modal\n"):
                        return "Rattle job cancelled.\n", False, None, None
                image = build.result()
            pooled._copy_package("gymkit", folder)
        else:
            image = modal.Image.from_id(ref) if ref.startswith("im-") else modal.Image.from_registry(ref)
        box = modal.Sandbox.create(
            "sleep", "infinity", app=app,
            image=image, block_network=True, cpu=(4, 4), memory=(16384, 16384), timeout=timeout,
        )
        try:
            _upload(box, folder)
            proc = box.exec("sh", "-c", 'exec "$@" >/tmp/grade.log 2>&1', "grade", *command,
                            env={"POOL_WORK": "/tmp/work", "POOL_OUTPUTS": "/tmp/outputs",
                                 "PYTHONUNBUFFERED": "1", "GYM_SANDBOX": "1", "HOME": "/tmp"})
            while (code := proc.poll()) is None:
                if on_output(_read(box, "/tmp/grade.log", 150000)):
                    return "Rattle job cancelled.\n", False, None, None
                time.sleep(0.5)
            output = _read(box, "/tmp/grade.log", 150000)
            result = None
            if action != "run":
                filename = "result.json" if action == "validate" else "progress.json"
                raw = _read(box, "/tmp/outputs/" + filename, 2_000_000)
                if raw:
                    result = json.loads(raw)
            return output, code == 0, code, result
        finally:
            box.terminate()
