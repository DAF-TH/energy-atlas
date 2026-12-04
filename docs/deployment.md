# Controlled GitHub Pages deployment

The intended URL is `https://daf-th.github.io/energy-atlas/`. GitHub reports Actions as the publishing source and a `main` branch rule on the `github-pages` environment. GitHub reports no required-reviewer rule. The Product Owner must authorize the release operationally. These steps have not been executed against production.

## Release sequence

1. Qualify the draft candidate and complete independent review.
2. Obtain Product Owner acceptance and confirm the legal rights holder. Replace the pending notice with the approved, verified notice before qualifying and merging the final source. Use `Rights-holder status: Confirmed.` and `Copyright © 2026 <verified legal name>. All rights reserved.` with the actual name and no placeholder.
3. Merge only after separately authorized approval. Run the required push-to-`main` Quality gates workflow on the exact merged revision. The PR check is evidence for the candidate only.
4. After explicit release authorization, the authorized owner creates an **annotated** `v1.0.0` tag on that exact qualified revision. Record the SHA and successful main-push run ID as approval evidence. Preserve the tag.
5. Manually dispatch **Deploy an authorized release to Pages** from `main`. Enter version `1.0.0`, the full approved revision, and its successful CI run ID. The workflow rejects wrong refs, mismatched tags or revisions, and qualification evidence other than a successful Quality gates push to `main` for that exact revision. It checks live evidence through the GitHub API.
6. The build uses a clean detached checkout and requalifies the exact source. It produces one allowlisted runtime tree for both Pages and the official demo ZIP. The same workflow run retains the official ZIP, its checksum, and the trusted public SHA-256 manifest as artifacts.
7. The serialized deploy job uses the `github-pages` environment. Its separate verification job downloads the same-run trusted manifest, compares the deployed manifest byte for byte, and verifies every listed runtime file over HTTPS without redirects. Bounded retries accommodate propagation.
8. After successful public verification and separate approval, publish the official GitHub Release with the verified ZIP and checksum. The workflow does not create a tag or publish a Release.

## Portable packaging

The existing candidate command remains `python scripts/package_candidate.py --output dist/candidate`. Candidate metadata discloses tracked modifications and untracked runtime inputs. The later authorized workflow calls:

```sh
python scripts/package_candidate.py --official --version 1.0.0 \
  --approved-revision "$APPROVED_REVISION" --qualification "$RUNNER_TEMP/qualification.json" \
  --output dist/candidate
```

The evidence file comes from the workflow’s authenticated GitHub API request. The local packager checks evidence fields, revision, tag, source cleanliness, original Git blobs, rights notice, and approved runtime hashes. It does not independently authenticate a user-supplied JSON file or authorize publication. Output names are `energyatlas-v1.0.0-demo.zip` and `energyatlas-v1.0.0-demo.zip.sha256`. The archive contains the same runtime tree as Pages, the evaluation notice, startup instructions, and a manifest for all archive contents except the manifest itself.

## Rollback

Re-deploy only a previously authorized, signed-off revision with its existing annotated version tag, exact merged-main CI evidence, and fresh owner approval. Preserve existing version tags. Verify the result over HTTPS against that build's trusted manifest. There is no qualified rollback target before the first release. The current dispatcher supports version 1.0.0 only, so any future version or rollback policy expansion needs review.

## Workflow compatibility

GitHub reported that the previous checkout, setup-python, setup-node, and artifact actions targeted deprecated Node 20. The new immutable pins use Node 24-compatible releases: checkout 5.1.0, setup-python 6.3.0, setup-node 6.5.0, upload-artifact 6.0.0, download-artifact 7.0.0, and deploy-pages 5.0.1. upload-pages-artifact 5.0.0 wraps Node 24 upload-artifact 7.0.0. The optional configure-pages action was removed because these static files need no build configuration from it. The build reads source and Actions evidence, deploy alone receives Pages write and OIDC permissions, and verification reads the retained artifact. [GitHub runtime notice](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/) · [Official deploy-pages action](https://github.com/actions/deploy-pages/tree/v5.0.1) · [Official upload-pages-artifact action](https://github.com/actions/upload-pages-artifact/tree/v5.0.0)
