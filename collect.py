import csv, os, re, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("GAME_URL") or "https://spribe.co/games/aviator"
SELECTOR = os.environ.get("SELECTOR", ".payouts-block .payout")  # à vérifier avec F12
DURATION = int(os.environ.get("DURATION", 5 * 3600 + 1800))
OUT = "data/rounds.csv"

def read_history(page):
    # Le jeu est dans une iframe : on cherche dans toutes les frames
    for frame in page.frames:
        try:
            texts = frame.locator(SELECTOR).all_inner_texts()
        except Exception:
            continue
        if texts:
            return [float(re.sub(r"[^\d.]", "", t)) for t in texts if re.search(r"\d", t)]
    return []

def open_demo(page):
    page.goto(URL, timeout=90000)
    # Confirmation d'âge éventuelle, puis bouton de la démo (peut ouvrir un onglet)
    for label in (r"^(yes|i am|i'm|confirm).*", r"play demo", r"^(yes|i am|i'm|confirm).*"):
        try:
            page.get_by_text(re.compile(label, re.I)).first.click(timeout=10000)
            page.wait_for_timeout(5000)
            page = page.context.pages[-1]
        except Exception:
            pass
    return page

def new_items(old, cur):
    # Liste du plus récent au plus ancien ; retourne (nouveaux, trou)
    for k in range(len(cur)):
        n = min(len(cur) - k, len(old))
        if n >= 5 and cur[k:k + n] == old[:n]:
            return cur[:k], False
    return cur[:1], True

def save(values, gap):
    os.makedirs("data", exist_ok=True)
    exists = os.path.exists(OUT)
    now = datetime.now(ZoneInfo("Africa/Douala")).isoformat(timespec="seconds")
    with open(OUT, "a", newline="") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["heure_observee", "cote", "trou_avant"])
        for v in reversed(values):
            w.writerow([now, v, int(gap)])

def push():
    if not os.environ.get("GITHUB_ACTIONS") or not os.path.exists(OUT):
        return
    subprocess.run(["git", "add", OUT])
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode:
        subprocess.run(["git", "commit", "-m", "cotes"])
        subprocess.run("git pull --rebase && git push", shell=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context()
    page = open_demo(ctx.new_page())
    start = last_push = last_seen = time.time()
    old, first = [], True
    while time.time() - start < DURATION:
        cur = read_history(page)
        if cur and cur != old:
            if old:
                values, gap = new_items(old, cur)
                if values:
                    save(values, gap or first)
                    first = False
                    print(values, flush=True)
            old, last_seen = cur, time.time()
        if time.time() - last_seen > 300:
            page.screenshot(path="debug.png")
            for other in ctx.pages[1:]:
                other.close()
            page = open_demo(ctx.pages[0])
            old = []
            last_seen, first = time.time(), True
        if time.time() - last_push > 900:
            push()
            last_push = time.time()
        time.sleep(1)
    push()
    browser.close()
