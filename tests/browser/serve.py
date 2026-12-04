"""Serve the qualified static files under the GitHub Pages project subpath."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory


source = Path(os.environ.get("EA_WEB_ROOT", "dist/candidate/web"))
with TemporaryDirectory() as directory:
    copytree(source, Path(directory) / "energy-atlas")
    handler = partial(SimpleHTTPRequestHandler, directory=directory)
    with ThreadingHTTPServer(("127.0.0.1", 4173), handler) as server:
        server.serve_forever()
