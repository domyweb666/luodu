"""用 Codex CLI 產《小晴的小鴨》內頁圖。用法：python ai/gen.py [檔名 ...]（不給就全部）"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.dirname(HERE)

STYLE = ("Soft children's picture book illustration for a 2-year-old. Gentle gouache and colored-pencil texture, "
         "warm pastel palette, rounded friendly shapes, clean and uncluttered. Objects drawn realistic and easy to "
         "recognize; the character is cute. Light, airy backgrounds, plain wall and a single floor line. "
         "No scary elements: no sharp corners, no big dark shadows, no dark backgrounds.")
CHAR = ("The girl is Xiao Qing, exactly as in the attached character reference sheet: a 2-year-old East Asian toddler, "
        "short dark-brown bob with straight bangs, small yellow sun-shaped hair clip, rosy cheeks, light sky-blue "
        "short-sleeved polka-dot dress with white round collar, barefoot. Draw only ONE girl.")
DUCK = "The duck is a classic bright-yellow rubber duck with an orange beak."
LAYOUT = ("Horizontal children's picture book page, landscape 3:2. Full-bleed background extending to all edges. "
          "Keep the main subject and all faces in the central area, away from the edges. "
          "IMPORTANT COMPOSITION: draw the scene small, seen from a little further away. The floor line where the wall meets "
          "the floor is at about 65% of the image height. The girl's feet and the bottoms of all objects rest on that line, "
          "so the girl is only about half of the image height tall. The bottom 30% of the image is ONLY empty, plain, "
          "light floor: no feet, no legs, no objects, no shadows, no toys. "
          "No text, no letters, no numbers, no watermark in the image.")
ODD = "Keep the left 10% of the image free of important details."
EVEN = "Keep the right 10% of the image free of important details."

PAGES = {
    "00_cover": (ODD, "BOOK COVER, close-up: Xiao Qing seen from the knees up, large, filling the middle and lower part of "
                      "the image, hugging a big yellow rubber duck to her chest with both arms, big happy smile, a few soap "
                      "bubbles floating around. Pale warm-yellow plain background. The top 28% of the image is empty plain "
                      "background for the book title; her head starts below that.", "cover"),
    "01_photo": (EVEN, "Left half: an empty white photo frame hanging on a pale blue wall, blank light-cream inside, nothing in it. "
                       "Right half: Xiao Qing standing, waving one hand, looking toward the frame, smiling."),
    "p1": (ODD, "Xiao Qing standing holding a folded pink bath towel in both hands, looking at the reader with a small "
                "round 'oh?' mouth, puzzled. A window on the wall to the right. No duck anywhere in the picture."),
    "p2": (EVEN, "A woven toy basket on the floor right of center, with a red ball and wooden blocks inside, no duck. "
                 "Xiao Qing on the left, leaning toward the basket and pointing into it, looking at it."),
    "p3": (ODD, "A small wooden cabinet with its door wide open, shelves of neatly folded towels inside, no duck. "
                "Xiao Qing on the left side pointing at the open cabinet, looking into it."),
    "p4": (EVEN, "A child's bed seen from the side, a pink polka-dot blanket lifted up at one corner showing the empty "
                 "white sheet underneath, no duck. Xiao Qing on the left pointing at the lifted blanket."),
    "p5": (ODD, "A hallway. On the right side, an open bathroom doorway with pale blue tiles; inside, very close to the "
                "doorway, a white bathtub whose rim is at the height of the girl's waist, and a CLEARLY VISIBLE bright "
                "yellow rubber-duck tail, as big as the girl's hand, sticking up above the tub rim (just the pointed tail, "
                "the duck's head and body hidden inside the tub). Xiao Qing in the left-center of the hallway, both palms up in a shrug, 'where is it?' expression, face and eyes "
                "turned to the right. At the far right edge of the image, through a bathroom doorway with pale tiles, "
                "the edge of a white bathtub is visible with only the small yellow tail tip of the rubber duck poking up "
                "above the rim. Only the tail tip, the duck's head and body are hidden."),
    "p6": (EVEN, "Bathroom with pale tiles. A white bathtub full of soap bubbles, a BIG yellow rubber duck (the largest, "
                 "most eye-catching thing in the picture, about as big as the girl's head and body together) floating proudly "
                 "on top of the bubbles. Xiao Qing on the left clapping her hands, laughing, looking at the duck."),
    "99_back": (EVEN, "No girl in this picture. The yellow rubber duck sitting alone on a round mint-green bath mat in the "
                      "middle of the floor, a few soap bubbles around. Calm and simple."),
}


COVER_LAYOUT = ("Horizontal children's picture book cover, landscape 3:2. Full-bleed background extending to all edges. "
                "Keep the girl and her face in the central area, away from the left and right edges. "
                "No text, no letters, no numbers, no watermark in the image.")


def run(name):
    side, scene, *kind = PAGES[name]
    layout = COVER_LAYOUT if kind else LAYOUT
    out = f"ai/raw/{name}.png"
    prompt = (f"Use your image generation tool to create ONE image, landscape 3:2 (1536x1024), using the attached image "
              f"only as the character reference. Then copy the generated PNG file to {out} in the current directory. "
              f"Do nothing else.\n\nScene: {scene}\n{CHAR}\n{DUCK}\nStyle: {STYLE}\nLayout: {layout} {side}")
    r = subprocess.run(["codex.cmd", "exec", "--skip-git-repo-check", "-m", "gpt-5.6-terra", "-s", "workspace-write",
                        "-C", BOOK, "--image=" + os.path.join(HERE, "master.png")],
                       cwd=BOOK, input=prompt, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    ok = os.path.exists(os.path.join(BOOK, out))
    print(("OK  " if ok else "FAIL"), name, "" if ok else r.stdout[-800:] + r.stderr[-800:], flush=True)
    return ok


if __name__ == "__main__":
    names = sys.argv[1:] or list(PAGES)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(run, names))
