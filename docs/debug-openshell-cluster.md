# debug-openshell-cluster

Vendored from [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) `v0.1.9` under the Apache License 2.0, with one local patch; provenance, patches, and update steps are in [`third_party/openshell/`](../third_party/openshell/README.md). Change it only through a patch there.

Diagnoses an OpenShell gateway that is unhealthy, unreachable, or cannot create sandboxes, despite
its name not only on Kubernetes: it covers CLI reachability, gateway startup dependencies and
configuration preflight, and Docker, Podman, Kubernetes/Helm, and VM compute drivers, with a table of
common failures. Supervisor middleware troubleshooting is in
`debug-openshell-cluster/references/supervisor-middleware.md`.

The local patch adapts its host commands to the packaged gateway, a systemd user unit configured
from `${XDG_CONFIG_HOME:-$HOME/.config}/openshell/gateway.toml`, while keeping the system-unit
layout as an alternative.
