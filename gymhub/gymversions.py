"""Versioned gyms: upload a bundle, validate it on a worker, publish it.

    upload  the board unpacks the bundle and checks the manifest and every problem.json, but never
            imports the author's code. It stores the bundle, records version N as "validating" and
            queues a validation job.
    validate  a worker that may run the uploader's code fetches the bundle, and on the pool checks
            that every grader loads, every starter FAILS its tests and every reference solution
            (problems/<slug>/solution/) PASSES them (gymhub/runner/validate.py).
    publish  only a version that passed: its exercises replace the gym's live ones. A version that
            failed is kept with its report and never reaches learners.

    gym_versions/{gym}__v{NNNN}   gym, version, sha, size, status, created_by, created_at, job,
                                  exercises, errors, checks, warnings, finished_at
    gyms/{gym}                    ... source "bundle", version, bundle {sha, key, version}
    blobs: bundles/<gym>/<sha>.tar.gz and catalogs/<gym>/<sha>.json (the public catalog)

Learners only ever see the published version. Jobs carry the bundle they grade with, so a job
queued before a new version is published still runs against the version the learner saw.

Shared by the board (uploads, worker API) and runners in direct mode (completing jobs).
"""

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from gymhub import packages
from gymhub.blobs import bundle_key, open_blobs
from gymhub.store import Store, new_id, now, problem_id

STATUSES = {"validating", "published", "failed"}
VALIDATE_TIMEOUT = 1800
ENRICH_KEYS = {"case_template", "benchable", "examples"}  # what a worker may add to the board's own catalog
MAX_EXAMPLES = 64_000  # bytes of example cases per exercise (gymkit/examples.py stays under 40 000)


class UploadRejected(ValueError):
    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message)
        self.errors = errors or []


def version_id(gym_id: str, version: int) -> str:
    return f"{gym_id}__v{version:04d}"


def catalog_key(gym_id: str, sha: str) -> str:
    return f"catalogs/{gym_id}/{sha}.json"


def keys_key(gym_id: str, sha: str) -> str:
    """Answer keys of the non-code exercises: private, never in the public catalog."""
    return f"keys/{gym_id}/{sha}.json"


def versions(store: Store, gym_id: str) -> list[dict]:
    docs = [{**doc, "id": doc_id} for doc_id, doc in store.where("gym_versions", "gym", gym_id)]
    return sorted(docs, key=lambda doc: doc.get("version", 0), reverse=True)


def upload(store: Store, blobs, data: bytes, uid: str, email: str, may_publish=None, extra: dict | None = None,
           take_over: bool = False) -> dict:
    """Check and store a bundle, record its version and queue its validation. Returns the version doc.

    `may_publish(existing_gym_doc_or_None, gym_id)` returns why this user may not publish to that gym id, or None.
    `extra` is kept on the version (e.g. forked_from) and copied to the gym when it is first published.
    `take_over`: the version may replace a gym a machine publishes from its local files (a hosted board's
    own gyms, gymhub/courses.py); that gym stays as it is until the version passes validation."""
    with tempfile.TemporaryDirectory(prefix="gym-upload-") as tmp:
        try:
            package = packages.unpack(data, Path(tmp))
        except packages.BundleError as exc:
            raise UploadRejected(str(exc)) from exc
        errors = packages.validate_upload(package)
        if errors:
            raise UploadRejected(f"{len(errors)} problem(s) in the bundle", errors)
        gym_id = package.id
        catalog = packages.public_catalog(package)
        keys = packages.answer_keys(package)
    existing = store.get("gyms", gym_id)
    if existing is not None and existing.get("source") != "bundle" and not take_over:
        raise UploadRejected(f"{gym_id!r} is a gym published by a machine's local files; choose another id")
    if may_publish is not None:
        reason = may_publish(existing, gym_id)
        if reason:
            raise UploadRejected(reason)
    elif existing is not None and existing.get("owner_uid") not in (None, uid):
        raise UploadRejected(f"{gym_id!r} belongs to someone else")
    sha = packages.bundle_hash(data)
    history = versions(store, gym_id)
    for doc in history:
        if doc.get("sha") == sha and doc.get("status") in {"validating", "published"}:
            return {**doc, "duplicate": True}
    number = max([doc.get("version", 0) for doc in history] + [(existing or {}).get("version", 0)]) + 1
    blobs.put(bundle_key(gym_id, sha), data)
    blobs.put(catalog_key(gym_id, sha), json.dumps(catalog).encode())
    blobs.put(keys_key(gym_id, sha), json.dumps(keys).encode())
    doc_id = version_id(gym_id, number)
    job_id = new_id()
    bundle = {"sha": sha, "key": bundle_key(gym_id, sha), "version": number}
    requires = packages.requirements(package)
    version = {
        "gym": gym_id, "version": number, "sha": sha, "size": len(data), "status": "validating",
        "title": package.manifest.get("title"), "exercises": len(catalog["problems"]),
        "created_by": email, "uid": uid, "created_at": now(), "job": job_id,
        "errors": [], "checks": [], "warnings": [], **(extra or {}),
    }
    store.set("gym_versions", doc_id, version)
    store.set(
        "jobs", job_id,
        {
            "gym": gym_id, "slug": "", "problem": None, "lang": "", "action": "validate", "code": None,
            "options": {}, "status": "queued", "created_at": now(), "created_by": email, "uid": uid,
            "isolated": True, "requires": requires, "bundle": bundle, "version_doc": doc_id, "output": "",
        },
    )
    return {**version, "id": doc_id}


