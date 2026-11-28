#!/usr/bin/env python3
"""第一次使用的環境檢查：Python 套件、字型、我的設定.md、.env（API key）、Codex。

用法（在 repo 根目錄或 繪本/ 裡都可以）：
    python 繪本/tools/check_setup.py               # 只檢查，告訴你缺什麼
    python 繪本/tools/check_setup.py --init-env    # 沒有 .env 就從 .env.example 複製一份
    python 繪本/tools/check_setup.py --open-env    # 用系統的文字編輯器打開 .env（不會卡住終端機）
    python 繪本/tools/check_setup.py --test-image  # 產一張低畫質測試圖，確認 API key 能用（會花一點錢）
Mac 上把 python 換成 python3。

只讀不改，除了 --init-env 會建立 .env、--test-image 會在 繪本/_測試圖/ 存一張圖。
不會印出完整的 API key。
"""
import importlib.util
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)  # 繪本/
FONT = "SourceHanSansTC-Bold.otf"
problems = []


def ok(msg):
    print("✅", msg)


def bad(msg, fix):
    print("❌", msg)
    print("   →", fix)
    problems.append(msg)


def check_python():
    v = sys.version_info
    if v < (3, 10):
        bad(f"Python 版本 {v.major}.{v.minor} 太舊", "到 https://www.python.org/downloads/ 安裝 3.10 以上")
    else:
        ok(f"Python {v.major}.{v.minor}")


def check_packages():
    missing = [name for mod, name in (("PIL", "pillow"), ("reportlab", "reportlab"))
               if importlib.util.find_spec(mod) is None]
    if missing:
        req = os.path.join(ROOT, "requirements.txt")
        bad("缺少套件：" + "、".join(missing), f'執行 python -m pip install -r "{req}"')
        return False
    ok("套件 pillow、reportlab")
    return True


def check_font(packages_ok):
    if not packages_ok:
        print("⏸️  字型：先裝好套件再檢查")
        return
    sys.path.insert(0, TOOLS)
    import make_book
    for d in make_book.font_dirs():
        for root, _, files in os.walk(d):
            if any(f.lower() == FONT.lower() for f in files):
                ok(f"字型 {FONT}（在 {root}）")
                return
    bad(f"找不到字型 {FONT}（思源黑體繁體 Bold）",
        "到 https://github.com/adobe-fonts/source-han-sans/releases 下載 TC 繁體版，"
        f"把 {FONT} 安裝進電腦，或放進 {os.path.join(ROOT, 'fonts')}")


def check_settings():
    p = os.path.join(ROOT, "我的設定.md")
    if os.path.exists(p):
        ok("我的設定.md")
    else:
        bad("還沒有 我的設定.md", "跟 Claude 說「幫我建我的設定」，或自己複製 我的設定.範本.md 改名後填寫")


def check_env(init):
    env = os.path.join(ROOT, ".env")
    example = os.path.join(ROOT, ".env.example")
    if not os.path.exists(env):
        if init and os.path.exists(example):
            shutil.copyfile(example, env)
            print("🆕 已從 .env.example 建立", env)
        else:
            print("ℹ️  還沒有 .env：要用 OpenAI API 產圖，執行 check_setup.py --init-env 建立，再把 key 貼進去")
    sys.path.insert(0, TOOLS)
    import imagegen
    imagegen.load_env()
    key = os.environ.get("OPENAI_API_KEY", "")
    backend = imagegen.backend()
    if key:
        masked = key[:3] + "…" + key[-4:] if len(key) > 10 else "（太短，可能貼錯了）"
        ok(f"OPENAI_API_KEY 已填（{masked}）")
    print("🎨 產圖方式：", imagegen.describe())
    if backend == "codex":
        exe = shutil.which("codex.cmd") or shutil.which("codex")
        if exe and os.path.exists(os.path.join(os.path.expanduser("~"), ".codex", "auth.json")):
            ok("找得到 Codex CLI，也已經登入")
        elif exe:
            bad("找得到 Codex CLI，但還沒登入", "執行 codex login，用 ChatGPT 帳號登入")
        else:
            bad("沒有 API key，也找不到 Codex CLI，現在沒辦法產圖",
                f"二選一：在 {env} 填 OPENAI_API_KEY，或安裝 Codex CLI 並登入")
    return imagegen


def open_env():
    env = os.path.join(ROOT, ".env")
    if not os.path.exists(env):
        print("ℹ️  還沒有 .env，先加 --init-env 建立")
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(env)  # 用預設程式（記事本）打開，不會卡住
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-e", env])
        else:
            subprocess.Popen(["xdg-open", env])
        print("📝 已打開", env, "：把 key 貼在 OPENAI_API_KEY= 後面，存檔關掉")
    except Exception as e:
        print("⚠️  打不開編輯器（", e, "），請自己用記事本或文字編輯打開：", env)


def test_image(imagegen):
    if imagegen.backend() != "openai":
        print("ℹ️  測試圖只測 OpenAI API。目前用 Codex，略過")
        return
    os.environ["OPENAI_IMAGE_QUALITY"] = "low"
    os.environ["OPENAI_IMAGE_SIZE"] = "1024x1024"
    out = os.path.join(ROOT, "_測試圖", "test.png")
    print("⏳ 產一張低畫質測試圖（約 1 分鐘）…")
    if imagegen.generate("A small cute yellow rubber duck on a plain pale blue background, "
                         "soft children's picture book illustration. No text.", out, cwd=ROOT):
        ok(f"API key 可以用，測試圖在 {out}")
    else:
        problems.append("測試圖失敗")


def main():
    args = sys.argv[1:]
    print("── 繪本工具環境檢查 ──")
    check_python()
    pk = check_packages()
    check_font(pk)
    check_settings()
    ig = check_env("--init-env" in args)
    if "--open-env" in args:
        open_env()
    if "--test-image" in args:
        test_image(ig)
    print("──")
    if problems:
        print(f"還有 {len(problems)} 件事要處理，照上面 → 的說明做完再跑一次。")
        sys.exit(1)
    print("全部就緒，可以開始做書了。")


if __name__ == "__main__":
    main()
