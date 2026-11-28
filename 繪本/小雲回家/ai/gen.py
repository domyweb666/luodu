"""用 Codex CLI 產《小雲回家》的圖。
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

STYLE = ("Soft fairy-tale children's picture book illustration for a 2-year-old. Gentle gouache and colored-pencil "
         "texture, warm pastel palette, rounded friendly shapes, clean and uncluttered, a little magical glow. "
         "The animals and the cloud are cute. No people, no humans anywhere. No scary elements: no lightning, "
         "no big dark shadows, no dark backgrounds; crying is shown as gentle sad, never distressing.")
CHARS = ("Characters, exactly as in the attached reference sheet: "
         "LITTLE CLOUD = a small soft white fluffy cloud with a sweet round face (big dark eyes, pink cheeks), "
         "when crying her tears fall as a few tiny light-blue raindrops below her; "
         "MAMA CLOUD = a big soft white cloud with the same kind face, gentle smile; "
         "ELEPHANT = small pale blue-gray baby elephant with big round ears and a long curled trunk; "
         "FAWN = small light-brown baby deer with white spots; "
         "SQUIRREL = small reddish-brown squirrel with a big fluffy tail; "
         "FROG = small bright-green frog with big round eyes.")
GROUND = ("IMPORTANT COMPOSITION: seen from a little further away. The ground line is at about 60% of the image height "
          "and every animal rests on it. The bottom 35% of the image is ONLY plain, light, low-detail meadow grass: "
          "no animals, no objects, no flowers, no puddles, no shadows.")
SKY = ("IMPORTANT COMPOSITION: the characters are in the upper 60% of the image. The bottom 35% of the image is ONLY "
       "plain, light, low-detail sky or soft pale distant treetops: no characters, no objects.")
LAYOUT = ("Horizontal children's picture book page, landscape 3:2. Full-bleed background extending to all edges. "
          "Keep the main subject in the central area, away from the edges. "
          "No text, no letters, no numbers, no watermark in the image.")
COVER = ("Horizontal children's picture book cover, landscape 3:2. Full-bleed background extending to all edges. "
         "The top 28% of the image is empty plain pale sky for the book title. "
         "No text, no letters, no numbers, no watermark in the image.")
ODD = "Keep the left 10% of the image free of important details."
EVEN = "Keep the right 10% of the image free of important details."

PAGES = {
    "00_cover": (ODD, COVER, "The LITTLE CLOUD, large, smiling happily in a blue sky in the middle of the image. Below, "
                             "at the bottom of the image, the edge of a green forest meadow where the ELEPHANT, FAWN, SQUIRREL "
                             "and FROG look up and wave at her."),
    "p1": (EVEN, SKY, "Once upon a time: a wide gentle blue sky. EXACTLY TWO clouds with faces: the MAMA CLOUD on the upper left, "
                      "very big (about three times the size of the little one), and the LITTLE CLOUD in the center, small and "
                      "happy. Any other clouds are plain wisps without faces. A green forest far below at the very bottom edge."),
    "p2": (ODD, SKY, "The LITTLE CLOUD being blown by a breeze toward the right, already half out of the picture at the right "
                     "edge, looking surprised. Little wind swirls. The rest of the sky is empty."),
    "p3": (EVEN, GROUND, "The LITTLE CLOUD has landed and sits on the meadow grass at the edge of a forest, crying softly, a "
                         "few tiny light-blue raindrops falling from her. No other animals yet."),
    "p4": (ODD, GROUND, "ONLY TWO characters: the FAWN jumping high in the air on the left, and the LITTLE CLOUD sitting low "
                        "on the grass on the right, still sad with a few tiny raindrops. No other cloud with a face, no other "
                        "animals. Plain pale sky."),
    "p5": (EVEN, GROUND, "The LITTLE CLOUD still crying, tiny light-blue raindrops falling on the FAWN's head; the fawn looks "
                         "up, a little wet and puzzled."),
    "p6": (ODD, GROUND, "The SQUIRREL spinning around in a circle, holding its big fluffy tail, in front of the LITTLE CLOUD. "
                        "Little motion swirls. The cloud still looks sad."),
    "p7": (EVEN, GROUND, "ONLY THREE characters: the LITTLE CLOUD sitting low near the grass, still crying, tiny raindrops "
                         "falling on the SQUIRREL whose big tail is wet and droopy, and the FAWN beside it. No other cloud with "
                         "a face, no elephant, no frog. Plain pale sky."),
    "p8": (ODD, GROUND, "The FROG making a silly funny face (tongue out, eyes crossed, cheeks puffed) in front of the LITTLE "
                        "CLOUD. The cloud still looks sad."),
    "p9": (EVEN, GROUND, "The LITTLE CLOUD still crying, raindrops falling. The FAWN, SQUIRREL and FROG sit together in a row "
                         "on the grass, worried, chins in paws."),
    "p10": (ODD, GROUND, "The ELEPHANT gently hugging the LITTLE CLOUD with its trunk curled around her and its ears soft, "
                         "asking her kindly. The cloud's tears have almost stopped. The other three watch from the side."),
    "p11": (EVEN, GROUND, "EXACTLY TWO clouds with faces. The LITTLE CLOUD (small) sits low just above the grass among the "
                          "ELEPHANT, FAWN, SQUIRREL and FROG, nodding and looking up. At the top of the image, high in the sky, "
                          "the MAMA CLOUD, very big (three times the little cloud), looking down lovingly. Everyone looks up."),
    "p12": (ODD, GROUND, "The ELEPHANT, FAWN, SQUIRREL and FROG all blowing upward together with puffed cheeks, the elephant "
                         "blowing hard through its raised trunk. The LITTLE CLOUD rising up into the air above them, "
                         "smiling, little wind swirls."),
    "p13": (EVEN, GROUND, "Up in the sky, the LITTLE CLOUD snuggling happily against the MAMA CLOUD, both smiling. A bright "
                          "rainbow arcs across the sky. Below on the meadow, the ELEPHANT, FAWN, SQUIRREL and FROG wave."),
    "99_back": (EVEN, SKY, "Night sky in soft pastel navy-lavender (not dark): the MAMA CLOUD and the LITTLE CLOUD sleeping "
                           "peacefully side by side, eyes closed, a few small twinkling stars and a crescent moon."),
}

MASTER = ("Character reference sheet for a children's picture book, landscape 3:2 (1536x1024). Plain off-white background. "
          "Show all six characters, full body, front view, clearly separated, no overlap: top row the two clouds "
          "(MAMA CLOUD large, LITTLE CLOUD small); bottom row the four animals in a line (ELEPHANT, FAWN, SQUIRREL, FROG). "
          "No text, no labels.\n" + CHARS.replace("exactly as in the attached reference sheet", "to design") +
          "\nStyle: " + STYLE)


def codex(prompt, out, ref=None):
    full = (f"Use your image generation tool to create ONE image, landscape 3:2 (1536x1024)"
            f"{', using the attached image only as the character reference' if ref else ''}. "
            f"Then copy the generated PNG file to {out} in the current directory. Do nothing else.\n\n{prompt}")
    args = ["codex.cmd", "exec", "--skip-git-repo-check", "-m", MODEL, "-s", "workspace-write", "-C", BOOK]
    if ref:
        args.append("--image=" + os.path.join(HERE, ref))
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
    os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
    if sys.argv[1:] == ["master"]:
        codex(MASTER, "ai/master.png")
        sys.exit()
    names = sys.argv[1:] or list(PAGES)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(page, names))
