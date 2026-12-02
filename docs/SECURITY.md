# Security and privacy boundaries

## Current design

- A shared API key is required before multipart upload parsing; the service refuses requests when a key is not configured.
- An early Content-Length limit and a separate file-size limit reduce oversized uploads. Extension filtering is only a preliminary check; the real backend attempts to decode audio.
- A server-generated temporary directory and fixed filename prevent using the supplied filename as a filesystem path. Normal completion and handled exceptions remove the copied file. Multipart parsing may spool input to OS temporary storage; forced termination can leave residual files.
- Audio is processed on the API host by Faster-Whisper. First-use model acquisition can contact a model repository; it is not a transcription API call. No outbound egress restriction is enforced by this code.
- No transcript database is present. The application logs exception types rather than audio, transcript or exception details. HTTP access logging is disabled in the supplied startup instructions.

## Threats and missing production controls

A shared secret is not individual identity or tenant authorization. Add TLS, per-client scoped credentials, rotation, network access control, rate limits, request body enforcement at the reverse proxy, worker process isolation, concurrency and memory/CPU limits, dependency auditing, monitored storage cleanup, encrypted disks, deletion policy, and operational incident response before any public or sensitive deployment. The audio decoder can allocate resources before post-decode limits take effect. Use sandboxed decoding and hard execution deadlines in production. The prototype is synchronous and can be blocked by expensive requests.

The server necessarily sees plaintext audio and transcripts during inference. This is customer-hosted / vendor-blind architecture only if deployment, egress and support access are controlled; it is not cryptographic zero knowledge or end-to-end encryption from client to model. No HSM, audit-signing mechanism, diarization or compliance certification is implemented. A later evidence workflow should preserve hashes, signing key provenance, retention policy and authorized access independently of AI transcription accuracy.

Do not upload real bank, health, employee or customer recordings to the development service. Use synthetic or explicitly consented test data. Model training rights and retention obligations require separate review.
