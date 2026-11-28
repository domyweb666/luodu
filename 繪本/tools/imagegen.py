"""共用產圖模組：每本書的 ai/gen.py 都透過這裡產圖。

兩種產圖方式（在 .env 設 IMAGE_BACKEND 選，不設就自動判斷）：
  openai  用 OpenAI 圖片 API，要自己的 OPENAI_API_KEY，照張數計費。
  codex   用 Codex CLI，走 ChatGPT 帳號登入的額度，不另外計費。
自動判斷：有 OPENAI_API_KEY 就用 openai，沒有就用 codex。

.env 放在專案最上層（和 tools/ 同一層），格式見 .env.example。
只用 Python 內建套件，不需要另外安裝 openai 套件。
"""
import base64
import json
import mimetypes
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = "1536x1024"  # 橫式 3:2，upscale.py 會再放大 2 倍給組書用


def load_env():
    """讀專案最上層的 .env。系統環境變數優先，.env 不會蓋掉已經設定的值。"""
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if v:
                os.environ.setdefault(k, v)


load_env()


def backend():
    b = os.environ.get("IMAGE_BACKEND", "").strip().lower()
    if b in ("openai", "codex"):
        return b
    return "openai" if os.environ.get("OPENAI_API_KEY") else "codex"


def describe():
    b = backend()
    if b == "openai":
        return f"OpenAI API（模型 {os.environ.get('OPENAI_IMAGE_MODEL', 'gpt-image-2.6-sunburst')}）"
    return f"Codex CLI（模型 {os.environ.get('CODEX_MODEL', 'gpt-5.6-terra')}）"


def generate(prompt, out, refs=(), cwd=None):
    """產一張圖存到 out（絕對路徑或相對 cwd）。refs 是參考圖路徑（角色母版）。回傳 True/False。"""
    cwd = cwd or os.getcwd()
    out_abs = out if os.path.isabs(out) else os.path.join(cwd, out)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    refs = [r for r in refs if r]
    missing = [r for r in refs if not os.path.exists(r)]
    if missing:
        print("FAIL", out, "找不到參考圖：", *missing, flush=True)
        return False
    if backend() == "openai":
        ok, err = _openai(prompt, out_abs, refs)
    else:
        ok, err = _codex(prompt, out, out_abs, refs, cwd)
    print(("OK  " if ok else "FAIL"), out, "" if ok else err, flush=True)
    return ok


# ---------- OpenAI 圖片 API ----------

def _multipart(fields, files):
    boundary = uuid.uuid4().hex
    body = bytearray()
    for k, v in fields.items():
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
    for k, path in files:
        mime = mimetypes.guess_type(path)[0] or "image/png"
        with open(path, "rb") as f:
            data = f.read()
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; "
                 f"filename=\"{os.path.basename(path).encode('ascii', 'replace').decode()}\"\r\n"
                 f"Content-Type: {mime}\r\n\r\n").encode("utf-8")
        body += data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def _openai(prompt, out_abs, refs):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return False, "沒有 OPENAI_API_KEY，請在 .env 填入"
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    fields = {
        "model": os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-sunburst"),
        "prompt": prompt,
        "size": os.environ.get("OPENAI_IMAGE_SIZE", SIZE),
        "quality": os.environ.get("OPENAI_IMAGE_QUALITY", "high"),
        "n": "1",
    }
    if refs:
        fields["prompt"] = ("Use the attached image(s) only as the character reference: keep every character's "
                            "look, colors and proportions exactly the same, but draw a completely new scene.\n\n" + prompt)
        body, ctype = _multipart(fields, [("image[]", r) for r in refs])
        url = base + "/images/edits"
    else:
        body, ctype = json.dumps(fields).encode("utf-8"), "application/json"
        url = base + "/images/generations"

    last = ""
    for attempt in range(3):
        req = urllib.request.Request(url, data=body, method="POST",
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": ctype})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                res = json.load(r)
            item = res["data"][0]
            if item.get("b64_json"):
                img = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                with urllib.request.urlopen(item["url"], timeout=120) as r2:
                    img = r2.read()
            else:
                return False, "API 回應裡沒有圖"
            with open(out_abs, "wb") as f:
                f.write(img)
            return True, ""
        except urllib.error.HTTPError as e:
            try:
                msg = json.load(e).get("error", {}).get("message", "")
            except Exception:
                msg = ""
            last = f"HTTP {e.code} {msg}"
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(20 * (attempt + 1))
                continue
            return False, last + _hint(e.code)
        except (urllib.error.URLError, TimeoutError) as e:
            last = f"連線失敗：{e}"
            if attempt < 2:
                time.sleep(10)
                continue
    return False, last


def _hint(code):
    return {
        401: "（API key 不對，檢查 .env 的 OPENAI_API_KEY）",
        403: "（這個 key 沒有圖片模型的權限，OpenAI 帳號可能要先完成組織驗證）",
        404: "（模型名稱不對，檢查 .env 的 OPENAI_IMAGE_MODEL）",
        429: "（額度用完或太頻繁，檢查 OpenAI 帳號的儲值與用量上限）",
    }.get(code, "")


# ---------- Codex CLI ----------

def _codex(prompt, out, out_abs, refs, cwd):
    exe = shutil.which("codex.cmd") or shutil.which("codex")
    if not exe:
        return False, "找不到 codex 指令。請先安裝 Codex CLI 並登入，或在 .env 填 OPENAI_API_KEY 改用 API"
    rel = os.path.relpath(out_abs, cwd).replace("\\", "/")
    full = (f"Use your image generation tool to create ONE image, landscape 3:2 ({SIZE})"
            f"{', using the attached image only as the character reference' if refs else ''}. "
            f"Then copy the generated PNG file to {rel} in the current directory. Do nothing else.\n\n{prompt}")
    # prompt 一定要從 stdin 送：Windows 的 codex.cmd 會把多行命令列參數截掉
    args = [exe, "exec", "--skip-git-repo-check", "-m", os.environ.get("CODEX_MODEL", "gpt-5.6-terra"),
            "-s", "workspace-write", "-C", cwd]
    args += ["--image=" + r for r in refs]
    try:
        r = subprocess.run(args, cwd=cwd, input=full, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900)
    except subprocess.TimeoutExpired:
        return False, "Codex 超過 15 分鐘沒回應"
    if os.path.exists(out_abs):
        return True, ""
    err = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l or "error" in l][-1:]
    return False, " ".join(err) or (r.stdout[-400:] + r.stderr[-400:])
