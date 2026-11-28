#!/usr/bin/env python3
"""
繪本組書腳本：把 AI 產的圖＋文字稿，組成影印店可直接印的 PDF。

用法：
    python make_book.py book.json            # 組書
    python make_book.py --templates out_dir  # 只輸出給 AI／人看的版型圖

需要：pip install pillow reportlab
規格見《兒童繪本-印刷規格》。
"""
import json
import os
import re
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageStat
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdfcanvas

# ---------- 規格常數（改這裡就改全部） ----------
DPI = 300
ORIENTATION = "landscape"                 # landscape 橫式（預設）／portrait 直式；book.json 可覆寫
TRIM_W_MM, TRIM_H_MM = 210, 148           # 成品 A5（橫式 210x148，直式 148x210）
BLEED_MM = 3                              # 四邊出血
SAFE_OUTER_MM = 8                         # 外側、上方安全距離
SAFE_BOTTOM_MM = 10                       # 下方安全距離
SAFE_BIND_MM = 18                         # 裝訂側（打洞＋活頁環）
TEXT_ZONE_H_MM = 28                       # 文字區高度（從下方安全線往上；橫式 28、直式 34）
BODY_PT, BODY_MIN_PT = 28, 22             # 內文字級（自動縮到最小值為止）
TITLE_PT = 44
PROMPT_PT = 10                            # 角落提問（給大人）
ADULT_PT = 12                             # 最後一頁給大人的說明
MAX_CHARS = 6                             # 兩歲：一句 3–6 字
PANEL_LUMA = 0.62                         # 文字區平均亮度低於此值就自動墊白底
TEXT_COLOR = (34, 34, 34)
PROMPT_COLOR = (130, 130, 130)
ADULT_BG = (250, 247, 240)


def px(v_mm):
    return round(v_mm / 25.4 * DPI)


def set_orientation(o):
    """切換橫式／直式，重算所有尺寸。"""
    global ORIENTATION, TRIM_W_MM, TRIM_H_MM, TEXT_ZONE_H_MM, PAGE_W_MM, PAGE_H_MM, PW, PH, B
    if o not in ("landscape", "portrait"):
        raise SystemExit(f"orientation 只能是 landscape 或 portrait，收到 {o}")
    ORIENTATION = o
    TRIM_W_MM, TRIM_H_MM = (210, 148) if o == "landscape" else (148, 210)
    TEXT_ZONE_H_MM = 28 if o == "landscape" else 34
    PAGE_W_MM = TRIM_W_MM + 2 * BLEED_MM
    PAGE_H_MM = TRIM_H_MM + 2 * BLEED_MM
    PW, PH = px(PAGE_W_MM), px(PAGE_H_MM)
    B = px(BLEED_MM)


set_orientation(ORIENTATION)


def boxes(face_no):
    """回傳 (trim, safe, text) 三個框，單位 px，座標含出血。
    face_no 從 1 起算：奇數 = 正面 = 讀的時候在右頁，裝訂在左；偶數 = 背面 = 左頁，裝訂在右。"""
    trim = (B, B, PW - B, PH - B)
    bind_left = face_no % 2 == 1
    l = trim[0] + px(SAFE_BIND_MM if bind_left else SAFE_OUTER_MM)
    r = trim[2] - px(SAFE_OUTER_MM if bind_left else SAFE_BIND_MM)
    t = trim[1] + px(SAFE_OUTER_MM)
    b = trim[3] - px(SAFE_BOTTOM_MM)
    safe = (l, t, r, b)
    text = (l, b - px(TEXT_ZONE_H_MM), r, b)
    return trim, safe, text


def font_dirs():
    """常見的字型資料夾：專案的 fonts/、Windows 系統與使用者字型、macOS、Linux。"""
    home = os.path.expanduser("~")
    dirs = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
            os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"),
            os.path.join(home, "Library", "Fonts"), "/Library/Fonts", "/System/Library/Fonts",
            os.path.join(home, ".fonts"), os.path.join(home, ".local", "share", "fonts"), "/usr/share/fonts"]
    return [d for d in dirs if d and os.path.isdir(d)]


_FONT_CACHE = {}


