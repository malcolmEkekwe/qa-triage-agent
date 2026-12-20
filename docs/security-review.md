# Security and human review

## Trust boundaries

Artifact content, tool commands and model output are untrusted. The provider can request only existing case-scoped evidence IDs. Every case is bounded in size and the agent has a four-call budget. Trace extraction reads only root trace event streams from ZIP without extracting files or sending request headers/bodies. Image intake reads PNG dimensions and SHA-256; the original screenshots remain local reference evidence.

Redaction covers common named credentials, bearer values and key patterns before model-visible input; known instruction-injection patterns trigger escalation. These are defense-in-depth controls rather than a guarantee that arbitrary production content contains no private information. Use reviewed, controlled test data, especially for remote execution.

No provider or agent path can execute shell commands, apply code changes, post a ticket, approve a merge, or close an incident. The OpenAI adapter uses a fixed HTTPS endpoint, explicit opt-in, a bounded response and timeout, and obtains the key from the local environment. Responses specify `store: false`. Model access may be billable.

## Human attestation

A docket is a proposed classification, supporting excerpts and a bounded recommendation. Its digest covers its canonical JSON content and its evidence digest identifies the sanitized case. To record a human review, provide the previously retained digest, a reviewer identifier, a decision and a note. A changed digest is rejected; escalated cases cannot be approved as drafts. The receipt is a local attestation, not a cryptographic signature or identity-authentication mechanism.

The local CLI uses exclusive file creation to preserve previously saved review artifacts. A review receipt does not grant the agent new capabilities or change external systems.
