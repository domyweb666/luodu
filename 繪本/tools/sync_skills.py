#!/usr/bin/env python3
"""把正本複製進三支繪本 skill，讓每支 skill 資料夾自己就是完整的（可單獨上傳到 claude.ai）。

正本：
  繪本/書/                    → 每支 skill 的 references/書/
  繪本/繪本製作經驗.md         → 每支 skill 的 references/
  繪本/tools/兒童繪本-印刷規格.md → 每支 skill 的 references/
  繪本/README.md               → 每支 skill 的 references/工具說明-README.md
  繪本/tools/make_book.py、imagegen.py、.env.example、requirements.txt → domi-picturebook-make/scripts/
  繪本/誰的尾巴/ai/gen.py、upscale.py → domi-picturebook-make/scripts/（產圖範本）

用法（在 repo 根目錄）：python 繪本/tools/sync_skills.py
改書、改經驗、改腳本之後都要重跑一次。
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOOKDIR = os.path.join(ROOT, "繪本")
SKILLS = os.path.join(ROOT, ".claude", "skills")
NAMES = ["domi-picturebook-control", "domi-picturebook-make", "domi-picturebook-trial"]

SHARED = [
    (os.path.join(BOOKDIR, "繪本製作經驗.md"), "references/繪本製作經驗.md"),
    (os.path.join(BOOKDIR, "tools", "兒童繪本-印刷規格.md"), "references/兒童繪本-印刷規格.md"),
    (os.path.join(BOOKDIR, "README.md"), "references/工具說明-README.md"),
]
MAKE_ONLY = [
    (os.path.join(BOOKDIR, "tools", "make_book.py"), "scripts/make_book.py"),
    (os.path.join(BOOKDIR, "tools", "imagegen.py"), "scripts/imagegen.py"),
    (os.path.join(BOOKDIR, ".env.example"), "scripts/env.example"),
    (os.path.join(BOOKDIR, "requirements.txt"), "scripts/requirements.txt"),
    (os.path.join(BOOKDIR, "誰的尾巴", "ai", "gen.py"), "scripts/gen_範本.py"),
    (os.path.join(BOOKDIR, "誰的尾巴", "ai", "upscale.py"), "scripts/upscale_範本.py"),
]


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def main():
    for name in NAMES:
        skill = os.path.join(SKILLS, name)
        if not os.path.isdir(skill):
            print("找不到", skill)
            continue
        book_dst = os.path.join(skill, "references", "書")
        shutil.rmtree(book_dst, ignore_errors=True)
        shutil.copytree(os.path.join(BOOKDIR, "書"), book_dst)
        items = SHARED + (MAKE_ONLY if name == "domi-picturebook-make" else [])
        for src, rel in items:
            if os.path.exists(src):
                copy(src, os.path.join(skill, rel))
            else:
                print("缺檔，略過：", src)
        print("已同步", name)


if __name__ == "__main__":
    main()
