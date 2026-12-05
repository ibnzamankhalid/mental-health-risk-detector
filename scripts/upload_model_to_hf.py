"""Upload the fine-tuned model folder to the Hugging Face Hub (one-time step).

1. Create a free account at https://huggingface.co and an access token with
   "Write" permission (Settings -> Access Tokens).
2. Run:
       pip install huggingface_hub
       hf auth login            # paste the token
       python scripts/upload_model_to_hf.py --repo YOUR_HF_USERNAME/mindscan-bert-dreaddit
"""

from __future__ import annotations

import argparse
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="e.g. aurko/mindscan-bert-dreaddit")
    ap.add_argument("--folder", default=str(ROOT / "mental_health_bert"))
    ap.add_argument("--private", action="store_true", help="make the model repo private (then set HF_TOKEN in app secrets)")
    args = ap.parse_args()

    folder = Path(args.folder)
    if not (folder / "config.json").exists():
        raise SystemExit(f"No model found in {folder}. Copy your mental_health_bert folder there first.")

    api = HfApi()
    api.create_repo(args.repo, repo_type="model", private=args.private, exist_ok=True)
    card = ROOT / "MODEL_CARD.md"
    if card.exists():
        api.upload_file(path_or_fileobj=str(card), path_in_repo="README.md", repo_id=args.repo)
    api.upload_folder(folder_path=str(folder), repo_id=args.repo, repo_type="model",
                      commit_message="Upload fine-tuned BERT (Dreaddit)")
    print(f"Done! https://huggingface.co/{args.repo}")
    print(f'Now set MODEL_ID = "{args.repo}" in your Streamlit secrets.')


if __name__ == "__main__":
    main()
