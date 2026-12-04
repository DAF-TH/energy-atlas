"""Release tests use disposable repositories and synthetic authorization evidence."""

from hashlib import file_digest, sha256
import json
import subprocess
from zipfile import ZipFile

import pytest

from scripts import package_candidate as pkg


def run_git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL).decode().strip()


@pytest.fixture
def release_source(tmp_path, monkeypatch):
    approved_notice = (pkg.ROOT / "RIGHTS_NOTICE.txt").read_bytes()
    root = tmp_path / "source"
    root.mkdir()
    run_git(root, "init", "--quiet")
    run_git(root, "config", "user.name", "Test fixture")
    run_git(root, "config", "user.email", "fixture@example.invalid")
    run_git(root, "config", "commit.gpgsign", "false")
    run_git(root, "config", "core.autocrlf", "false")
    run_git(root, "config", "tag.gpgSign", "false")
    monkeypatch.setattr(pkg, "ROOT", root)
    monkeypatch.setattr(pkg, "verify_dependencies", lambda: None)
    generated = {}
    for name in sorted(pkg.WEB):
        path = root / "web" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        content = f"Fixture for {name}\n".encode()
        path.write_bytes(content)
        if name.startswith("generated/"):
            generated[path.name] = (len(content), sha256(content).hexdigest())
    for name in pkg.NOTICES:
        (root / name).write_text("Fixture notice\n", encoding="utf-8")
    (root / "RIGHTS_NOTICE.txt").write_bytes(approved_notice)
    (root / "requirements.txt").write_text("")
    (root / "sources/census").mkdir(parents=True)
    (root / "sources/census/princeton-zcta-2020.json").write_text("{}")
    (root / ".gitignore").write_text("/web/generated/\n")
    monkeypatch.setattr("scripts.prepare_runtime.APPROVED", generated)
    run_git(root, "add", ".")
    run_git(root, "commit", "-qm", "Fixture baseline")
    revision = run_git(root, "rev-parse", "HEAD")
    run_git(root, "tag", "-a", "v1.0.0", "-m", "Disposable test authorization")
    qualification = {
        "id": 123, "head_sha": revision, "head_branch": "main", "event": "push",
        "status": "completed", "conclusion": "success", "path": ".github/workflows/ci.yml",
        "head_repository": {"full_name": "DAF-TH/energy-atlas"},
    }
    return root, revision, qualification


def verify_archive_checksum(directory, expected_name):
    checksum, filename = (directory / f"{expected_name}.sha256").read_text().rstrip("\n").split("  ")
    assert filename == expected_name
    with (directory / filename).open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == checksum


def test_candidate_preserves_dirty_source_disclosure_and_rights(release_source, tmp_path):
    root, revision, _ = release_source
    (root / "web/index.html").write_text("Modified candidate")
    out = tmp_path / "candidate"
    pkg.package(out, "1.0.0")
    metadata = json.loads((out / "web/release.json").read_bytes())
    assert metadata["revision"] == revision and metadata["tracked_source_dirty"]
    assert metadata["qualification"] == "release-candidate"
    assert not (out / pkg.OFFICIAL_ZIP_NAME).exists()
    verify_archive_checksum(out, pkg.ZIP_NAME)
    with ZipFile(out / pkg.ZIP_NAME) as archive:
        assert archive.read("web/RIGHTS_NOTICE.txt") == (root / "RIGHTS_NOTICE.txt").read_bytes()


def test_official_archives_equal_pages_tree_and_are_deterministic(release_source, tmp_path):
    root, revision, qualification = release_source
    (root / "scratch.txt").write_text("untracked engineering file")
    archives = []
    for name in ("first", "second"):
        out = tmp_path / name
        pkg.package(out, "1.0.0", official=True, approved_revision=revision, qualification=qualification)
        assert not (out / pkg.ZIP_NAME).exists()
        archive_path = out / pkg.OFFICIAL_ZIP_NAME
        archives.append(archive_path.read_bytes())
        verify_archive_checksum(out, pkg.OFFICIAL_ZIP_NAME)
        with ZipFile(archive_path) as archive:
            paths = {f"web/{path}" for path in pkg.PUBLIC}
            assert set(archive.namelist()) == paths | {"STARTUP.txt", "SHA256SUMS.txt"}
            for path in paths:
                assert archive.read(path) == (out / path).read_bytes()
            for line in archive.read("SHA256SUMS.txt").decode().splitlines():
                digest, path = line.split("  ")
                assert sha256(archive.read(path)).hexdigest() == digest
            metadata = json.loads(archive.read("web/release.json"))
            assert metadata["authorization"] == {"tag": "v1.0.0", "qualification_run_id": 123}
            assert metadata["revision"] == revision and not metadata["tracked_source_dirty"]
    assert archives[0] == archives[1]


@pytest.mark.parametrize(("problem", "message"), [
    ("revision", "match the authorized"), ("dirty", "clean tracked"), ("unapproved", "not tracked"),
    ("concealed", "differs from the authorized"), ("data", "differs from the approved baseline"),
    ("tag", "tag must identify"), ("lightweight_tag", "tag must identify"),
    ("pr_run", "successful main-push"), ("incorrect_run", "successful main-push"),
    ("pending_holder", "confirmation of the legal rights holder"), ("version", "1.0.0 only"),
])
def test_official_packaging_rejects_invalid_inputs(release_source, tmp_path, problem, message):
    root, revision, qualification = release_source
    approved_revision, version = revision, "1.0.0"
    if problem == "revision":
        approved_revision = "0" * 40
    elif problem in {"dirty", "concealed"}:
        if problem == "concealed":
            run_git(root, "update-index", "--assume-unchanged", "web/index.html")
        (root / "web/index.html").write_text("Changed runtime")
    elif problem in {"unapproved", "pending_holder", "tag", "lightweight_tag"}:
        if problem == "unapproved":
            run_git(root, "rm", "--cached", "web/index.html")
        elif problem == "pending_holder":
            (root / "RIGHTS_NOTICE.txt").write_text("Rights-holder status: Pending confirmation.\n")
            run_git(root, "add", "RIGHTS_NOTICE.txt")
        run_git(root, "commit", "--allow-empty", "-qm", "Later fixture revision")
        approved_revision = revision = run_git(root, "rev-parse", "HEAD")
        qualification["head_sha"] = revision
        if problem != "tag":
            run_git(root, "tag", "-d", "v1.0.0")
            if problem == "lightweight_tag":
                run_git(root, "tag", "v1.0.0")
            else:
                run_git(root, "tag", "-a", "v1.0.0", "-m", "Revised fixture authorization")
    elif problem == "pr_run":
        qualification["event"] = "pull_request"
    elif problem == "incorrect_run":
        qualification["head_sha"] = "0" * 40
    elif problem == "data":
        (root / "web/generated/energy_analytics.json").write_text("{}")
    elif problem == "version":
        version = "1.1.0"
    out = tmp_path / "rejected"
    with pytest.raises(ValueError, match=message):
        pkg.package(out, version, official=True, approved_revision=approved_revision, qualification=qualification)
    assert not out.exists()
