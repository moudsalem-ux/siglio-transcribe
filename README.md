# Siglio Transcribe

**Private-by-design speech-to-text infrastructure for Arabic and English.**

`v0.1.0` · Early-stage proof of concept · Self-hosted API

Siglio Transcribe explores customer-hosted speech recognition for regulated businesses, contact centers and internal operational workflows. The initial research focus is Egyptian Arabic, English and Arabic–English code-switching. Audio processing is designed to happen on the customer's infrastructure rather than through a third-party transcription API.

> **Project status:** functional API scaffold with a real Faster-Whisper adapter. The API and evaluation logic passed 17 local automated tests using a deterministic test double. Real-model inference, Arabic dialect accuracy, Docker build, production security and regulatory compliance have not yet been validated. This is not a certified compliance product or a zero-knowledge cryptographic system.

## What is implemented

| Capability | Status |
|---|---|
| REST API and interactive OpenAPI documentation | Implemented; API tested |
| Browser-based upload and transcript viewer | Implemented; page smoke-tested |
| API-key authorization | Implemented; tested |
| Upload size/type checks and safe temporary filenames | Implemented; tested |
| Temporary audio cleanup after success and failure | Implemented; tested |
| Local Faster-Whisper adapter, timestamps and language detection | Code implemented; real model not yet exercised |
| Arabic and English language hints | API tested with test double |
| WER/CER evaluation and optional Arabic normalization | Implemented; tested |
| Docker Compose and GitHub Actions | Configuration supplied; not run here |
| Dialect and code-switching quality benchmarks | Planned |
| Tenant isolation, audit evidence, customer-held keys and HSM integration | Planned / separate security design |
| Speaker diarization, streaming and asynchronous batch processing | Planned |

## Architecture

```mermaid
flowchart LR
    A[Browser or API client] --> B[FastAPI / API key]
    B --> C[Bounded upload]
    C --> D[Temporary audio file]
    D --> E[Faster-Whisper / local model]
    E --> F[Text and timestamps]
    F --> A
    D --> G[Cleanup on success or failure]
    H[Consented benchmark corpus] --> I[WER and CER evaluation]
    F -. Offline evaluation only .-> I
```

The application intentionally does not persist transcripts or audio after a request. Temporary files, OS memory, browser caches, reverse proxies and infrastructure logs have their own security boundaries; see [security notes](docs/SECURITY.md).

## Quick start — laptop (Python 3.12 recommended)

1. Install [Python](https://www.python.org/downloads/) and extract or clone the repository.
2. Open a terminal in the repository directory.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SIGLIO_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
echo "$SIGLIO_API_KEY"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

**Windows PowerShell:**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SIGLIO_API_KEY = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
$env:SIGLIO_API_KEY
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

3. Open <http://127.0.0.1:8000> for the upload interface. Enter the generated key and upload a short, consented recording. API docs: <http://127.0.0.1:8000/docs>.
4. The first transcription loads/downloads the multilingual `small` model. Model download requires internet; subsequent inference can use cached weights. No paid transcription API key is required. For restricted environments, pre-stage model weights and set `SIGLIO_OFFLINE=1` with a local model path or cached model.

Start with 10–30 seconds of speech. CPU performance and memory usage depend on hardware. A smaller `base` model is an option for initial testing; `medium` or `large-v3` should be evaluated for accuracy rather than assumed better for Egyptian Arabic. Do not use a `.en` checkpoint for Arabic.

## API example

In a second terminal, set the same API key (do not commit it).

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/v1/transcribe \
  -H "X-API-Key: $SIGLIO_API_KEY" \
  -F "file=@sample.wav" -F "language=auto"
```

On Windows use `curl.exe` instead of `curl`, with `$env:SIGLIO_API_KEY` and a single line.

Example response shape (illustrative, not measured output):

```json
{
  "text": "ممكن تبعتلي التقرير بكرة",
  "language": "ar",
  "language_probability": 0.92,
  "duration_seconds": 3.4,
  "segments": [{"start": 0.0, "end": 3.4, "text": "ممكن تبعتلي التقرير بكرة"}],
  "model": "small"
}
```

Language probability estimates the language, not transcript accuracy. `auto` detects a dominant language; robust per-segment code-switching is a research objective, not an implemented guarantee.

| Environment variable | Default | Purpose |
|---|---|---|
| `SIGLIO_API_KEY` | empty (transcription disabled) | Shared prototype secret |
| `SIGLIO_MODEL` | small | Multilingual Whisper checkpoint or local path |
| `SIGLIO_DEVICE` | cpu | CPU or compatible CUDA device |
| `SIGLIO_COMPUTE_TYPE` | int8 | CPU-friendly quantization |
| `SIGLIO_MAX_UPLOAD_BYTES` | 26214400 | 25 MiB file limit |
| `SIGLIO_MAX_AUDIO_SECONDS` | 900 | 15 minute decoded duration limit |
| `SIGLIO_OFFLINE` | 0 | Set 1 to require local/cached model weights |

## Docker (optional)

Copy `.env.example` to `.env`, generate a strong `SIGLIO_API_KEY`, and run:

```bash
docker compose up --build
```

The container is bound to localhost by default. Model weights are cached in a named volume. Docker installation and build have not been tested in the authoring environment. Do not expose this development service to the public internet without the hardening described in the security notes.

## Run tests without downloading model weights

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m app.evaluate examples/evaluation.jsonl --arabic-light
```

The included synthetic text-pair example verifies evaluation arithmetic; it is **not** a model benchmark. API tests use a test double, including simulated decoder and model failures. GitHub Actions is configured to run these tests on push and pull request.

## Research plan: Egyptian Arabic and code-switching

1. Collect consented recordings and human-reviewed reference transcripts under documented usage and training rights. Use fictional customer details initially.
2. Evaluate small, medium and large-v3 on the same held-out conversations. Separate speakers across development and test sets.
3. Report WER, CER, latency, real-time factor and Arabic/English subset results. Keep both lightly normalized and less-normalized scores.
4. Analyze errors in names, numbers, negation, Egyptian colloquialisms and code-switched words before deciding whether to fine-tune.
5. Consider fine-tuning only after confirming data rights, establishing a baseline and collecting enough labeled examples.

See [evaluation protocol](docs/EVALUATION.md) and [roadmap](docs/ROADMAP.md).

## Repository layout

```text
app/                   FastAPI, schemas, speech adapter, UI, evaluator
examples/              Synthetic evaluation input
tests/                API and metric tests
docs/                 Architecture, security, research, roadmap
.github/workflows/    CI configuration
Dockerfile            CPU container recipe
compose.yaml          Local container orchestration
requirements*.txt     Runtime and test dependencies
```

## Acknowledgments and licensing

Built on [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper), [OpenAI Whisper](https://github.com/openai/whisper), [FastAPI](https://fastapi.tiangolo.com/) and related open-source libraries. See [third-party notes](THIRD_PARTY_NOTICES.md). No third-party code or model weights are bundled in this repository. No license for Siglio's original project code has been selected yet; the repository owner must decide on publication terms. This prototype was prepared with AI-assisted development and requires human review before real customer use.
