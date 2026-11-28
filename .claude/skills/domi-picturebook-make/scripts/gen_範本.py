"""用 Codex CLI 產《誰的尾巴？》的圖。
用法：python ai/gen.py master        → 先產角色母版 ai/master.png
      python ai/gen.py [檔名 ...]     → 產內頁（不給就全部），輸出到 ai/raw/
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.dirname(HERE)
MODEL = "gpt-5.6-terra"

STYLE = ("Soft children's picture book illustration for a 2-year-old. Gentle gouache and colored-pencil texture, "
         "warm pastel palette, rounded friendly shapes, clean and uncluttered. Objects drawn realistic and easy to "
         "recognize; the animals are cute. Light, airy outdoor garden backgrounds: pale sky, soft grass. "
         "No people, no humans anywhere. No scary elements: no sharp teeth, no big dark shadows, no dark backgrounds.")
CHARS = ("Characters, exactly as in the attached reference sheet: "
         "KITTEN = small orange tabby kitten with a long orange-and-cream striped tail. "
         "PIGLET = small pink piglet with a short curly pink tail. "
         "BUNNY = small white bunny with long ears, a round fluffy white cotton-ball tail, "
         "and a small yellow sun-shaped clip on one ear.")
LAYOUT = ("Horizontal children's picture book page, landscape 3:2. Full-bleed background extending to all edges. "
          "Keep the main subject in the central area, away from the edges. "
          "IMPORTANT COMPOSITION: seen from a little further away. The ground line is at about 65% of the image "
          "height and every animal and object rests on it. The bottom 30% of the image is ONLY plain, light, "
          "low-detail grass or ground: no animals, no objects, no flowers, no shadows. "
          "No text, no letters, no numbers, no watermark in the image.")
COVER_LAYOUT = ("Horizontal children's picture book cover, landscape 3:2. Full-bleed background extending to all edges. "
                "Keep the main subject in the central area. The top 28% of the image is empty plain pale sky for the "
                "book title. No text, no letters, no numbers, no watermark in the image.")
ODD = "Keep the left 10% of the image free of important details."
EVEN = "Keep the right 10% of the image free of important details."
HIDE = ("Only the tail is visible: the animal's head, body, ears and legs are completely hidden behind the object. "
        "The tail is large, bright and clearly visible, sticking out from the right side of the object.")

PAGES = {
    "00_cover": (ODD, "A big wooden crate standing on the grass in the center. From behind it stick out three different "
                      "tails side by side: a long orange striped kitten tail, a curly pink piglet tail, and a round fluffy "
                      "white bunny tail. The animals themselves are hidden behind the crate.", COVER_LAYOUT),
    "01_photo": (EVEN, "Left half: an empty white photo frame standing on the grass, propped on a small easel, blank light-cream "
                       "inside, nothing in it. Right half: the white BUNNY Xiao Qing standing on her hind legs, waving one "
                       "paw, looking toward the frame, smiling."),
    "02_intro": (EVEN, "No animals at all. A sunny garden lawn: on the left a round green bush, in the middle a wooden barrel, "
                       "on the right a terracotta pot of colorful flowers, spaced apart, all standing on the grass. Calm, "
                       "inviting, like the opening of a story."),
    "p1": (ODD, "A round green bush in the center of a garden. " + HIDE.replace("The tail", "The KITTEN's long orange striped tail")),
    "p2": (EVEN, "The same round green bush. The orange tabby KITTEN has stepped out from behind the bush and stands beside "
                 "it, smiling, tail held high, saying meow. The kitten is the largest, clearest thing in the picture."),
    "p3": (ODD, "A big wooden barrel standing on the grass in the center. " + HIDE.replace("The tail", "The PIGLET's short curly pink tail")),
    "p4": (EVEN, "The same wooden barrel. The pink PIGLET peeks out from beside the barrel, fully visible, laughing happily. "
                 "The piglet is the largest, clearest thing in the picture."),
    "p5": (ODD, "A big terracotta pot of colorful flowers standing on the grass in the center. From the right side of the pot "
                "sticks out a large round fluffy white cotton-ball bunny tail, and just above the pot rim the very tips of two "
                "long white bunny ears peek out. The rest of the bunny is hidden behind the pot."),
    "p6": (EVEN, "The same flower pot. The white BUNNY Xiao Qing, with the yellow sun clip on her ear, has hopped out from "
                 "behind the pot, mid-jump, joyful, ears up. The bunny is the largest, clearest thing in the picture."),
    "99_back": (EVEN, "The orange KITTEN, the pink PIGLET and the white BUNNY Xiao Qing curled up together asleep on a soft "
                      "blanket on the grass, peaceful afternoon nap, eyes closed, smiling."),
}

MASTER = ("Character reference sheet for a children's picture book, landscape 3:2 (1536x1024). Plain off-white background. "
          "Show three animals standing in a row, each front view, full body, same scale: "
          "1) a small orange tabby kitten with a long orange-and-cream striped tail curled up visibly; "
          "2) a small pink piglet with a short curly pink tail, turned slightly so the curly tail is visible; "
          "3) a small white bunny with long ears, a round fluffy white cotton-ball tail visible, and a small yellow "
          "sun-shaped clip on one ear. No people. No text, no labels.\nStyle: " + STYLE)


def codex(prompt, out, with_master=True):
    full = (f"Use your image generation tool to create ONE image, landscape 3:2 (1536x1024)"
            f"{', using the attached image only as the character reference' if with_master else ''}. "
            f"Then copy the generated PNG file to {out} in the current directory. Do nothing else.\n\n{prompt}")
    args = ["codex.cmd", "exec", "--skip-git-repo-check", "-m", MODEL, "-s", "workspace-write", "-C", BOOK]
    if with_master:
        args.append("--image=" + os.path.join(HERE, "master.png"))
    r = subprocess.run(args, cwd=BOOK, input=full, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    ok = os.path.exists(os.path.join(BOOK, out))
    print(("OK  " if ok else "FAIL"), out, "" if ok else (r.stdout[-600:] + r.stderr[-600:]), flush=True)
    return ok


def page(name):
    side, scene, *lay = PAGES[name]
    layout = lay[0] if lay else LAYOUT
    return codex(f"Scene: {scene}\n{CHARS}\nStyle: {STYLE}\nLayout: {layout} {side}", f"ai/raw/{name}.png")


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
    if sys.argv[1:] == ["master"]:
        codex(MASTER, "ai/master.png", with_master=False)
        sys.exit()
    names = sys.argv[1:] or list(PAGES)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(page, names))