def _clean_checks(checks) -> list[dict]:
    clean = []
    for check in (checks if isinstance(checks, list) else [])[:2000]:
        if isinstance(check, dict):
            clean.append({
                "slug": str(check.get("slug", ""))[:80], "lang": str(check.get("lang", ""))[:20],
                "what": str(check.get("what", ""))[:60], "ok": bool(check.get("ok")),
                "detail": str(check.get("detail", ""))[:500],
            })
    return clean


def _missing_checks(blobs, version: dict, checks: list[dict]) -> list[tuple[str, str, str]]:
    """What the package requires (every exercise, starter and reference) that the report does not show passing.

    The report comes from a machine, so the board computes the required set from the stored bundle itself.
    """
    try:
        with tempfile.TemporaryDirectory(prefix="gym-finish-") as tmp:
            package = packages.unpack(blobs.get(bundle_key(version["gym"], version["sha"])), Path(tmp))
            required = packages.required_checks(package)
            if _bundle_grading(version):
                # The same immutable object will serve grading. Verify it against the
                # actual package before replacing any live exercises.
                keys = json.loads(blobs.get(keys_key(version["gym"], version["sha"])))
                if keys != packages.answer_keys(package):
                    return [("", "", "the stored answer keys do not match the bundle")]
    except Exception as exc:  # no bundle to compare with: nothing can be published from it
        return [("", "", f"the stored bundle could not be read ({type(exc).__name__})")]
    passing = {(c["slug"], c["lang"], c["what"]) for c in checks if c["ok"]}
    return sorted(required - passing)


def fail(store: Store, job: dict, reason: str) -> None:
    """A validation job ended without a verdict (cancelled, or its machine kept disappearing): the version failed."""
    doc_id = job.get("version_doc")
    version = store.get("gym_versions", doc_id) if doc_id else None
    if version is not None and version.get("status") == "validating":
        store.set("gym_versions", doc_id, {"status": "failed", "errors": [reason], "finished_at": now()}, merge=True)


@contextmanager
def _publication(store, version):
    """Keep overlapping repository publishers from interleaving writes to the live problems.
    A crashed publisher cannot block the course indefinitely.
    """
    if not _bundle_grading(version):
        yield True
        return
    gym = version["gym"]
    token = new_id()

    def take(current):
        if current and current.get("until", 0) > now():
            return current
        return {"holder": token, "until": now() + VALIDATE_TIMEOUT}

    lock = store.transact("course_publications", gym, take)
    if lock["holder"] != token:
        yield False
        return
    try:
        yield True
    finally:
        store.claim("course_publications", gym, {"holder": token}, {"until": 0})


