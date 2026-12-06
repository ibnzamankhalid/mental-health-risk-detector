<div align="center">

# 🧠 MindScan

### Explainable stress detection in text with BERT + LIME

[![Live demo](https://img.shields.io/badge/Live%20demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://YOUR-APP.streamlit.app)
[![Model on Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Model-Hugging%20Face-yellow)](https://huggingface.co/YOUR_HF_USERNAME/mindscan-bert-dreaddit)
[![CI](https://github.com/YOUR_GITHUB_USERNAME/mental-health-risk-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_GITHUB_USERNAME/mental-health-risk-detector/actions)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**[▶ Try the live app](https://YOUR-APP.streamlit.app)**

</div>

> ⚠️ **Not a medical tool.** MindScan is a student research project. It detects language patterns
> associated with *stress* in Reddit posts and can be wrong. It cannot diagnose anyone.
> If you are struggling, please contact a helpline: **999** (Bangladesh emergency),
> **Kaan Pete Roi +880 9612-119911**, or find one near you at [findahelpline.com](https://findahelpline.com).

---

## ✨ What it does

| | Feature |
|---|---|
| 🔍 | **Analyze any text.** A fine-tuned BERT model gives a stress probability with an adjustable decision threshold. |
| 🧩 | **Sentence-by-sentence scores.** See which part of a longer text carries the signal. |
| 🖍️ | **Explainable AI.** LIME highlights each word in red (toward stress) or blue (away from stress). |
| 💙 | **Crisis support.** Crisis language or a very high stress score (≥ 90%) instantly shows tap-to-call helplines (Bangladesh first, country selector for others), whatever the model says. |
| 💬 | **Smart check-in.** Share a post (typed or spoken) and MindScan asks five follow-up questions built from your own words and topics: it quotes your most stressed sentence, asks how heavy, how long, how much control and support you have. The final stress level blends your post (35%) and your answers (65%), with a per-dimension chart and personal insights. |
| 📄 | **Professional PDF report.** A two-page navy and gold report with a score gauge, highlighted words, sentence scores, coach tips and local helplines. |
| 📔 | **Mood journal.** Daily entries with mood + automatic stress score, daily/weekly/monthly trend charts, streaks, CSV backup and restore. Entries never leave the browser session. |
| 🧘 | **Wellbeing coach.** A private, rule-based coach that suggests box breathing (animated), 5-4-3-2-1 grounding, mindfulness, sleep and study-stress techniques, and answers in a chat. |
| 🎙️ | **Voice input.** Record instead of typing. Speech is transcribed by Whisper (tiny, English) inside the app and analysed. |
| 📂 | **Batch mode.** Upload a CSV, score every row, and download the results. |
| 📊 | **Live model dashboard.** Real test-set metrics, a confusion matrix, ROC, the precision/recall trade-off, calibration and per-community accuracy, all updating as you move the threshold. |
| 🔒 | **Privacy by design.** Text is processed in memory and never stored. |

## 📸 Screenshots

![home](docs/screenshots/home.png)

| Analysis + explanation | Model performance dashboard |
|---|---|
| ![analysis](docs/screenshots/analysis.png) | ![performance](docs/screenshots/performance.png) |

| Smart check-in | |
|---|---|
| ![check-in](docs/screenshots/checkin.png) | |

| Mood journal | Wellbeing coach |
|---|---|
| ![journal](docs/screenshots/journal.png) | ![coach](docs/screenshots/coach.png) |

![how it works](docs/screenshots/about.png)

## 📈 Results

Evaluated on the **official Dreaddit test split** (715 posts never seen during training), at threshold 0.5:

| Model | Accuracy | F1 |
|---|---|---|
| Decision Tree | 0.659 | 0.654 |
| KNN | 0.721 | 0.728 |
| SVM | 0.748 | 0.754 |
| Logistic Regression | 0.754 | 0.763 |
| Random Forest | 0.769 | 0.777 |
| **BERT (MindScan)** | **0.779** | **0.801** |

BERT also reaches **ROC-AUC 0.880**, precision 0.749 and recall 0.859. The baselines use engineered LIWC
and syntax features (see the project report). Reproduce the BERT numbers with `scripts/evaluate.py`.

## 🏗️ How it works

```
text ──► BERT tokenizer (≤128 tokens) ──► fine-tuned bert-base-uncased ──► P(stress)
  │                                                                   │
  ├──► crisis-language rules ──► support resources                    ├──► LIME ──► word highlights
  └──► sentence splitter ──────► per-sentence scores                  └──► report (.txt)
```

```
├── app.py                  # Streamlit UI
├── mh/
│   ├── model.py            # loads the model from a local folder or the Hugging Face Hub
│   ├── explain.py          # LIME and HTML word highlighting
│   ├── safety.py           # crisis-language detection and helplines
│   ├── metrics.py          # metrics, ROC/PR and calibration (pure numpy)
│   └── report.py           # downloadable report
├── assets/                 # test-set predictions and metrics (no post text)
├── scripts/
│   ├── evaluate.py         # re-run the evaluation
│   └── upload_model_to_hf.py
├── tests/                  # pytest unit tests (run in GitHub Actions)
└── MODEL_CARD.md
```

## 🚀 Run it locally

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/mental-health-risk-detector.git
cd mental-health-risk-detector
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Then either put your `mental_health_bert/` folder in the project root, **or** create
`.streamlit/secrets.toml` with `MODEL_ID = "YOUR_HF_USERNAME/mindscan-bert-dreaddit"`. Then run:

```bash
streamlit run app.py
```

Run the tests with `pip install pytest && pytest`.

## 🌍 Deploy

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for step-by-step instructions (Hugging Face + Streamlit Community Cloud, both free).

## 📚 Data & ethics

- **Dataset:** [Dreaddit](https://aclanthology.org/D19-6213/) (Turcan & McKeown, 2019), 3,553 Reddit segments from
  10 communities, crowd-labelled for stress. The raw data is not redistributed here.
- **Limitations:** the labels mean stress, not diagnosis. The model is English-only and trained on Reddit, and it
  performs worst on r/relationships. Labels can carry bias.
- **Do not** use this to monitor or make decisions about people.

## 🗺️ Roadmap

- [ ] Mood journal with trends over time (stored only in the user's browser)
- [ ] Bangla support with a multilingual model (e.g. XLM-R or BanglaBERT)
- [ ] Compare against DistilRoBERTa and a quantized model for faster CPU inference
- [ ] REST API (FastAPI) and a Docker image
- [ ] SHAP or Integrated Gradients explanations next to LIME

## 👤 Author

Designed, engineered and deployed by **Khalid Ibn Zaman**. The project began as a CSE 445 Machine Learning course project at North South University.

## 📄 License

MIT. See [LICENSE](LICENSE).
