# generate-sandbox-policy

Vendored unmodified from [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) `v0.1.9` under the Apache License 2.0; provenance and update steps are in [`third_party/openshell/`](../third_party/openshell/README.md). Edit it only by re-vendoring from upstream.

Turns plain-language requirements, optionally with API documentation, into OpenShell sandbox
`network_policies` and `network_middlewares` YAML. It picks the narrowest shape that fits (L4,
an access preset, or explicit method and path rules), asks scoping questions, validates the result
against the published schema, and states breadth warnings. It can update an existing policy file,
create a new one, or only present the YAML. Worked examples are in
`generate-sandbox-policy/examples.md`.
