# NVIDIA OpenShell skills (vendored)

The skill directories `debug-inference`, `debug-openshell-cluster`, `generate-sandbox-policy`, and
`openshell-cli` at the repository root are unmodified copies of the `skills/` directory of
[NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell).

- Upstream tag: `v0.1.9`
- Upstream commit: `ce58cf8e9b953281352d98a637e41616295b1318`
- License: Apache License 2.0, copied in [`LICENSE`](LICENSE). Copyright NVIDIA Corporation &
  affiliates.

The copies are pinned to the OpenShell release whose CLI they describe. Edit them only by
re-vendoring from upstream, so local changes cannot drift from the source.

## Updating to a new release

From an upstream checkout, export the release tag over the vendored copies, then review the diff:

```bash
git -C <openshell-checkout> archive <tag> skills LICENSE | tar -x -C <scratch-dir>
cp -r <scratch-dir>/skills/{debug-inference,debug-openshell-cluster,generate-sandbox-policy,openshell-cli} <this-repo>/
cp <scratch-dir>/LICENSE <this-repo>/third_party/openshell/LICENSE
```

Upstream may add, rename, or remove skills; reconcile the manifests, README, and docs when it
does. Update the tag and commit above.
