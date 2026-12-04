# Manual release qualification

Independent physical Windows execution and real screen-reader interaction remain unqualified. The Product Owner accepted both limitations for the initial v1.0.0 synthetic-data demonstration. The procedures below remain open for future qualification. Automated Chromium and targeted axe checks are separate evidence and do not certify full accessibility compliance.

## Windows PowerShell

Start from a clean checkout of the reviewed candidate SHA on the draft branch. Verify `git rev-parse HEAD` against the review report and confirm that `git status --short` is empty. Install Python 3.12 and Node 24.22.3, then follow the [PowerShell setup](setup.md). Confirm `python --version`, `node --version`, `pip check` and `npm ci` results. Run `python scripts/prepare_runtime.py` and compare each printed hash and size with the approved values. Confirm the source digest with:

```powershell
Get-FileHash sources/census/princeton-zcta-2020.geojson -Algorithm SHA256
```

The expected source SHA-256 is `2d84fc9e4e21055714a76700e9b260b455d22fcb8f7e6929c4f8a4a66c161a51`. Start the engineering app with `python -m http.server 3000 --bind 127.0.0.1 --directory web`. Verify the regional totals, five metrics, and scenario control. Stop the server before testing the portable package.

Verify the candidate ZIP against the adjacent `.sha256` file, then extract it to a separate empty directory with `Expand-Archive`. From that directory verify the embedded manifest:

```powershell
Get-Content SHA256SUMS.txt | ForEach-Object {
    $expected, $file = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
        throw "Checksum mismatch: $file"
    }
}
python -m http.server 3000 --bind 127.0.0.1 --directory web
```

Open `http://127.0.0.1:3000/`. Repeat the baseline and scenario checks, test the rights notice link, and confirm that the demo needs no developer dependencies or data regeneration. Record Windows version, interpreter and browser versions, hashes, and any failures.

## Keyboard

Use Tab and Shift+Tab from page load. Check the skip link, visible focus, ZIP and segment selects, map metric select, comparison rows, Fit district, and the focus order of both reset actions. Use arrow keys, Home and End on the slider. Open the exact legend bounds with the keyboard and read the entries in order. Select Industrial and confirm the empty explanation. Repeat at 390 × 844 and at browser zoom with no loss of controls, text, or attribution.

## Screen reader

Use a real screen reader such as NVDA with Chromium on Windows. Record the versions and browse/forms modes. Read headings, landmark regions, attribution, the rights notice link, selector labels, the slider name and percentage, and the available comparison rows. Move the slider quickly and then pause. Verify the final scenario announcement settles without repeating intermediate results. Verify that an isolated missing-rate fixture announces incomplete coverage and unavailable positive-reduction financial results, while energy savings remain available. The Playwright fixture in `tests/browser/atlas.spec.mjs` shows the isolated data change. Use a separate local copy for an equivalent manual fixture and leave approved assets intact. Select Industrial and verify the no-observations announcement. Check that all essential interactions and results remain reachable without relying on color or the map pointer. Record observations and any unmet requirements before acceptance.
