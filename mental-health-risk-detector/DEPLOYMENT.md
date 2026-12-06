# 🌍 Publishing MindScan (free, step by step)

You will end up with three public links:

| What | Where | Why |
|---|---|---|
| 🤗 The model (440 MB) | Hugging Face Hub | GitHub doesn't allow files over 100 MB |
| 💻 The code | GitHub | Your portfolio |
| ▶ The live website | Streamlit Community Cloud | Anyone can use it, free |

Allow about 45 minutes the first time. You need Python and Git installed on your computer.

---

## Step 1: Put the model on Hugging Face (about 10 minutes)

1. Sign up at **https://huggingface.co/join** (free).
2. Go to **Settings → Access Tokens → Create new token**, choose **Write**, and copy the token (it starts with `hf_`).
3. Unzip this project, then copy your old `mental_health_bert` folder into it, so you have
   `mental-health-risk-detector/mental_health_bert/model.safetensors`.
4. Open a terminal in the project folder and run:

   ```bash
   pip install huggingface_hub
   hf auth login                 # paste your hf_ token when it asks
   python scripts/upload_model_to_hf.py --repo YOUR_HF_USERNAME/mindscan-bert-dreaddit
   ```

5. Open `https://huggingface.co/YOUR_HF_USERNAME/mindscan-bert-dreaddit` and check that `model.safetensors` is there.
   The model card (README) is uploaded too.

> Keep the model repo **public**. That is simplest, and the model contains no personal data. If you make it private,
> also add `HF_TOKEN` in Step 3.

## Step 2: Put the code on GitHub (about 10 minutes)

1. Sign in at **https://github.com** and click **New repository**.
   Name it `mental-health-risk-detector`, set it to **Public**, and **don't** add a README (you already have one).
2. In the project folder, run:

   ```bash
   git init
   git add .
   git status          # check: mental_health_bert/ must NOT be listed (.gitignore blocks it)
   git commit -m "MindScan: explainable stress detection with BERT + LIME"
   git branch -M main
   git remote add origin https://github.com/YOUR_GITHUB_USERNAME/mental-health-risk-detector.git
   git push -u origin main
   ```

3. On GitHub, open the **Actions** tab. The CI run should turn green ✅ within a minute.

## Step 3: Launch the website on Streamlit Community Cloud (about 10 minutes)

1. Go to **https://share.streamlit.io** and **Continue with GitHub**.
2. Click **Create app → Deploy a public app from GitHub**.
3. Fill in:
   - **Repository:** `YOUR_GITHUB_USERNAME/mental-health-risk-detector`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** choose something short, such as `mindscan-yourname`
4. Click **Advanced settings**:
   - **Python version:** 3.12
   - **Secrets:** paste
     ```toml
     MODEL_ID = "YOUR_HF_USERNAME/mindscan-bert-dreaddit"
     ```
5. Click **Deploy**. The first build installs PyTorch and takes about 5 to 10 minutes. The first visit then downloads
   the model (about 30 seconds). After that it's fast.

🎉 Your app is live at `https://mindscan-yourname.streamlit.app`.

## Step 4: Polish the GitHub page (about 10 minutes)

1. In `README.md`, replace every `YOUR-APP`, `YOUR_HF_USERNAME` and `YOUR_GITHUB_USERNAME`, and add your team's names.
   Commit and push. Streamlit redeploys automatically on every push.
2. On the GitHub repo page, click ⚙️ next to **About**, paste the live app URL as the **Website**, and add topics:
   `machine-learning`, `nlp`, `bert`, `explainable-ai`, `streamlit`, `mental-health`.
3. **Pin** the repo on your GitHub profile (Profile → Customize your pins).
4. Put the live link on your CV and LinkedIn. A short screen recording (GIF) of the app in the README helps a lot.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "The model could not be loaded" | Check the `MODEL_ID` secret matches your Hugging Face repo exactly (Manage app → Settings → Secrets). |
| App crashes with "over resource limits" | Reboot it from **Manage app**. The free tier has about 2.7 GB of memory, which is enough for one BERT model. Don't load extra models. |
| App "is asleep" | Free apps sleep after 12 hours with no visitors. Click "Yes, get this app back up" (about 1 minute). |
| `git push` rejects a large file | You committed the model. Run `git rm -r --cached mental_health_bert` and commit again. |
| Build fails installing torch | In Advanced settings, choose Python 3.12, then reboot the app. |

## Backup option: Hugging Face Spaces

If Streamlit Cloud is too slow, use **https://huggingface.co/new-space**. Choose **Docker → Streamlit template**, then
upload `app.py`, `mh/`, `assets/`, `.streamlit/config.toml` and `requirements.txt`. Add `MODEL_ID` under
**Settings → Variables and secrets**. Spaces gives 16 GB of RAM on the free CPU tier.

## Keeping helplines up to date

Helpline numbers in `mh/safety.py` were checked against [findahelpline.com](https://findahelpline.com) in
December 2026. Re-check them before you share the app widely.
