#!/usr/bin/env python3
"""Signal NON prouve : GET-ATH, plus de 2.5 buts.
Usage: python scan.py [--loop] [--max-minutes N]   (les autres arguments sont ignores)
Jeton du bot Telegram : TELEGRAM_TOKEN, sinon celui ecrit dans le code."""
import datetime, os, subprocess, sys, time
from collect import fetch, read_event, liste

CHAT_ID = os.environ.get("TELEGRAM_PRIVATE_ID", "7219903652")

def telegram(text):
    tok = os.environ.get("TELEGRAM_TOKEN") or "8152706388:AAHAHcZp39yuTyQg084rXbpChveWztlCPu0"
    if not tok:
        print("(Telegram non envoye : TELEGRAM_TOKEN absent)"); return
    r = subprocess.run(["curl", "-s", "-m", "20", "-X", "POST",
        "https://api.telegram.org/bot%s/sendMessage" % tok,
        "--data-urlencode", "chat_id=" + CHAT_ID,
        "--data-urlencode", "text=" + text], capture_output=True)
    print("Telegram :", "envoye" if b'"ok":true' in r.stdout else "ECHEC " + r.stdout.decode()[:200])

def events(rid):
    ev = fetch(rid)
    return [read_event(e) for e in ev] if ev else []

def message(rid, e, cote):
    etat = "✅ Cote conforme" if round(cote, 2) >= 3.30 else "⛔ Cote sous 3,30 : NE PAS MISER"
    return ("Signal non prouve\nRound %s\n⚽ %s vs %s\n🎯 Plus de 2.5 buts\n💰 Cote %.2f\n%s\n\n"
            "📌 Rappel :\n- cote 3,30 ou plus\n- mise fixe 50 FCFA\n- budget total 1 000 FCFA, sans recharge\n"
            "- jamais de rattrapage\n- note le resultat, bilan apres 96 signaux"
            % (rid, e["home"], e["away"], cote, etat))

def signaux(rid, evs, envoyes):
    for e in evs:
        if "minute" in e:          # match deja commence
            continue
        if (e["home"] == "GET" and e["away"] == "ATH" and e.get("over_2.5")
                and e["event_id"] not in envoyes):
            envoyes.add(e["event_id"])
            m = message(rid, e, e["over_2.5"])
            m += "\n✅ Cote conforme" if e["over_2.5"] >= 3.30 else "\n❌ Cote sous 3,30 : non conforme"
            print(m); telegram(m)

def main():
    a = sys.argv[1:]
    loop = "--loop" in a
    max_min = float(a[a.index("--max-minutes") + 1]) if "--max-minutes" in a else 340
    envoyes, t0, beat = set(), time.time(), 0
    while True:
        cache = {}
        def get(r):
            if r not in cache: cache[r] = events(r)
            return cache[r]
        ouverts = 0
        for rid in liste():
            evs = get(rid)
            if not any("odds_1" in e and "minute" not in e for e in evs):
                continue
            ouverts += 1
            signaux(rid, evs, envoyes)
            if ouverts >= 3: break
        if time.time() - beat > 600:
            beat = time.time()
            print(datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M UTC"),
                  "| rounds ouverts:", ouverts, "| signaux envoyes:", len(envoyes), flush=True)
        if not loop or time.time() - t0 > max_min * 60: break
        time.sleep(20)

if __name__ == "__main__":
    main()
