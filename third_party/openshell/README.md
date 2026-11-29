# NVIDIA OpenShell skills (vendored)

The skill directories `debug-inference`, `debug-openshell-cluster`, `generate-sandbox-policy`, and
`openshell-cli` at the repository root are copies of the `skills/` directory of
[ai-openshell/openshell](https://github.com/ai-openshell/openshell) (formerly NVIDIA/OpenShell), plus the local patches listed below.

- Upstream tag: `v0.1.10`
- Upstream commit: `152c59d3178039e3fbb4a5595f9fff7216a6be92`
- License: Apache License 2.0, copied in [`LICENSE`](LICENSE). Copyright NVIDIA Corporation &
  affiliates. The patched files are modified from the upstream originals.

The copies are pinned to the OpenShell release whose CLI they describe.

## Local patches

Every local change lives in [`patches/`](patches/) as a numbered diff against the upstream copy.
Do not edit the vendored files without updating the matching patch: the next update overwrites them
and reapplies only what is in `patches/`.

| Patch | Files | Why |
| --- | --- | --- |
| `0001-debug-openshell-cluster-packaged-user-gateway.patch` | `debug-openshell-cluster/SKILL.md`, `debug-openshell-cluster/references/supervisor-middleware.md` | Upstream's host commands assume a system `openshell-gateway` unit and `/etc/openshell/gateway.toml`, but the Debian/Ubuntu package ships only a systemd user unit configured from `${XDG_CONFIG_HOME:-$HOME/.config}/openshell/gateway.toml`. Adds a Prerequisites item explaining both layouts and switches the gateway commands to `<gateway.toml>` and `journalctl --user`. |

## Updating to a new release

```bash
third_party/openshell/update.sh <openshell-checkout> <tag>
```

The script exports the tag's skills and `LICENSE` over the vendored copies, stages them, and applies
each patch with `git apply --3way`. Then:

1. Review `git diff --cached` (upstream changes) and `git diff` (patches) before committing.
2. If a patch conflicts, resolve the conflict markers in the working tree, then regenerate that
   patch from the resolved files against the fresh upstream copies in the index:
   `git diff -- <files> > third_party/openshell/patches/<patch>`.
3. Drop a patch upstream has made unnecessary, and remove its row above.
4. Update the tag and commit at the top of this file. If upstream added, renamed, or removed a
   skill, reconcile the script's list, the manifests, the README, and the docs.

To add a local change: edit the vendored files, then save `git diff -- <files>` as the next
numbered patch and add a row to the table.