def resolve_font(path):
    """book.json 的字型可以只寫檔名（例如 SourceHanSansTC-Bold.otf），會到常見字型資料夾找。
    寫完整路徑但這台電腦沒有，也會改用檔名去找，讓書在別人電腦上也能組。"""
    if os.path.exists(path):
        return path
    if path in _FONT_CACHE:
        return _FONT_CACHE[path]
    name = os.path.basename(path.replace("\\", "/")).lower()
    for d in font_dirs():
        for root, _, files in os.walk(d):
            for f in files:
                if f.lower() == name:
                    _FONT_CACHE[path] = os.path.join(root, f)
                    return _FONT_CACHE[path]
    sys.exit(f"找不到字型 {os.path.basename(path)}。請先安裝這個字型，或把字型檔放進專案的 fonts/ 資料夾。"
             f"（思源黑體下載：https://github.com/adobe-fonts/source-han-sans/releases ，選 TC 繁體版）")


def load_font(cfg, pt):
    return ImageFont.truetype(resolve_font(cfg["path"]), round(pt / 72 * DPI), index=cfg.get("index", 0))


def count_chars(sentence):
    return len(re.sub(r"[\s，。！？、…；：「」『』（）,.!?~—\-]", "", sentence))


def split_sentences(text):
    parts = re.findall(r"[^。！？]+[。！？]?", text)
    return [p.strip() for p in parts if p.strip()]


def wrap(draw, text, font, max_w):
    """中文逐字換行，優先在標點後斷。"""
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            # 行首不放標點
            if ch in "，。！？、…；：」』）" and cur:
                cur = trial
                lines.append(cur)
                cur = ""
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines


