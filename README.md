---
title: Network Security
sdk: docker
app_port: 7860
---

# Network Security · URL phishing detection

Paste an HTTP(S) URL into the web UI or POST it to FastAPI. The service parses six lexical features locally, scores them with a random forest and returns three signed TreeSHAP contributions to the phishing score. It never opens the URL. Confidence is the winning class score and is uncalibrated. A low score cannot establish that a site is safe.

## Try it

Run `docker compose up --build` and allow time for initial training. Open [the UI](http://localhost:7860), [API docs](http://localhost:7860/docs), [monitor](http://localhost:7860/status) or [MLflow](http://localhost:5000). MongoDB stays internal. Only give trusted users access to MLflow and its artifacts.

```sh
curl -s http://localhost:7860/predict -H 'Content-Type: application/json' -d '{"url":"https://example.org/"}'
```

For standalone development use Python 3.12 in a fresh virtual environment.

```sh
python -m pip install -r requirements.txt pytest httpx ruff
ruff check .
python -m pytest -q
python train.py
uvicorn app:app --port 7860
```

Single worker only. Without MONGO_URI, prediction events use SQLite under STATE (default state/). Events retain numeric features, versions and scores. No raw input URLs are stored by the prediction handler. Protect the databases, set retention limits before sustained use and avoid submitting sensitive links. Local loopback with SQLite, one HTTPX connection and 100 sequential example.org predictions after one warmup measured 7.50 ms median and 9.34 ms p95. This measures a single client. Run `k6 run load.js` against an isolated local instance since synthetic traffic affects drift.

## Evaluation

Phishing is the positive class. Seed 42, group shuffle split, 20% of groups for final testing, 20% of remaining groups for promotion. Select depth 6 or 12 with mean three-fold stratified group CV F1 on training only. The URL forest selected depth 6 and the original benchmark selected depth 12. Each uses 60 trees. After an initial evaluation exposed collection bias in smoke tests, we removed path and dot-count signals and normalized www. The first URL test split was retired. The reported URL test uses audit.csv.gz, a fresh sample of 5,000 domains outside the entire development sample, drawn without domain replacement after shuffling the deduplicated UCI source with seed 81.

| Dataset | Group | CV F1 | Test rows | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|
| URL service | Registrable domain or host | .87758 | 5000 | .93559 | .80349 | .86453 |
| Original 30 features | Identical feature vectors | .93034 | 2144 | .96062 | .95175 | .95616 |

These are different datasets. The original CSV lacks URLs and includes page and reputation signals. Its Result value -1 indicates phishing. Its benchmark cannot establish live performance. Even the URL benchmark can reflect collection artifacts such as HTTPS frequency. It has no temporal holdout. Evaluate fresh verified traffic before relying on these scores.

From the same source as audit.csv.gz, urls.csv.gz contains a seeded sample of 20,000 deduplicated URL and label pairs from [PhiUSIIL Phishing URL Dataset](https://doi.org/10.24432/C5M002), Prasad & Chandra, UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Treat URLs as unsafe data. To regenerate, download the UCI zip and run `python -c 'import train; train.sample("source.zip")'`. Legacy batch scripts in Networksecurity and main.py belong to the earlier AWS pipeline and are outside this runtime and test suite.

## Retraining

Every minute Evidently compares the latest WINDOW predictions (default 200) with the initial training distribution. At least DRIFT (default 0.4) of columns must drift. Drift alone supplies no labels. Maintain a cumulative reviewed CSV with headers URL,label and both classes (0 phishing, 1 legitimate). Exclude evaluation domains. For Compose supply it with `docker compose cp verified.csv api:/state/verified.csv`. Standalone uses state/verified.csv.

Each changed batch trains a candidate on the base training partition plus reviewed records. MLflow assigns the staging alias. The next window records both scores while production alone answers requests. The monitor reports disagreement and promotes only on strictly higher phishing F1 on the promotion partition. Refresh that partition periodically to limit selection bias. The final test partition stays outside the loop.

## Publishing

GitHub Actions runs Ruff, pytest and Docker build on pushes and pull requests. Passing main pushes publish GHCR tags latest and the commit SHA. Add a Hugging Face write token as the GitHub Actions secret HF_TOKEN. The release job creates or updates the token owner's network-security static Space. The demo runs the exported forest and Shapley calculations in the browser. Browser URL normalization can differ from Python for unusual inputs. The API, logging and retraining run separately through Docker Compose. Reserve that name for this project. Space storage is ephemeral, so logs, registry and reviewed labels can disappear on restart.

## Reading the [live demo](https://muheet-mehraj-network-security.static.hf.space/index.html)

The highlighted portion uses the bundled tldts 7.6.9 public suffix list, including private hosting boundaries. Reserved examples and estimated domains are labeled separately. This check cannot establish ownership. A small list of brands, known domains and simple character substitutions provides independent warnings. A warning can be wrong and the absence of one is no guarantee.

The meter shows phishing score even when the predicted class is lower risk. Contributions use percentage points relative to the model baseline. Each chart scales to its largest displayed contribution with a minimum range of ±10 points. The UI shows only the three strongest influences. Run `node test_ui.js` for domain and brand regression checks.
