# debug-inference

Vendored unmodified from [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) `v0.1.9` under the Apache License 2.0; provenance and update steps are in [`third_party/openshell/`](../third_party/openshell/README.md). Edit it only by re-vendoring from upstream.

Debugs model inference from a sandbox as ordinary provider-authorized traffic: gateway topology,
the provider profile's endpoint and binary grants, provider attachment and readiness, the client's
native base URL and model, and credential errors such as `credential_endpoint_mismatch`. Includes
a checklist for host-local servers (Ollama, LM Studio, vLLM, SGLang, TRT-LLM, NIM) reached through
`host.openshell.internal`.
