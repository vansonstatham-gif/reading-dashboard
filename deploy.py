"""上传本地文件到 GitHub（用 gh api，绕过 git push 直连失败的问题）。

用法：
    python deploy.py                  # 上传 index.html（默认）
    python deploy.py build.py         # 上传指定文件
    python deploy.py build.py deploy.py   # 上传多个文件
"""
import base64
import json
import os
import subprocess
import sys

REPO = "vansonstatham-gif/reading-dashboard"
HERE = os.path.dirname(os.path.abspath(__file__))


def gh(*args):
    r = subprocess.run(
        ["gh", "api"] + list(args),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if r.returncode != 0:
        raise RuntimeError(f"gh api 失败: {r.stderr[-400:]}")
    return r.stdout


def upload(path):
    endpoint = f"repos/{REPO}/contents/{path}"
    with open(os.path.join(HERE, path), "rb") as f:
        content = base64.b64encode(f.read()).decode()
    sha = None
    try:
        sha = json.loads(gh(endpoint)).get("sha")
    except Exception:
        pass
    args = [
        endpoint, "-X", "PUT",
        "-f", f"message=update {path}", "-f", f"content={content}",
    ]
    if sha:
        args += ["-f", f"sha={sha}"]
    return json.loads(gh(*args)).get("content", {}).get("html_url", "")


def main():
    paths = sys.argv[1:] or ["index.html"]
    for p in paths:
        url = upload(p)
        print(f"OK: {p} -> {url}")


if __name__ == "__main__":
    main()
