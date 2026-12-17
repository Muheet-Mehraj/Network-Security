# Network Security · Explainable phishing detection

[![CI and deployment](https://github.com/Muheet-Mehraj/Network-Security/actions/workflows/main.yml/badge.svg?branch=main)](https://github.com/Muheet-Mehraj/Network-Security/actions/workflows/main.yml)
[![Try the Hugging Face Space](https://img.shields.io/badge/Hugging%20Face-Live%20demo-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/spaces/Muheet-Mehraj/network-security)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](requirements.txt)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.14-009688?logo=fastapi&logoColor=white)](phishing/api.py)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](compose.yaml)
[![MLflow](https://img.shields.io/badge/MLflow-2.22.1-0194E2?logo=mlflow&logoColor=white)](phishing/services/engine.py)
[![Phishing F1 on held-out domains](https://img.shields.io/badge/Phishing%20F1-0.865-126554)](#model-evaluation)

**Check a URL without opening it.** A random forest scores the address, and a visual report explains which features raised or lowered the score. A separate domain check helps readers spot familiar brand names embedded in an unrelated hostname.

**[Open the live checker](https://muheet-mehraj-network-security.static.hf.space/index.html)** · [Run locally](#quickstart) · [API](#api-reference) · [Evaluation](#model-evaluation) · [Retraining](#drift-and-retraining) · [Contributing](#development-and-testing)

## Try it in a minute

Paste these addresses into the checker and compare the highlighted domains. The first uses the reserved `.example` suffix.

| Address | Example model score | What to look for |
|---|---:|---|
| `https://login.microsoft.com.security-check.example` | 95.8% | The Microsoft name appears to the left of `security-check.example`. The UI flags a possible impersonation. |
| `https://login.microsoft.com` | 10.4% | The highlighted domain is `microsoft.com`. It matches the built-in list. |

<details>
<summary><strong>View the first result and its SHAP chart</strong></summary>

![Example report showing a 95.8% phishing score, the highlighted example domain, a Microsoft impersonation warning and three signed feature contributions](docs/url-report.png)

</details>

The first address uses HTTPS. That lowered its score by **6.90 percentage points**. The hostname length raised it by **53.16 points** and the hyphen count by **9.27 points**. HTTPS protects the connection, but a phishing site can use it too.

The bars show the three strongest SHAP contributions relative to the model's baseline. They omit the baseline and remaining features, so their sum alone does not equal the score. The brand warning never changes the model output.

> **How to use the score**
>
> The score is uncalibrated. Treat it as a screening signal. The checker ignores paths, query strings, redirects and page content. Two pages on the same host can receive identical scores even if one is malicious. Never rely on a low score to authorize a payment or enter credentials.

## Architecture

| Capability | Public Hugging Face Space | Self-hosted FastAPI |
|---|---|---|
| Inference | JavaScript evaluates the exported forest in your browser | Python loads the production model from MLflow |
| Explanations | Browser computes Shapley values over all 64 feature subsets | SHAP TreeExplainer returns signed contributions |
| Domain and brand checks | Browser UI | Same browser UI when served by FastAPI |
| Prediction history | No prediction request leaves the browser | MongoDB with Compose, SQLite in standalone mode |
| Model updates | New model export on a successful release | Verified labels, shadow predictions and an F1 promotion check |

```mermaid
flowchart TD
    A[Reviewed URL dataset] --> B[Grouped cross-validation]
    B --> C[Selected random forest]
    C --> D[JSON export]
    D --> E[Static browser demo]
    C --> F[MLflow production model]
    F --> G[FastAPI prediction and SHAP]
    G --> H[Numeric prediction events]
    H --> I[Evidently drift check]
    I -->|Threshold reached| J[Check for new verified labels]
    J -->|Reviewed batch available| K[Train staging model]
    K --> L[Shadow traffic]
    L --> M{Higher held-out F1?}
    M -->|Yes| F
    M -->|No| N[Keep current model]
```

The public demo runs independently of the API. Its traffic cannot trigger backend retraining. Promoting a model in a local registry does not update the public Space.

### What the checker reads

[Training and inference](phishing/ml/features.py) use six features after normalizing the hostname and removing a leading `www.`.

| Feature | Meaning |
|---|---|
| `host_length` | Number of characters in the normalized hostname |
| `digits` | Number of numeric characters in the host |
| `hyphens` | Number of hyphens in the host |
| `http` | 1 for HTTP and 0 for HTTPS |
| `userinfo` | Whether the URL authority contains an `@` separator |
| `punycode` | Whether the host contains the `xn--` prefix used for internationalized labels |

The [domain inspector](demo/inspect.js) uses a bundled public suffix list, including private hosting boundaries. It distinguishes IP addresses, reserved examples and estimated domains. Its limited brand list and simple character substitutions can miss impersonations or flag legitimate sites. A domain match cannot prove ownership. Browser and Python URL parsers may also normalize unusual inputs differently.

## Quickstart

Install Git and Docker with the Compose plugin. The repository includes the training sample and evaluation data. Local startup requires no Hugging Face token.

```bash
git clone https://github.com/Muheet-Mehraj/Network-Security.git
cd Network-Security
docker compose up --build
```

The first startup trains and registers a model if no production version exists. Once the API passes its health check, Compose starts the MLflow server.

| Local service | Where to go |
|---|---|
| URL checker | [localhost:7860](http://localhost:7860/) |
| Interactive OpenAPI docs | [localhost:7860/docs](http://localhost:7860/docs) |
| Model and drift status | [localhost:7860/status](http://localhost:7860/status) |
| MLflow experiments and registry | [localhost:5000](http://localhost:5000/) |
| MongoDB | Internal Compose service at `mongo:27017` |

Use `docker compose logs -f api` to inspect startup. Stop with `docker compose down`. The named volumes retain model state and MongoDB events.

**Deployment precautions.** Compose publishes the API on port 7860. Keep it on a trusted network or restrict the port binding to loopback. Add authentication, request limits, TLS and retention policies before exposing it publicly. Keep MLflow and model artifacts restricted to trusted users.

## API reference

| Method | Path | Response |
|---|---|---|
| GET | `/` | Interactive checker |
| GET | `/status` | Production and staging versions, plus available monitoring results |
| POST | `/predict` | Classification, risk, confidence, model version and three contributions |

Send an HTTP or HTTPS URL up to 4,096 characters long to a running local instance.

```bash
curl -sS http://localhost:7860/predict \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://login.microsoft.com.security-check.example"}'
```

Example response, rounded for readability

```json
{
  "phishing": true,
  "confidence": 0.958441,
  "risk": 0.958441,
  "version": "1",
  "reasons": {
    "host_length": 0.531613,
    "hyphens": 0.092669,
    "http": -0.069017
  }
}
```

- **Risk** is the forest's phishing score. Scores at or above 0.5 set `phishing` to `true`.
- **Confidence** is the winning class score, `max(risk, 1 - risk)`. A low-risk prediction can have high confidence.
- **Reasons** are signed contributions in score units. Multiply by 100 for percentage points.
- **Version** identifies the serving MLflow model. A staging model never supplies the response.

Missing fields, unsupported schemes and malformed URLs rejected by the parser return HTTP 422. The UI computes the domain highlights and brand warnings separately. They are absent from the JSON response.

## Model evaluation

Phishing is the positive class. Model selection uses mean F1 across three stratified group folds. Each candidate has 60 trees. The search compares maximum depths of 6 and 12 with random seed 42.

| Benchmark | Selected depth | CV F1 | Test rows | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| URL model used by the checker | 6 | 0.87758 | 5,000 | 0.93559 | 0.80349 | 0.86453 |
| Original 30-feature dataset | 12 | 0.93034 | 2,144 | 0.96062 | 0.95175 | 0.95616 |

**What the URL result means.** The audit contained 1,374 phishing URLs. The model detected 1,104 and missed 270. Real-world precision will vary with the prevalence and types of phishing attempts.

### How the evaluation avoids overlap

1. Start with 20,000 deduplicated URLs in `data/urls.csv.gz`. Group by registrable domain, falling back to the host when necessary.
2. Reserve 20% of groups for the original test split. Reserve 20% of the remaining groups for future promotion decisions. Fit and select models on the training groups only.
3. Early smoke tests exposed collection bias in path structure and dot counts. After removing those signals and normalizing `www.`, retire the original URL test split.
4. Report the revised model on `data/audit.csv.gz`, a separate sample of 5,000 distinct domains outside the entire development sample. The source was deduplicated and shuffled with seed 81. The promotion process excludes these domains.

The audit comes from the same underlying collection and has no temporal holdout. Evaluate recent, independently labeled traffic before relying on these results in another environment.

The [original CSV](legacy/Network_Data/phisingData.csv) contains precomputed page and reputation signals that cannot be recovered from a URL alone. Its benchmark groups identical feature vectors and treats `Result = -1` as phishing. The two rows above measure different tasks and cannot establish which model would perform better on the same traffic.

## Drift and retraining

The [monitor](phishing/services/engine.py) checks incoming data every minute. The following defaults apply to a single API worker.

| Setting | Default | Purpose |
|---|---|---|
| `STATE` | `state/` locally, `/state` in Docker | Registry database, model artifacts and reviewed batch |
| `MONGO_URI` | Unset locally | Selects MongoDB when supplied, otherwise SQLite |
| `WINDOW` | `200` | Minimum number of recent events per production and staging pair |
| `DRIFT` | `0.4` | Fraction of features Evidently must flag to trigger the label check |

**Detection.** The API records numeric features, model versions and scores. The prediction handler does not persist raw URLs. Evidently compares the recent window with the initial training distribution. With six features, at least three must drift to cross the default threshold. Drift alone cannot establish a drop in accuracy.

**Verified labels.** Maintain a cumulative `verified.csv` with columns `URL,label`. Use the source convention of **0 for phishing and 1 for legitimate**. Include both classes, unique URLs and no evaluation domains. Keep this file private and review it before ingestion. The system never treats its own predictions as ground truth.

```bash
docker compose cp verified.csv api:/state/verified.csv
curl -sS http://localhost:7860/status
```

For standalone mode, place the file in `state/verified.csv`. The monitor checks the batch hash when drift is high. It skips the last processed batch. Each new candidate trains on the base training partition plus the supplied cumulative file.

**Shadow and promotion.** MLflow tracks versions under `url-forest-v2` using the `staging` and `production` aliases. The candidate scores the next window alongside production. The monitor reports disagreement and compares both models on the separate promotion partition. A strictly higher phishing F1 promotes the candidate. A tie or worse result retains production. Refresh the promotion data periodically to reduce repeated-selection bias.

## Development and testing

Use Python 3.12 and Node.js. The commands below use a POSIX shell.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest httpx ruff

ruff check .
python -m pytest -q
node tests/test_ui.js
docker compose config -q
```

| Command | Purpose |
|---|---|
| `python -m phishing.ml.training` | Reproduce both benchmark reports |
| `uvicorn phishing.api:app --port 7860` | Run the standalone API with SQLite |
| `python -m scripts.export_demo` | Train the base forest and write `demo/model.json` |
| `python -m http.server 8080 --directory demo` | Serve the exported browser demo at [localhost:8080](http://localhost:8080/) |
| `k6 run tests/load/load.js` | Run three virtual users for 30 seconds against the local API |

The [Python suite](tests/) checks input validation, split isolation, drift, API responses, shadow scoring and promotion logic. The [JavaScript suite](tests/test_ui.js) covers domain boundaries, private suffixes, misleading brand references and IP addresses.

**Latency.** A local loopback measurement with SQLite and one persistent HTTPX connection recorded **7.50 ms median** and **9.34 ms p95** over 100 sequential requests after one warmup. This was a single-client measurement. Run the separate k6 test on an isolated instance because synthetic traffic affects drift.

## CI and deployment

The [GitHub Actions workflow](.github/workflows/main.yml) runs on pushes and pull requests. It checks JavaScript behavior, Ruff, pytest, Compose configuration, the Docker build and browser model export. A failed test job blocks both publishing jobs.

After a successful push to `main`, two jobs run independently.

- **Container release** publishes `ghcr.io/muheet-mehraj/network-security` with the commit SHA and `latest` tags. Use the SHA to pin a specific build.
- **Static demo** uses [publish.py](scripts/publish.py) to upload the browser assets and exported model to the [Hugging Face Space](https://huggingface.co/spaces/Muheet-Mehraj/network-security). Fork maintainers need an Actions secret named `HF_TOKEN` with write access to the token owner's `network-security` Space. Never commit the token.

## Repository guide

Run commands from the repository root. The active Python package is [phishing/](phishing/). Shared paths and runtime defaults live in [config.py](phishing/config.py).

```text
.
├── phishing/
│   ├── api.py                 FastAPI routes and monitoring schedule
│   ├── config.py              Resource paths and environment settings
│   ├── ml/
│   │   ├── features.py        URL parsing and feature extraction
│   │   ├── datasets.py        Validation, sampling and grouped splits
│   │   └── training.py        Model selection and benchmark reports
│   └── services/
│       ├── engine.py          Inference, MLflow and promotion decisions
│       ├── events.py          SQLite and MongoDB event storage
│       └── monitoring.py      Evidently drift calculation
├── data/                      Development and audit samples
├── demo/                      Shared UI and browser inference
├── scripts/                   Model export and Space publication
├── tests/                     Python and JavaScript regression suites
│   └── load/                  k6 scenarios
├── docs/                      Report screenshots
├── legacy/                    Earlier batch pipeline and benchmark CSV
├── .github/workflows/         CI and release jobs
├── Dockerfile                 API image
└── compose.yaml               Local service stack
```

The [legacy pipeline](legacy/) preserves the original directory layout for reference. Its CSV is used only by the historical benchmark. The current API, browser export and container do not import the legacy code.

## Data and attribution

The URL samples are derived from [PhiUSIIL Phishing URL (Website)](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) by Arvind Prasad and Shalini Chandra, distributed through the UCI Machine Learning Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The samples retain URL and label columns, remove duplicate URLs and use the sampling rules described above. Treat all dataset URLs as potentially unsafe.

The browser bundles [tldts](https://github.com/remusao/tldts) 7.6.9 under its [MIT license](demo/tldts-LICENSE.txt). These licenses apply to the respective data and dependency.
