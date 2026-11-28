"""用 Codex CLI 產《小熊的紅雨傘》的圖。
用法：python ai/gen.py master        → 先產角色母版 ai/master.png（參考 ai/friends_ref.png 的三隻）
      python ai/gen.py [檔名 ...]     → 產內頁（不給就全部），輸出到 ai/raw/
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.dirname(HERE)
MODEL = "gpt-5.6-terra"

STYLE = ("Soft fairy-tale children's picture book illustration for a 2-year-old. Gentle gouache and colored-pencil "
         "texture, warm pastel palette, rounded friendly shapes, clean and uncluttered, a little magical glow. "
         "Objects drawn realistic and easy to recognize; the animals are cute. "
         "No people, no humans anywhere. No scary elements: no lightning, no big dark shadows, no dark backgrounds, "
         "rain is light and gentle.")
CHARS = ("Characters, exactly as in the attached reference sheet: "
         "BEAR CUB = small light-brown bear cub in a yellow raincoat and yellow rain boots; "
         "RED UMBRELLA = a plain bright-red umbrella with a curved wooden handle; "
         "BUNNY = small white bunny with long ears, round fluffy tail, small yellow sun-shaped clip on one ear; "
         "KITTEN = small orange tabby kitten with a long striped tail; "
         "PIGLET = small pink piglet with a curly pink tail.")
GROUND = ("IMPORTANT COMPOSITION: seen from a little further away. The ground line is at about 60% of the image height "
          "and every character and object rests on it. The bottom 35% of the image is ONLY plain, light, low-detail "
          "ground or path: no characters, no objects, no flowers, no puddles, no shadows.")
SKY = ("IMPORTANT COMPOSITION: the characters are in the upper 60% of the image. The bottom 35% of the image is ONLY "
       "plain, light, low-detail sky or soft pale clouds: no characters, no objects.")
LAYOUT = ("Horizontal children's picture book page, landscape 3:2. Full-bleed background extending to all edges. "
          "Keep the main subject in the central area, away from the edges. "
          "No text, no letters, no numbers, no watermark in the image.")
COVER = ("Horizontal children's picture book cover, landscape 3:2. Full-bleed background extending to all edges. "
         "The characters are large and fill the middle and lower part of the image. The top 28% of the image is empty "
         "plain pale sky for the book title. No text, no letters, no numbers, no watermark in the image.")
ODD = "Keep the left 10% of the image free of important details."
EVEN = "Keep the right 10% of the image free of important details."


def hide(what):
    return (f"From behind it, on its right side, sticks out ONLY {what}, large, bright and clearly visible "
            "(about as big as the bear's head). The rest of that animal is completely hidden.")


PAGES = {
    "00_cover": (ODD, COVER, "The BEAR CUB standing in a gentle forest rain under the RED UMBRELLA, smiling, a few tiny "
                             "magical sparkles around the umbrella's edge."),
    "p1": (EVEN, GROUND, "Once upon a time: a small cozy wooden cottage in a rainy forest, warm light glowing in the window. "
                         "Gentle rain falling. No animals visible outside."),
    "p2": (ODD, GROUND, "The BEAR CUB walking along a forest path under the RED UMBRELLA, looking to the right. On the right, a "
                        "huge green leaf on the ground like a little roof. " + hide("two wet white long bunny ears poking up from under the leaf")),
    "p3": (EVEN, GROUND, "The BEAR CUB and the BUNNY standing together under the RED UMBRELLA, the bunny snuggling close, "
                         "happy. The huge green leaf beside them."),
    "p4": (ODD, GROUND, "The BEAR CUB and the BUNNY under the RED UMBRELLA, which is glowing with magical sparkles and has "
                        "just grown a bit bigger. On the right, a tree stump. " + hide("a long orange striped kitten tail")),
    "p5": (EVEN, GROUND, "The BEAR CUB, BUNNY and KITTEN together under the bigger RED UMBRELLA, the kitten has just hopped in, "
                         "everyone smiling."),
    "p6": (ODD, GROUND, "The BEAR CUB, BUNNY and KITTEN under the RED UMBRELLA, glowing with sparkles and growing even bigger. "
                        "On the right, a round green bush. " + hide("a short curly pink piglet tail")),
    "p7": (EVEN, GROUND, "The PIGLET running happily into the shade of the big RED UMBRELLA, joining the BEAR CUB, BUNNY and "
                         "KITTEN. All four together, cheerful."),
    "p8": (ODD, GROUND, "A HUGE RED UMBRELLA, as big as a small tent, sheltering all four friends (BEAR CUB, BUNNY, KITTEN, "
                        "PIGLET). A breeze starts: leaves swirling to the right, the animals' fur and ears blowing, "
                        "everyone looking up curiously, not scared."),
    "p9": (EVEN, SKY, "The huge RED UMBRELLA floating up into a soft pale sky, carrying all four friends who hold on to the "
                      "curved handle and to each other, laughing with joy, legs dangling. Treetops visible far below on the left."),
    "p10": (ODD, SKY, "View from high up: the four friends floating under the huge RED UMBRELLA, flying toward the right, "
                      "over a green forest and a winding blue river far below. Light clouds."),
    "p11": (EVEN, SKY, "The rain has stopped. A big bright rainbow arcs across a clear pastel sky. The four friends sit "
                       "happily on top of the rainbow, the RED UMBRELLA resting beside them."),
    "p12": (ODD, GROUND, "The four friends sliding down the rainbow like a slide, one after another, cheering. The rainbow ends "
                         "at the small cozy wooden cottage on the right side of the ground."),
    "p13": (EVEN, GROUND, "In front of the small cozy wooden cottage: the BUNNY, KITTEN and PIGLET hugging the BEAR CUB warmly. "
                          "The RED UMBRELLA, now small again, leans against the door. Soft evening sunshine."),
    "99_back": (EVEN, GROUND, "No animals. The small RED UMBRELLA leaning against the wooden door of the cozy cottage, one tiny "
                              "magical star twinkling at its tip. Calm and simple."),
}

MASTER = ("Character reference sheet for a children's picture book, landscape 3:2 (1536x1024). Plain off-white background. "
          "Show, in a row, front view, full body, same scale: "
          "1) a NEW character: a small light-brown bear cub in a yellow raincoat and yellow rain boots, holding a plain "
          "bright-red umbrella with a curved wooden handle (umbrella open); "
          "2) the white bunny, 3) the orange tabby kitten, 4) the pink piglet - these three EXACTLY as in the attached "
          "reference image (same faces, colors, the bunny's yellow sun clip). No people. No text, no labels.\nStyle: " + STYLE)


def codex(prompt, out, ref):
    full = (f"Use your image generation tool to create ONE image, landscape 3:2 (1536x1024), using the attached image "
            f"only as the character reference. Then copy the generated PNG file to {out} in the current directory. "
            f"Do nothing else.\n\n{prompt}")
    args = ["codex.cmd", "exec", "--skip-git-repo-check", "-m", MODEL, "-s", "workspace-write", "-C", BOOK,
            "--image=" + os.path.join(HERE, ref)]
    r = subprocess.run(args, cwd=BOOK, input=full, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    ok = os.path.exists(os.path.join(BOOK, out))
    err = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l][-1:] if not ok else []
    print(("OK  " if ok else "FAIL"), out, *err, flush=True)
    return ok


def page(name):
    side, comp, scene = PAGES[name]
    layout = comp if comp is COVER else LAYOUT + " " + comp
    return codex(f"Scene: {scene}\n{CHARS}\nStyle: {STYLE}\nLayout: {layout} {side}", f"ai/raw/{name}.png", "master.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["master"]:
        codex(MASTER, "ai/master.png", "friends_ref.png")
        sys.exit()
    names = sys.argv[1:] or list(PAGES)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(page, names))