def fit_image(path, anchor="center"):
    """把來源圖裁成版面比例並縮放到 PW x PH。回傳 (img, 放大倍率)。"""
    src = Image.open(path).convert("RGB")
    sw, sh = src.size
    target = PW / PH
    if sw / sh > target:  # 太寬，裁左右
        nw = round(sh * target)
        x = {"left": 0, "right": sw - nw}.get(anchor, (sw - nw) // 2)
        src = src.crop((x, 0, x + nw, sh))
    else:                 # 太高，裁上下
        nh = round(sw / target)
        y = {"top": 0, "bottom": sh - nh}.get(anchor, (sh - nh) // 2)
        src = src.crop((0, y, sw, y + nh))
    scale = PW / src.size[0]
    return src.resize((PW, PH), Image.LANCZOS), scale


def zone_luma(img, box):
    stat = ImageStat.Stat(img.crop(box).convert("L"))
    return stat.mean[0] / 255


def draw_text_block(img, draw, lines, font, box, align="center", line_gap=1.35):
    asc, desc = font.getmetrics()
    lh = round((asc + desc) * line_gap)
    total = lh * len(lines)
    y = box[1] + (box[3] - box[1] - total) // 2
    for ln in lines:
        w = draw.textlength(ln, font=font)
        if align == "center":
            x = box[0] + (box[2] - box[0] - w) / 2
        else:
            x = box[0]
        draw.text((x, y), ln, font=font, fill=TEXT_COLOR)
        y += lh
    return total


# ---------- 注音（book.json 有 "zhuyin" 對照表時才啟用） ----------
ZHUYIN = {}
TONES = "ˊˇˋ"


def zy_metrics(size):
    zs = size * 0.4           # 注音符號大小
    return zs, zs * 1.0, zs * 0.62  # 符號大小、注音欄寬、聲調寬


def zy_seq(text):
    """把一行字配上注音。對照表可以放整個詞（例如「謝謝」: "ㄒㄧㄝˋ ˙ㄒㄧㄝ"），優先用最長的詞。"""
    out, i = [], 0
    longest = max((len(k) for k in ZHUYIN), default=1)
    while i < len(text):
        for n in range(min(longest, len(text) - i), 0, -1):
            key = text[i:i + n]
            if key in ZHUYIN:
                vals = ZHUYIN[key].split() if n > 1 else [ZHUYIN[key]]
                out += list(zip(key, vals))
                i += n
                break
        else:
            out.append((text[i], None))
            i += 1
    return out


def zy_width(draw, text, font):
    zs, cw, tw = zy_metrics(font.size)
    w = 0
    for ch, z in zy_seq(text):
        w += draw.textlength(ch, font=font)
        if z:
            w += font.size * 0.06 + cw + tw
    return w


def draw_ink_center(draw, ch, font, cx, cy):
    l, t, r, b = draw.textbbox((0, 0), ch, font=font, anchor="ls")
    draw.text((cx - (l + r) / 2, cy - (t + b) / 2), ch, font=font, fill=TEXT_COLOR, anchor="ls")


def draw_zy_line(draw, line, font, zfont, x, baseline):
    """國字橫排，注音直排在每個字的右邊；輕聲點在上，聲調在右。"""
    size = font.size
    zs, cw, tw = zy_metrics(size)
    em_c = baseline - 0.38 * size
    for ch, z in zy_seq(line):
        draw.text((x, baseline), ch, font=font, fill=TEXT_COLOR, anchor="ls")
        x += draw.textlength(ch, font=font)
        if not z:
            continue
        x += size * 0.06
        body = z.strip("˙ˊˇˋ")
        tone = z[-1] if z[-1] in TONES else ""
        step = zs * 1.02
        n = len(body)
        top = em_c - n * step / 2
        colc = x + cw / 2
        if z.startswith("˙"):
            draw_ink_center(draw, "˙", zfont, colc, top - step * 0.3)
        for i, sym in enumerate(body):
            draw_ink_center(draw, sym, zfont, colc, top + step * (i + 0.5))
        if tone:
            ty = top + step * (n - 0.8) if n > 1 else top + step * 0.5
            draw_ink_center(draw, tone, zfont, x + cw + tw * 0.58, ty)
        x += cw + tw


def render_face(face, face_no, book_dir, fonts, warnings):
    trim, safe, tbox = boxes(face_no)
    role = face.get("role", "story")
    label = f"第 {face_no} 面（{role}{' p' + str(face['page']) if 'page' in face else ''}）"

    if face.get("image"):
        path = os.path.join(book_dir, face["image"])
        if not os.path.exists(path):
            warnings.append(f"❌ {label}：找不到圖 {face['image']}")
            img = Image.new("RGB", (PW, PH), (230, 230, 230))
        else:
            img, scale = fit_image(path, face.get("anchor", "center"))
            if scale > 1.5:
                warnings.append(f"⚠️ {label}：圖被放大 {scale:.1f} 倍，印出來會糊。請先 upscale 到短邊 ≥ {PW}px")
    else:
        img = Image.new("RGB", (PW, PH), tuple(face.get("bg", ADULT_BG)))

    draw = ImageDraw.Draw(img)

    if role == "adult":
        font = load_font(fonts["body"], ADULT_PT)
        head = load_font(fonts["title"], ADULT_PT + 4)
        y = safe[1]
        draw.text((safe[0], y), face.get("heading", "給念書的大人"), font=head, fill=TEXT_COLOR)
        y += round(head.size * 2)
        for para in face.get("paragraphs", []):
            for ln in wrap(draw, para, font, safe[2] - safe[0]):
                draw.text((safe[0], y), ln, font=font, fill=TEXT_COLOR)
                y += round(font.size * 1.6)
            y += round(font.size * 0.8)
        if y > safe[3]:
            warnings.append(f"⚠️ {label}：給大人的說明超出安全區，請刪字")
        return img

    text = face.get("text", "").strip()
    if text:
        if role == "story":
            for s in split_sentences(text):
                n = count_chars(s)
                if n > MAX_CHARS:
                    warnings.append(f"⚠️ {label}：「{s}」{n} 字，超過兩歲規格 {MAX_CHARS} 字")
            if len(split_sentences(text)) > 2:
                warnings.append(f"⚠️ {label}：超過 2 句")
        is_title = face.get("style") == "title" or role == "cover"
        pt = TITLE_PT if is_title else BODY_PT
        fcfg = fonts["title"] if is_title else fonts["body"]
        box = tbox
        if is_title:  # 書名放在上方
            box = (safe[0], safe[1], safe[2], safe[1] + px(34))
        while True:
            font = load_font(fcfg, pt)
            if ZHUYIN:
                lines = [text]
                if zy_width(draw, text, font) > box[2] - box[0]:
                    lines = split_sentences(text)
                fits = (max(zy_width(draw, l, font) for l in lines) <= box[2] - box[0]
                        and round(font.size * 1.5) * len(lines) <= box[3] - box[1])
            else:
                lines = wrap(draw, text, font, box[2] - box[0])
                asc, desc = font.getmetrics()
                fits = round((asc + desc) * 1.35) * len(lines) <= box[3] - box[1]
            if fits or pt <= BODY_MIN_PT:
                break
            pt -= 2
        if pt < (TITLE_PT if is_title else BODY_PT):
            warnings.append(f"ℹ️ {label}：字太多，字級自動縮到 {pt}pt")
        luma = zone_luma(img, box)
        if luma < PANEL_LUMA or face.get("panel"):
            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            pad = px(3)
            od.rounded_rectangle((box[0] - pad, box[1], box[2] + pad, box[3]),
                                 radius=px(4), fill=(255, 255, 255, 215))
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
            draw = ImageDraw.Draw(img)
            if not face.get("panel"):
                warnings.append(f"ℹ️ {label}：文字區背景太暗或太花（亮度 {luma:.2f}），已自動墊白底；下次產圖請把文字區留淺色")
        if ZHUYIN:
            zfont = load_font(fcfg, pt * 0.4)
            lh = round(font.size * 1.5)
            y0 = box[1] + (box[3] - box[1] - lh * len(lines)) / 2
            for i, ln in enumerate(lines):
                for ch, z in zy_seq(ln):
                    if "一" <= ch <= "鿿" and not z:
                        warnings.append(f"⚠️ {label}：「{ch}」沒有注音，請補進 book.json 的 zhuyin")
                w = zy_width(draw, ln, font)
                draw_zy_line(draw, ln, font, zfont, box[0] + (box[2] - box[0] - w) / 2,
                             y0 + lh * i + lh / 2 + 0.38 * font.size)
        else:
            draw_text_block(img, draw, lines, font, box)

    prompt = face.get("prompt")
    if prompt:
        pf = load_font(fonts["body"], PROMPT_PT)
        width = px(60)
        bind_left = face_no % 2 == 1
        x0 = safe[2] - width if bind_left else safe[0]   # 外側上角
        y = safe[1]
        for ln in wrap(draw, prompt, pf, width):
            w = draw.textlength(ln, font=pf)
            x = safe[2] - w if bind_left else x0
            draw.text((x, y), ln, font=pf, fill=PROMPT_COLOR)
            y += round(pf.size * 1.5)
    return img


def check_structure(faces, warnings):
    if len(faces) % 2:
        warnings.append(f"❌ 共 {len(faces)} 面，必須是偶數（兩面背對背護貝成一張）。請補一面空白或給大人的說明")
    for i, f in enumerate(faces, start=1):
        if f.get("reveal_next"):
            if i % 2 == 0:
                warnings.append(f"❌ 第 {i} 面是懸念頁（reveal_next），卻排在左頁。懸念頁必須在右頁（奇數面），翻過去才看到答案")
            if i == len(faces):
                warnings.append(f"❌ 第 {i} 面是懸念頁，但後面沒有答案頁")
    if faces and faces[0].get("role") != "cover":
        warnings.append("⚠️ 第 1 面不是封面")


def crop_trim(img):
    return img.crop((B, B, PW - B, PH - B))


def write_pdfs(pages, out_dir, title):
    tmp = tempfile.mkdtemp()
    jpgs = []
    for i, im in enumerate(pages, start=1):
        p = os.path.join(tmp, f"{i:02d}.jpg")
        im.save(p, "JPEG", quality=95, dpi=(DPI, DPI))
        jpgs.append(p)

    # 1. 主檔：A5 含出血
    c = pdfcanvas.Canvas(os.path.join(out_dir, f"印刷_A5含出血_{PAGE_W_MM}x{PAGE_H_MM}.pdf"), pagesize=(PAGE_W_MM * mm, PAGE_H_MM * mm))
    c.setTitle(title)
    for p in jpgs:
        c.drawImage(p, 0, 0, PAGE_W_MM * mm, PAGE_H_MM * mm)
        c.showPage()
    c.save()

    # 2. 備用：A4 一張一面，含裁切線（7-11、家用印表機、沒有拼版服務的店）
    a4w, a4h = (297 * mm, 210 * mm) if ORIENTATION == "landscape" else (210 * mm, 297 * mm)
    c = pdfcanvas.Canvas(os.path.join(out_dir, "印刷_A4單面含裁切線.pdf"), pagesize=(a4w, a4h))
    c.setTitle(title)
    ox, oy = (a4w - PAGE_W_MM * mm) / 2, (a4h - PAGE_H_MM * mm) / 2
    tl, tb = ox + BLEED_MM * mm, oy + BLEED_MM * mm
    tr, tt = tl + TRIM_W_MM * mm, tb + TRIM_H_MM * mm
    gap, ln = (BLEED_MM + 2) * mm, 6 * mm
    for i, p in enumerate(jpgs, start=1):
        c.drawImage(p, ox, oy, PAGE_W_MM * mm, PAGE_H_MM * mm)
        c.setLineWidth(0.25)
        for x in (tl, tr):
            c.line(x, tb - gap, x, tb - gap - ln)
            c.line(x, tt + gap, x, tt + gap + ln)
        for y in (tb, tt):
            c.line(tl - gap, y, tl - gap - ln, y)
            c.line(tr + gap, y, tr + gap + ln, y)
        c.setFont("Helvetica", 7)
        c.drawString(ox, oy - 12 * mm, f"{title}  face {i}/{len(jpgs)}  trim {TRIM_W_MM}x{TRIM_H_MM}mm  single-sided")
        c.showPage()
    c.save()

    # 3. 平板／視訊共讀：裁好的 A5
    c = pdfcanvas.Canvas(os.path.join(out_dir, "平板_A5.pdf"), pagesize=(TRIM_W_MM * mm, TRIM_H_MM * mm))
    c.setTitle(title)
    for i, im in enumerate(pages, start=1):
        p = os.path.join(tmp, f"t{i:02d}.jpg")
        crop_trim(im).save(p, "JPEG", quality=90, dpi=(DPI, DPI))
        c.drawImage(p, 0, 0, TRIM_W_MM * mm, TRIM_H_MM * mm)
        c.showPage()
    c.save()


def spread_preview(pages, out_dir, faces):
    """照實際翻書的樣子排出跨頁，並畫出安全區，給人檢查翻頁與字位。"""
    s = 0.18
    tw, th = round((PW - 2 * B) * s), round((PH - 2 * B) * s)
    thumbs = []
    for i, im in enumerate(pages, start=1):
        t = crop_trim(im).copy()
        d = ImageDraw.Draw(t)
        _, safe, tbox = boxes(i)
        sb = [v - B for v in safe]
        tb_ = [v - B for v in tbox]
        d.rectangle(sb, outline=(255, 0, 0), width=6)
        d.rectangle(tb_, outline=(0, 120, 255), width=6)
        thumbs.append(t.resize((tw, th)))
    # 跨頁：[1 單獨在右]、(2,3)、(4,5)…、[最後一面單獨在左]
    spreads = [(None, 1)]
    n = len(pages)
    k = 2
    while k <= n:
        spreads.append((k, k + 1 if k + 1 <= n else None))
        k += 2
    font = ImageFont.load_default()
    rows = []
    for l, r in spreads:
        row = Image.new("RGB", (tw * 2 + 20, th + 40), "white")
        d = ImageDraw.Draw(row)
        for side, idx in ((0, l), (1, r)):
            if idx:
                row.paste(thumbs[idx - 1], (side * (tw + 20), 30))
                f = faces[idx - 1]
                d.text((side * (tw + 20), 8), f"face {idx}  {f.get('role','')} {f.get('page','')}"
                       + ("  [REVEAL->]" if f.get("reveal_next") else ""), fill="black", font=font)
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 10 * len(rows)), (235, 235, 235))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 10
    sheet.save(os.path.join(out_dir, "檢查_翻頁預覽.png"))


