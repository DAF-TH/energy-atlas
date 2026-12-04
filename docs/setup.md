# Setup and reproduction

From a clean checkout, install Python 3.12, Node 24.22.3, npm, and Git. The browser suite uses Playwright Chromium. Linux runners may need browser system libraries installed by Playwright. Other Python packages and browser-tool pins are listed in the [qualification guide](quality-assurance.md).

## Linux shell

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
npm ci --ignore-scripts
npm test
python scripts/prepare_runtime.py
python -m pytest -q
npm run test:integration
python scripts/package_candidate.py --output dist/candidate
npx --no-install playwright install --with-deps chromium
npm run test:browser
```

## Windows PowerShell

```powershell
py -3.12 -m venv .venv
$env:Path = "$((Resolve-Path .venv\Scripts).Path);$env:Path"
python -m pip install -r requirements.txt
python -m pip check
npm.cmd ci --ignore-scripts
npm.cmd test
python scripts/prepare_runtime.py
python -m pytest -q
npm.cmd run test:integration
python scripts/package_candidate.py --output dist/candidate
npx.cmd --no-install playwright install chromium
npm.cmd run test:browser
```

Start either platform locally with `python -m http.server 3000 --bind 127.0.0.1 --directory web`. Open the loopback address in your browser. Bind more broadly only through an authorized Cloud preview that requires inbound access.

## Data lifecycle

`prepare_runtime.py` verifies the pinned dependencies, gated Census source, active Delta snapshot, and approved runtime bytes. It creates the synthetic Delta table only if absent. It stages all outputs before checking their SHA-256 and preserves valid identical output files. For deliberate regeneration, pass a new `--delta` path and a new `--output` directory, then compare the resulting manifests. Existing invalid data must be diagnosed or moved aside explicitly. Unexpected asset hashes or cross-platform geometry drift fail the gate.

The [geographic brief](geographic-design.md) records the exact Census query, vintage and checksum. The retained snapshot means ordinary preparation needs no network Census download. Node unit tests run independently of pilot assets. Integration tests require approved runtime files.

## Portable candidate

Extract `energyatlas-v1.0.0-rc-demo.zip` into an empty directory and verify `SHA256SUMS.txt`. Use `sha256sum -c SHA256SUMS.txt` on Linux or `Get-FileHash -Algorithm SHA256` against the manifest on PowerShell. From the extracted directory, run the same loopback server command above. Startup requires no pipeline packages or Node dependencies. Tiles require optional internet access. Use a new packaging output directory for every build.
