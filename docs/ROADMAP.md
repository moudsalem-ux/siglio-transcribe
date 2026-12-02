# Implementation roadmap

## Milestone 0 — current repository

API scaffold, local adapter, UI, model-free tests, evaluation utilities and deployment examples. No paid service needed to review the code. Real inference and container build remain unverified.

## Milestone 1 — working speech baseline

Install actual dependencies, test short Arabic and English recordings, confirm cleanup and measure CPU/RAM. Verify automatic language detection and test code-switched speech. Pin the resolved runtime dependencies after the real-model smoke test. Validate Docker image and deployment. Acceptance: actual transcripts and segment timestamps from real, consented audio, with reproducible logs containing only non-sensitive measurements.

## Milestone 2 — benchmark and data

Collect and license the starter corpus, write a batch evaluation client, compare multilingual checkpoints on fixed partitions, analyze names/numbers/negation and mixed-language errors. Report uncertainty and limitations. No fine-tuning until the baseline and data rights are established.

## Milestone 3 — customer-hosted pilot

Add scoped identities, TLS, isolated processing workers, resource quotas, async job status, retention controls, operational monitoring and security review. Evaluate CPU/GPU tradeoffs with observed cost per audio hour. Pilot only with customer approval and suitable legal and operational controls.

## Milestone 4 — product options

Explore diarization, configurable redaction, approved audit evidence, domain terminology, optional model adaptation and enterprise deployment packaging. HSM-backed capture/signing is a distinct design track, not a property of transcription itself.

## Commercial hypothesis

Customer-hosted Arabic/English ASR could support contact center QA, internal operational audits and regulated business workflows. Potential licensing: annual customer-hosted subscription, integration services or metered audio processing. Demand, price and unit economics are unvalidated. Avoid claiming production compliance or superior dialect accuracy before evidence exists.
