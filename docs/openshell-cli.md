# openshell-cli

Vendored unmodified from [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) `v0.1.9` under the Apache License 2.0; provenance and update steps are in [`third_party/openshell/`](../third_party/openshell/README.md). Edit it only by re-vendoring from upstream.

Guides an agent through the `openshell` CLI: registering and selecting gateways, creating,
connecting to, and deleting sandboxes, provider and profile management including credential
refresh, the policy iteration loop (watch denials, pull, edit, push with `--wait`), BYOC images,
port forwarding and exposed services, and settings. It treats `openshell --help` as authoritative
over its own text.

Hands policy content to [generate-sandbox-policy](generate-sandbox-policy.md), gateway failures to
[debug-openshell-cluster](debug-openshell-cluster.md), and inference failures to
[debug-inference](debug-inference.md).
