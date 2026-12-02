# GitHub readiness checklist

The working directory has no Git metadata. Review the staging set before creating a repository. No remote was configured and no files were published.

## Proposed source tree

```text
backend/      FastAPI app, dependency manifests and backend tests
frontend/     React/TypeScript source, Vite configuration and npm lockfile
tests/        Upload/engine regression and optional browser verification
docs/         Historical baseline and consolidation evidence
data/         Directory markers only
logs/         Directory marker only
root          README, deployment instructions, launcher, Compose and example env
```

- Ignore bundled interpreters, package installs, caches, builds, logs, local database files, certificates, environment secrets, original archives, private model weights, captured images, references and inspection outputs.
- Keep `frontend/package-lock.json` and all dependency manifests. Vite build output is recreated from the lockfile. No serving workflow needs a committed `dist` directory.
- Local model weights are controlled inputs. The app currently disables model inference and runs without them. Retain originals in authorized storage.
- The existing optional demo image is private and excluded. Startup and upload paths operate without it. Backend test setup alone can supply a synthetic replacement for sample-dependent API tests.
- `.env.example` includes local placeholders and no live credentials. The Docker Compose database password is the explicit local example `change-me`.

From the owner’s workspace, after reviewing this list:

```sh
git init -b main
git status --short --untracked-files=all
git add --dry-run -- .
git add -- .
git diff --cached --name-status
git diff --cached --check
git diff --cached
```

Only after reviewing the actual staged content:

```sh
git commit -m "Baseline Wire-Harness Latest full stack"
```

The temporary proposed index contained 125 paths. It contained no binary files and no matches for the token/private-key signature scan. The only credential-pattern hit was the documented local Compose placeholder. This review complements the owner’s staging review.

The local Phase 00 dataset inventory is excluded because the filenames include factory capture identifiers. Keep it with the original archives under the same access policy. Historical references to that inventory may therefore point to a local-only file. The two historical cloud audit files contain intentional Markdown hard-break spaces that Git reports during the initial whitespace check.

## Final freeze review

The final proposed index contains 128 paths, with 49 under backend, 39 under frontend, 19 under docs, 5 under tests, 6 data directory markers, 1 log marker, and 9 top-level configuration, manifest, launcher and documentation files. The scan covered staged documentation and executable source. The local dataset inventory contains private capture identifiers. Access requires permission to read the factory archive on the authorized workstation. Human-readable capture identifiers were removed from the published-facing comparison table while retaining the Phase 00 historical inventory locally. No datasets, databases, bundled runtimes, generated bundles, proprietary references, or private keys were staged. Registry integrity hashes and the documented local Compose password are expected.
