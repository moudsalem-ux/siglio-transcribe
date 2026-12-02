# Evaluation protocol

## Proposed starter dataset

Collect approximately 120 consented, human-transcribed conversations as an exploratory corpus, not a claim of adequate training volume. Suggested stratification: 40 Egyptian Arabic, 40 English, 40 mixed Arabic/English; include different speakers, genders, noise conditions, devices and speaking speeds. This is a proposed design, not acquired data. Keep train/development/test speaker groups separate. For baseline-only work, use a development set for configuration and a frozen test set for results. No actual audio or personal information is included in this repository.

Store a private manifest with random recording IDs, language category, recording conditions, duration, consent/license status, transcript reviewer and partition; do not expose identity or private audio on GitHub. Obtain permission for both transcription and any planned model adaptation or dataset redistribution. Human review is needed even if an AI creates a draft reference. For Egyptian Arabic use a documented orthography policy; report both raw-ish and normalized metrics.

## Metrics

WER = (substitutions + deletions + insertions) / number of reference words.

CER = character-level edit distance / number of reference characters.

The included evaluator aggregates errors over the corpus. It case-folds, removes punctuation by replacing it with spaces, and normalizes whitespace. Optional `--arabic-light` additionally removes common Arabic diacritics and tatweel and normalizes selected alef/ya variants. CER includes normalized spaces. These decisions can change reported scores; always report settings and separate results for Arabic, English and mixed speech. Empty reference denominators return null. WER can exceed 100%.

Real-time factor = inference wall-clock seconds / audio duration in seconds. Record model, device, compute type, model revision, language hint, warm/cold run, duration and environment. Report median and p95 latency separately for short and long clips. Language probability is not a correctness metric.

## Evaluation inputs

JSONL lines with `reference` and `hypothesis` strings. Keep actual datasets private. `examples/evaluation.jsonl` is invented text for a metric smoke test only; its WER/CER are not ASR performance numbers.

Use the real API to transcribe a short recording first; then build a batch benchmark harness to populate hypotheses and metadata. Never publish a model accuracy number until held-out audio has actually been processed.
