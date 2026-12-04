from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlsplit

import pytest

from scripts.release_files import HTTP_PUBLIC, MANIFEST, PRODUCT, PUBLIC
from scripts.verify_publication import parse_manifest, verify


REVISION = "1" * 40
VERSION = "1.0.0"


@pytest.fixture
def web_server():
    files = {path: b"Fixture\n" for path in PUBLIC if path != MANIFEST}
    files.update({
        "index.html": b"<title>EnergyAtlas</title>",
        "release.json": json.dumps({
            "product": PRODUCT, "revision": REVISION, "version": VERSION,
            "qualification": "authorized-release",
        }).encode(),
        "generated/energy_analytics.json": json.dumps({
            "metadata": {"synthetic": True}, "records": [{}] * 8,
        }).encode(),
        "generated/pilot_geography.geojson": json.dumps({"features": [{}] * 4}).encode(),
    })
    manifest = "".join(f"{sha256(content).hexdigest()}  {path}\n" for path, content in sorted(files.items())).encode()
    files[MANIFEST] = manifest
    visited = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path.removeprefix("/energy-atlas/")
            visited.append(path)
            if path == "redirect":
                self.send_response(302)
                self.send_header("Location", "https://example.invalid/")
                self.end_headers()
                return
            if path not in files:
                self.send_error(404)
                return
            if files[path] is None:
                self.send_response(302)
                self.send_header("Location", "/energy-atlas/redirect")
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(files[path])

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/energy-atlas/", files, manifest, visited
        finally:
            server.shutdown()
            thread.join()


def test_every_file_and_manifest_are_checked(web_server):
    base, _, manifest, visited = web_server
    verify(base, manifest, REVISION, VERSION)
    assert len(visited) == len(HTTP_PUBLIC) and set(visited) == HTTP_PUBLIC


def test_deployment_control_file_need_not_be_served(web_server):
    base, files, manifest, visited = web_server
    del files[".nojekyll"]
    verify(base, manifest, REVISION, VERSION)
    assert ".nojekyll" not in visited
    assert set(visited) == HTTP_PUBLIC
    assert ".nojekyll" in parse_manifest(manifest)
    with pytest.raises(ValueError, match="missing allowlisted"):
        parse_manifest(b"\n".join(line for line in manifest.splitlines() if not line.endswith(b"  .nojekyll")) + b"\n")


@pytest.mark.parametrize("corruption", ["self-consistent replacement", "changed markup", "missing file", "redirect"])
def test_refuses_corrupted_live_publication(web_server, corruption):
    base, files, manifest, _ = web_server
    if corruption == "self-consistent replacement":
        files["atlas.css"] = b"corrupted"
        files[MANIFEST] = "".join(f"{sha256(content).hexdigest()}  {path}\n" for path, content in
                                  sorted(files.items()) if path != MANIFEST).encode()
        with pytest.raises(ValueError, match="differs from trusted"):
            verify(base, manifest, REVISION, VERSION)
    elif corruption == "changed markup":
        files["index.html"] = b"<title>EnergyAtlas replaced</title>"
        with pytest.raises(ValueError, match="checksum mismatch"):
            verify(base, manifest, REVISION, VERSION)
    else:
        if corruption == "missing file":
            del files["atlas.mjs"]
        else:
            files["atlas.mjs"] = None
        with pytest.raises(HTTPError) as error:
            verify(base, manifest, REVISION, VERSION)
        assert error.value.code == (404 if corruption == "missing file" else 302)
        assert "Public file: atlas.mjs" in error.value.__notes__


@pytest.mark.parametrize("path", ["../secret", "/etc/passwd", "C:/secret", "https://example.invalid/file",
                                  "web/index.html", "atlas.css"])
def test_refuses_unapproved_and_duplicate_manifest_entries(web_server, path):
    _, _, trusted, _ = web_server
    with pytest.raises(ValueError, match="Unapproved or duplicate"):
        parse_manifest(trusted + f"{'0' * 64}  {path}\n".encode())


def test_refuses_bad_checksum_or_wrong_destination(web_server):
    _, _, trusted, _ = web_server
    with pytest.raises(ValueError, match="Invalid SHA-256"):
        parse_manifest(b"g" + trusted[1:])
    with pytest.raises(ValueError, match="Unapproved verification destination"):
        verify("https://example.invalid/", trusted, REVISION, VERSION)


def test_refuses_wrong_revision_even_when_content_hash_matches(web_server):
    base, _, trusted, _ = web_server
    with pytest.raises(ValueError, match="identity"):
        verify(base, trusted, "2" * 40, VERSION)