def finish(store: Store, blobs, job: dict, final: dict) -> None:
    """A validation job ended: publish its version if every check passed, else record why not."""
    doc_id = job.get("version_doc")
    version = store.get("gym_versions", doc_id) if doc_id else None
    if version is None or version.get("status") != "validating":
        return
    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    checks = _clean_checks(result.get("checks"))
    warnings = [str(item)[:300] for item in (result.get("warnings") or [])][:50]
    failed = [check for check in checks if not check["ok"]]
    errors = [f"{c['slug']} [{c['lang']}]: {c['what']}: {c['detail']}".strip(": ") for c in failed][:100]
    missing = _missing_checks(blobs, version, checks) if not failed else []
    errors += [f"no result for {slug} [{lang}]: {what}" if lang else f"no result for {slug}: {what}"
               for slug, lang, what in missing[:20]]
    passed = bool(final.get("ok")) and bool(result.get("ok")) and bool(checks) and not failed and not missing
    if not passed and not errors:
        tail = (final.get("output") or "").strip().splitlines()[-5:]
        errors = ["validation did not finish: " + (" / ".join(tail) or final.get("status", "error"))]
    fields = {"checks": checks, "warnings": warnings, "errors": errors, "finished_at": now()}
    if not passed:
        store.set("gym_versions", doc_id, {**fields, "status": "failed"}, merge=True)
        return
    with _publication(store, version) as acquired:
        if not acquired:
            store.set("gym_versions", doc_id, {**fields, "status": "failed",
                                              "errors": ["Another version is publishing. Retry this version."]}, merge=True)
            return
        _publish_validated(store, blobs, doc_id, version, result, fields)


def _publish_validated(store, blobs, doc_id, version, result, fields):
    gym_id = version["gym"]
    live = store.get("gyms", gym_id) or {}
    if live.get("version", 0) > version["version"]:
        store.set("gym_versions", doc_id, {**fields, "status": "failed",
                                           "errors": [f"v{live['version']} was published first"]}, merge=True)
        return
    catalog = json.loads(blobs.get(catalog_key(gym_id, version["sha"])))
    enrich = result.get("enrich") if isinstance(result.get("enrich"), dict) else {}
    bundled = _bundle_grading(version)
    try:  # bundled or not: an exercise whose key changed is written again
        keys = json.loads(blobs.get(keys_key(gym_id, version["sha"])))
    except Exception:  # versions uploaded before non-code kinds existed have none
        keys = {}
    previous = _previous_catalog(blobs, gym_id, live)
    before = _begin_publish(store, gym_id, live, bundled)
    published, digests, changed = _publish(store, gym_id, version, catalog, enrich, previous, keys, before)
    if version.get("source") == "repo":
        # Build after validation so code without runnable examples stays out. Leave room
        # for Firestore field overhead and fall back to live reads for oversized versions.
        summary = json.dumps(guest_steps(published, version["version"]), separators=(",", ":"))
        if len(summary) + len(json.dumps({**version, **fields}, default=str)) < 800_000:
            fields["guest_steps"] = summary
    if not bundled:
        _publish_keys(store, gym_id, version, catalog, keys, previous, changed)
    store.set(PUBLISHED_ROWS, gym_id, {"gym": gym_id, "version": version["version"], "sha": version["sha"],
                                       "keys": None if bundled else sum(p.get("kind", "code") != "code" for p in published),
                                       "digests": json.dumps(digests, separators=(",", ":"))})
    store.set("gym_versions", doc_id, {**fields, "status": "published"}, merge=True)


PUBLISHED_ROWS = "published_rows"  # published_rows/{gym}: version, sha, keys (how many; None: in the bundle), digests (JSON: slug -> digest)


def is_live(row: dict | None, version: int) -> bool:
    """Whether an exercise row belongs to the published `version` of its gym. A publish leaves unchanged
    exercises alone, so a row may be from an earlier version. A newer one is from a publish in progress."""
    number = (row or {}).get("version")
    return isinstance(number, int) and isinstance(version, int) and 0 < number <= version


def _digest(row: dict, key) -> str:
    """Everything a learner or the grader gets for one exercise, except the version it was written in."""
    content = {name: value for name, value in row.items() if name not in ("version", "updated_at")}
    return hashlib.sha256(json.dumps([content, key], sort_keys=True, default=str).encode()).hexdigest()[:32]


def _begin_publish(store: Store, gym_id: str, live: dict, bundled: bool = False) -> dict[str, str]:
    """The digests of the rows now in the store, or {} when they are not known for certain: then every row
    is written. The record is emptied until this publish ends, so a publish that stops halfway, or runs
    at the same time as another, makes the next one write everything."""
    found = {}

    def apply(doc):
        found.clear()
        found.update(doc or {})
        return {"gym": gym_id}

    store.transact(PUBLISHED_ROWS, gym_id, apply)
    if (not is_bundle_gym(live) or not found.get("sha") or found.get("version") != live.get("version")
            or found["sha"] != (live.get("bundle") or {}).get("sha")):
        return {}
    if (found.get("keys") is None) != bundled:  # the keys move between rows and the bundle
        return {}
    digests = json.loads(found.get("digests") or "{}")
    # A row deleted or added by anything else shows in the counts.
    if (store.count_where("problems", "gym", gym_id) != len(digests)
            or not bundled and store.count_where("answer_keys", "gym", gym_id) != found["keys"]):
        return {}
    return digests


