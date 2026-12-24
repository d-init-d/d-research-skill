# D Research v3.11.0-rc.2

## v3.11.0-rc.2 Release Notes

New candidate preparation for a version-scoped owner-directed promotion using
the existing schema-1.1 maintainer override. The owner has requested waiving
independent human GitHub review and live dogfood, conditional on independent
agent review. No completed live benchmark, human approval, or release is claimed.
The signed RC1 remains immutable. Runtime and verifier protocol are unchanged.

The candidate must be newly frozen, signed and GitHub-verified. All 27 local
verification checks, exact candidate and release CI, ancestry, annotated
verified tag objects, source/runtime archives, checksum manifests and provenance
attestations remain mandatory. No post-RC policy files may change. The owner
must confirm the exact new candidate after required verification; the schema
requires the authorization timestamp not to precede the verification timestamp.
No release evidence is fabricated. The candidate does not itself supply
`maintainer-override.json`, local verification or a stable tag.

See `docs/eval.md` for the scoped promotion contract and limitations. This
candidate is not proof of a statistical performance gain or live-run origin.

```sh
python3 scripts/check_contract.py self-test
python3 scripts/check_contract.py --release-tag v3.11.0-rc.2
node scripts/package_manifest_check.mjs
python3 tests/test_v311_owner_override.py
```

License remains CC BY-NC 4.0.
