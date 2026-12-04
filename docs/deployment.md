# Controlled GitHub Pages deployment

The intended URL is `https://daf-th.github.io/energy-atlas/`. GitHub reports Actions as the publishing source and a `main` branch rule on the `github-pages` environment. GitHub reports no required-reviewer rule. The Product Owner must authorize the release operationally. These steps have not been executed against production.

## Release sequence

1. Qualify the draft candidate and complete independent review.
2. Obtain Product Owner merge approval. Preserve the finalized notice with attribution to Daniel Alberto Falcon dos Santos as confirmed by the Product Owner, to the extent applicable rights are held. The initial v1.0.0 demonstration carries the accepted Windows and real screen-reader qualification limitations.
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

## REL-R01 — Read-only qualification of the original v1.0.0 deployment

Deployment run 47267971441 built and deployed the authorized revision `6e594d63ef8dfb65c577890f27e9f4100c5aaa1a`, but HTTP verification failed with 404. The owner confirmed that `.nojekyll` is not served. This deployment-control marker remains mandatory in the original trusted build manifest and in local artifact verification; it is not a public HTTP runtime file. All other manifest entries must be fetched and verified, with no general 404 exemption. The public manifest must still match the original trusted manifest byte for byte.

After approval and merge of the maintenance PR, manually dispatch **Verify existing v1.0.0 release (REL-R01)** from `main`. The read-only workflow retrieves the original release-integrity artifact (ID 15808524954) from deployment run 47267971441 and validates the original release identity and every HTTP runtime file. It does not build, deploy, retag, or publish a release. Preserve the original failed run as incident evidence and retain the recovery run as separate qualification evidence. A successful recovery is required before official GitHub Release publication.