def _has_empty_key(value) -> bool:
    """True when a dict anywhere inside has a key Firestore rejects as a field name ("")."""
    if isinstance(value, dict):
        return any(key == "" or not isinstance(key, str) or _has_empty_key(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_has_empty_key(item) for item in value)
    return False


def _previous_catalog(blobs, gym_id, live):
    sha = (live.get("bundle") or {}).get("sha")
    if is_bundle_gym(live) and isinstance(sha, str) and _SAFE.fullmatch(sha):
        try:
            rows = json.loads(blobs.get(catalog_key(gym_id, sha)))["problems"]
            return {p["slug"]: p.get("kind", "code") for p in rows}
        except Exception:  # missing legacy catalog or transient blob error: use the count and scan
            pass
    return {}


def prune_gym_rows(store: Store, collection: str, gym_id: str, slugs: set[str],
                   previous=None, version=None) -> None:
    """Upserts make the count exact. Delete known extras first, then repair any drift."""
    if previous and version:
        for slug, kind in previous.items():
            if slug not in slugs and (collection == "problems" or kind != "code"):
                store.delete_older(collection, problem_id(gym_id, slug), gym_id, version)
    if store.count_where(collection, "gym", gym_id) == len(slugs):
        return
    expected = {problem_id(gym_id, slug) for slug in slugs}
    for doc_id, _ in store.where(collection, "gym", gym_id):
        if doc_id not in expected:
            if version:
                store.delete_older(collection, doc_id, gym_id, version)
            else:
                store.delete(collection, doc_id)


def guest_activity(problem: dict, version: int) -> bool:
    if not is_live(problem, version) or not problem.get("slug"):
        return False
    kind = problem.get("kind")
    if kind in ("lesson", "checklist"):
        return True
    if kind != "code" or not (problem.get("starters") or {}).get("python"):
        return False
    try:
        cases = json.loads(problem.get("examples") or "{}").get("cases")
    except (ValueError, TypeError, AttributeError):
        return False
    return isinstance(cases, list) and bool(cases)


def guest_steps(problems, version: int) -> list[dict]:
    fields = ("slug", "title", "kind", "minutes", "difficulty", "track", "order")
    return [{k: p[k] for k in fields if k in p} for p in problems if guest_activity(p, version)]


def _publish(store: Store, gym_id: str, version: dict, catalog: dict, enrich: dict, previous=None,
             keys=None, before=None) -> tuple[list[dict], dict[str, str], set[str]]:
    """Write the exercises that differ from the digests in `before`. Returns every exercise, the new digests
    and the slugs written. Their answer keys must be written too: a row and its key carry the same version."""
    published, digests, changed = [], {}, set()
    bundle = {"sha": version["sha"], "key": bundle_key(gym_id, version["sha"]), "version": version["version"]}
    slugs = set()
    for problem in catalog["problems"]:
        slug = problem["slug"]
        extra = enrich.get(slug) if isinstance(enrich.get(slug), dict) else {}
        extra = {key: value for key, value in extra.items() if key in ENRICH_KEYS}
        if "case_template" in extra and (len(json.dumps(extra["case_template"])) > 20_000
                                         or _has_empty_key(extra["case_template"])):
            extra.pop("case_template")  # too big, or a map Firestore cannot store (a "" key, e.g. the empty set)
        if "examples" in extra and not (isinstance(extra["examples"], str) and len(extra["examples"]) <= MAX_EXAMPLES):
            extra.pop("examples")  # a JSON string from gymkit/examples.py; anything else is dropped
        slugs.add(slug)
        row = {**problem, **extra, "gym": gym_id, "version": version["version"], "updated_at": now()}
        digests[slug] = _digest(row, (keys or {}).get(slug))
        if (before or {}).get(slug) != digests[slug]:
            store.set("problems", problem_id(gym_id, slug), row)
            changed.add(slug)
        published.append(row)
    prune_gym_rows(store, "problems", gym_id, slugs, previous, version["version"])
    live = store.get("gyms", gym_id)
    fields = {
        **catalog["gym"], "id": gym_id, "problems": len(slugs), "source": "bundle", "version": version["version"],
        "bundle": bundle, "published_at": now(), "updated_at": now(),
    }
    if _bundle_grading(version):
        fields["grading_manifest"] = f'{version["version"]}:{version["sha"]}'
    elif (live or {}).get("grading_manifest"):
        fields["grading_manifest"] = None
    if not is_bundle_gym(live):  # first publish (or taking over a machine's gym): the uploader owns it
        # A hosted board's own gyms (gymhub/courses.py seed_bundles) start public; everything else private.
        # A gym taken over from a machine keeps the settings made on the board.
        live = live or {}
        visibility = live.get("visibility") or ("public" if version.get("initial_visibility") == "public" else "private")
        fields.update({"owner_uid": version.get("uid"), "owner_email": version.get("created_by"), "visibility": visibility,
                       "editors": live.get("editors", []), "learners": live.get("learners", []),
                       "tags": live.get("tags", []), "allow_fork": live.get("allow_fork", False)})
        if version.get("forked_from"):
            fields["forked_from"] = version["forked_from"]
    store.set("gyms", gym_id, fields, merge=True)  # keep the owner's settings across versions
    return published, digests, changed


def _bundle_grading(version):
    return version.get("source") == "repo" and (
        os.environ.get("GYMHUB_STORE_PREFIX") == "staging-" or os.environ.get("GYMHUB_BUNDLE_GRADING") == "1"
    )


@lru_cache(maxsize=16)
def _private_keys(blobs, gym, sha):
    """Only immutable, validated bundles. Never put these in the shared browse cache."""
    keys = json.loads(blobs.get(keys_key(gym, sha), timeout=5))
    catalog = json.loads(blobs.get(catalog_key(gym, sha), timeout=5))
    return {p["slug"]: (p, keys[p["slug"]]) for p in catalog["problems"]
            if p.get("kind", "code") not in ("code", packages.ENV_KIND)}


def answer_key(store, gym, slug, doc, problem):
    """Resolve the live version's private key. Never fall back to an older row on failure."""
    marker = doc.get("grading_manifest")
    if marker is None:
        return store.get("answer_keys", problem_id(gym, slug)) or {}
    version = doc.get("version")
    bundle = doc.get("bundle") or {}
    sha = bundle.get("sha")
    if (not is_bundle_gym(doc) or doc.get("id") != gym or not isinstance(version, int)
            or not isinstance(sha, str) or not _SAFE.fullmatch(sha) or marker != f"{version}:{sha}"
            or bundle.get("key") != bundle_key(gym, sha) or bundle.get("version") != version
            or problem.get("gym") != gym or problem.get("slug") != slug or not is_live(problem, version)):
        return {}
    try:
        public, key = _private_keys(open_blobs(), gym, sha)[slug]
    except (Exception, SystemExit):  # storage unavailable, corrupt or unconfigured
        return {}
    kind = public["kind"]
    if kind != problem.get("kind") or not isinstance(key, dict):
        return {}
    # A row from an earlier version is either unchanged since then or a stale copy of another question.
    if problem["version"] != version and any(problem.get(name) != value for name, value in public.items()):
        return {}
    return {"gym": gym, "slug": slug, "version": problem["version"], "kind": kind, "key": key}


def _publish_keys(store: Store, gym_id: str, version: dict, catalog: dict, keys: dict, previous=None,
                  changed=None) -> None:
    """answer_keys/{gym}__{slug}: kind, key, version. Read only by the board's grader. `changed`: the slugs to write."""
    kinds = {problem["slug"]: problem.get("kind", "code") for problem in catalog["problems"]}
    for slug, kind in kinds.items():
        if kind != "code" and (changed is None or slug in changed):
            store.set("answer_keys", problem_id(gym_id, slug),
                      {"gym": gym_id, "slug": slug, "kind": kind, "key": keys.get(slug) or {}, "version": version["version"]})
    prune_gym_rows(store, "answer_keys", gym_id, {slug for slug, kind in kinds.items() if kind != "code"},
                   previous, version["version"])


def is_bundle_gym(gym_doc: dict | None) -> bool:
    return bool(gym_doc) and gym_doc.get("source") == "bundle"


_SAFE = re.compile(r"^[0-9a-f]{64}$")


def bundle_for_job(job: dict) -> dict | None:
    bundle = job.get("bundle")
    if isinstance(bundle, dict) and _SAFE.match(str(bundle.get("sha", ""))):
        return bundle
    return None
