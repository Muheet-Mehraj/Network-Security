import os

from huggingface_hub import HfApi

if __name__ == "__main__":
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Configure HF_TOKEN in Actions secrets")
    api = HfApi(token=token)
    repo = api.whoami()["name"] + "/network-security"
    api.create_repo(repo, repo_type="space", space_sdk="docker", exist_ok=True)
    api.upload_folder(
        repo_id=repo,
        repo_type="space",
        folder_path=".",
        allow_patterns=[
            "README.md",
            "Dockerfile",
            "requirements.txt",
            "index.html",
            "train.py",
            "engine.py",
            "app.py",
            "urls.csv.gz",
            "audit.csv.gz",
        ],
    )
    print(f"https://huggingface.co/spaces/{repo}")
