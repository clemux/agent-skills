# debug-openshell-cluster

Vendored unmodified from [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) `v0.1.9` under the Apache License 2.0; provenance and update steps are in [`third_party/openshell/`](../third_party/openshell/README.md). Edit it only by re-vendoring from upstream.

Diagnoses an OpenShell gateway that is unhealthy, unreachable, or cannot create sandboxes, despite
its name not only on Kubernetes: it covers CLI reachability, gateway startup dependencies and
configuration preflight, and Docker, Podman, Kubernetes/Helm, and VM compute drivers, with a table of
common failures. Supervisor middleware troubleshooting is in
`debug-openshell-cluster/references/supervisor-middleware.md`.

Several of its commands use a system `openshell-gateway` unit and `/etc/openshell/gateway.toml`; a
gateway run as a user service keeps its unit and configuration elsewhere.
