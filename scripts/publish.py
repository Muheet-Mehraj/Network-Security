import os

from huggingface_hub import HfApi

if __name__ == "__main__":
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Configure HF_TOKEN in Actions secrets")
    api = HfApi(token=token)
    repo = api.whoami()["name"] + "/network-security"
    api.create_repo(repo, repo_type="space", space_sdk="static", exist_ok=True)
    api.upload_folder(
        repo_id=repo,
        repo_type="space",
        folder_path="demo",
        allow_patterns=[
            "index.html",
            "README.md",
            "score.js",
            "inspect.js",
            "tldts.js",
            "tldts-LICENSE.txt",
            "model.json",
        ],
    )
    print(f"https://huggingface.co/spaces/{repo}")
