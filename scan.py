#!/usr/bin/env python3
"""Signaux de TEST (a noter sans miser) : 2 familles observees, NON validees.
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

def defaite_petit_score(prev, league, team):
    """True/False : l'equipe a perdu son match precedent avec 2 buts ou moins au total.
    None : ce match n'est pas encore termine."""
    for e in prev:
        if e["league"] == league and team in (e["home"], e["away"]):
            if e.get("minute", 0) < 90 or "ft_home" not in e or "ft_away" not in e:
                return None
            pour, contre = e["ft_home"], e["ft_away"]
            if team == e["away"]: pour, contre = contre, pour
            return pour < contre and pour + contre <= 2
    return False

def message(rid, e, pari, cote):
    return ("🧪 TEST, NE PAS MISER (famille non validee)\nRound %s\n⚽ %s vs %s\n🎯 %s\n💰 Cote %.2f"
            % (rid, e["home"], e["away"], pari, cote))

def signaux(rid, evs, prev, envoyes):
    for e in evs:
        if "minute" in e:          # match deja commence
            continue
        # Famille 1 : moins de 1,5 but, GRO a l'exterieur, domicile sort d'une petite defaite
        if e["away"] == "GRO" and "under_1.5" in e and (e["event_id"], 1) not in envoyes:
            if defaite_petit_score(prev, e["league"], e["home"]):
                envoyes.add((e["event_id"], 1))
                m = message(rid, e, "Moins de 1.5 but", e["under_1.5"]); print(m); telegram(m)
        # Famille 2 : victoire exterieure d'ELC, cote entre 7 et 10
        if e["away"] == "ELC" and 7 < e.get("odds_2", 0) <= 10 and (e["event_id"], 2) not in envoyes:
            envoyes.add((e["event_id"], 2))
            m = message(rid, e, "Victoire ELC (2)", e["odds_2"]); print(m); telegram(m)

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
            signaux(rid, evs, get(rid - 1), envoyes)
            if ouverts >= 3: break
        if time.time() - beat > 600:
            beat = time.time()
            print(datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M UTC"),
                  "| rounds ouverts:", ouverts, "| signaux envoyes:", len(envoyes), flush=True)
        if not loop or time.time() - t0 > max_min * 60: break
        time.sleep(20)

if __name__ == "__main__":
    main()