def make_templates(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    tag = "橫式" if ORIENTATION == "landscape" else "直式"
    for face_no, name in ((1, f"版型_{tag}_右頁_奇數面_裝訂在左.png"), (2, f"版型_{tag}_左頁_偶數面_裝訂在右.png")):
        img = Image.new("RGB", (PW, PH), (245, 245, 245))
        d = ImageDraw.Draw(img)
        trim, safe, tbox = boxes(face_no)
        d.rectangle((0, 0, PW - 1, PH - 1), outline=(255, 150, 0), width=8)
        d.rectangle(trim, outline=(0, 0, 0), width=6)
        d.rectangle(safe, outline=(255, 0, 0), width=6)
        d.rectangle(tbox, fill=(220, 235, 255), outline=(0, 120, 255), width=6)
        bx = trim[0] + px(8) if face_no % 2 else trim[2] - px(8)
        for hy in (PH * 0.3, PH * 0.7):
            d.ellipse((bx - px(3), hy - px(3), bx + px(3), hy + px(3)), outline=(120, 120, 120), width=5)
        f = ImageFont.load_default(size=48)
        d.text((trim[0] + 20, trim[1] + 20), f"orange=bleed {PAGE_W_MM}x{PAGE_H_MM}  black=trim {TRIM_W_MM}x{TRIM_H_MM}", fill="black", font=f)
        d.text((safe[0] + 10, safe[1] + 80), "red=safe: subject & faces inside", fill=(200, 0, 0), font=f)
        d.text((tbox[0] + 10, tbox[1] + 20), "blue=TEXT ZONE: keep plain & light", fill=(0, 80, 200), font=f)
        img.save(os.path.join(out_dir, name), dpi=(DPI, DPI))
    print(f"版型圖已輸出到 {out_dir}")


def apply_private(book, book_dir):
    """客製書的真名：repo 裡的 book.json 只寫代號，真名放在 繪本/私人/{書的資料夾名}.json：
        {"replace": {"小芽": "真名"}, "zhuyin": {"真名": "ㄓㄣ ㄇㄧㄥˊ"}}
    組書時把文字裡的代號換成真名（圖檔路徑不換），注音表合併進去。私人/ 和 out/ 都不進版控。"""
    path = os.path.join(os.path.dirname(book_dir), "私人", os.path.basename(book_dir) + ".json")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        priv = json.load(fh)
    rep = priv.get("replace", {})

    def sub(v, key=None):
        if isinstance(v, str):
            if key == "image":
                return v
            for a, b in rep.items():
                v = v.replace(a, b)
            return v
        if isinstance(v, list):
            return [sub(x) for x in v]
        if isinstance(v, dict):
            return {k: (x if k in ("zhuyin", "font", "font_title") else sub(x, k)) for k, x in v.items()}
        return v

    for k in ("title", "faces"):
        if k in book:
            book[k] = sub(book[k], k)
    book.setdefault("zhuyin", {}).update(priv.get("zhuyin", {}))
    return f"🔒 已套用私人替換（{path}）：這次輸出的 PDF 和預覽圖有真名，只留在這台電腦，不要上傳。"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if len(sys.argv) >= 2 and sys.argv[1] == "--templates":
        out = sys.argv[2] if len(sys.argv) > 2 else "templates"
        for o in ("landscape", "portrait"):
            set_orientation(o)
            make_templates(out)
        return
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cfg_path = sys.argv[1]
    book_dir = os.path.dirname(os.path.abspath(cfg_path))
    with open(cfg_path, encoding="utf-8") as fh:
        book = json.load(fh)
    private_note = apply_private(book, book_dir)
    set_orientation(book.get("orientation", ORIENTATION))
    global BODY_PT, TITLE_PT, ZHUYIN, TEXT_ZONE_H_MM, MAX_CHARS
    TEXT_ZONE_H_MM = book.get("text_zone_mm", TEXT_ZONE_H_MM)
    MAX_CHARS = book.get("max_chars", MAX_CHARS)
    BODY_PT = book.get("body_pt", BODY_PT)
    TITLE_PT = book.get("title_pt", TITLE_PT)
    ZHUYIN = book.get("zhuyin", {})
    fonts = {
        "body": book["font"],
        "title": book.get("font_title", book["font"]),
    }
    faces = book["faces"]
    warnings = []
    check_structure(faces, warnings)
    pages = [render_face(f, i, book_dir, fonts, warnings) for i, f in enumerate(faces, start=1)]
    out_dir = os.path.join(book_dir, book.get("out", "out"))
    os.makedirs(out_dir, exist_ok=True)
    write_pdfs(pages, out_dir, book.get("title", "繪本"))
    spread_preview(pages, out_dir, faces)
    report = [f"《{book.get('title','')}》 {'橫式' if ORIENTATION == 'landscape' else '直式'} A5，共 {len(faces)} 面 = {len(faces)//2} 張護貝頁", ""]
    report += warnings or ["✅ 沒有發現問題"]
    with open(os.path.join(out_dir, "檢查報告.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(report) + "\n")
    print("\n".join(report))
    if private_note:
        print("\n" + private_note)
    print(f"\n輸出：{out_dir}")
    if any(w.startswith("❌") for w in warnings):
        sys.exit(2)


if __name__ == "__main__":
    main()
