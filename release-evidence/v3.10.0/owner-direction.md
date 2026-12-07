# Owner Release Direction: D Research v3.10.0

- **Repository:** `d-init-d/d-research-skill`
- **Maintainer / Owner:** `d-init-d`
- **Candidate Tag:** `v3.10.0-rc.1` (`76bdc1a84e2f13d894df05b985d7d6a1cd0c92c8`)
- **Candidate Commit:** `17d4aae064d418ee96d11e37e67d84417cafdcf6`
- **Target Stable Release:** `v3.10.0`
- **Authorized At:** `2026-12-07T01:01:00Z`

## Decision

Promote the signed `v3.10.0-rc.1` candidate snapshot to `v3.10.0` stable under `approved_with_waivers`.
All deterministic self-tests, pytest suites, Ruff lint checks, artifact profile builds, capability superset checks,
and exact-commit CI matrix runs (Ubuntu & Windows including Chromium smoke, run `47665578621`) completed with zero failures.

## Disclosed Waivers

- `independent_reviewer`: Solo repository owner release (`d-init-d`) with signed commits, signed annotated tags, and automated CI attestation.
- `live_dogfood`: Deferred external live held-out agent dogfood run under owner authorization; full deterministic suite and live CI Chromium integration passed.
