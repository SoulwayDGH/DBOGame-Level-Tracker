import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.dbogame.com.br/characterprofile.php?name="
CHARACTERS = [
    "Observador",
    "Satoshi Nakamoto",
    "Senju Akashi",
    "galaxy",
    "CaRaCu",
]
STATE_FILE = Path("data/state.json")
WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DBOGameLevelTracker/1.0; personal project)"
}

def get_profile(name):
    url = BASE_URL + quote(name)
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)

    # Detect pages that do not contain a character profile.
    if name.casefold() not in text.casefold() or "Skills" not in text:
        raise ValueError(f"Perfil não encontrado ou estrutura inesperada: {name}")

    level_match = re.search(r"Level:\s*\|?\s*([\d,]+)", text)
    exp_match = re.search(r"Experi[eê]ncia:\s*\|?\s*([\d,]+)", text, re.I)
    vocation_match = re.search(r"Voca[cç][aã]o:\s*\|?\s*(.*?)(?=\s+Vida:)", text, re.I)
    health_match = re.search(r"Vida:\s*\|?\s*([\d,]+\s*/\s*[\d,]+)", text, re.I)
    mana_match = re.search(r"Mana:\s*\|?\s*([\d,]+\s*/\s*[\d,]+)", text, re.I)

    if not level_match:
        raise ValueError(f"Não consegui ler o level de {name}")

    level = int(level_match.group(1).replace(",", ""))
    experience = int(exp_match.group(1).replace(",", "")) if exp_match else None
    vocation = vocation_match.group(1).strip() if vocation_match else "Não informada"
    health = health_match.group(1).replace(" ", "") if health_match else "Não informado"
    mana = mana_match.group(1).replace(" ", "") if mana_match else "Não informado"

    # Death list entries shown by the public character page.
    death_pattern = re.compile(
        r"(\d{1,2}\s+[A-Za-z]+\s+\d{4}\s+\(\d{2}:\d{2}\))"
        r"\s*\|\s*Morto no n[ií]vel\s*(\d+)\s*by\s*(.*?)(?="
        r"\s+\d{1,2}\s+[A-Za-z]+\s+\d{4}\s+\(\d{2}:\d{2}\)|$)",
        re.I,
    )
    deaths = []
    for match in death_pattern.finditer(death_text):
        deaths.append({
            "date": match.group(1).strip(),
            "level": int(match.group(2)),
            "cause": match.group(3).strip(),
        })

    return {
        "name": name,
        "url": url,
        "level": level,
        "experience": experience,
        "vocation": vocation,
        "health": health,
        "mana": mana,
        "deaths": deaths,
    }

def send_discord(title, description, color=0x5865F2):
    if not WEBHOOK:
        print("AVISO: DISCORD_WEBHOOK_URL não configurado; mensagem não enviada.")
        return
    payload = {
        "embeds": [{
            "title": title,
            "description": description[:4000],
            "color": color,
            "footer": {"text": "DBOGame Level Tracker"},
        }]
    }
    response = requests.post(WEBHOOK, json=payload, timeout=20)
    response.raise_for_status()

def load_state():
    if not STATE_FILE.exists():
        return {}
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

def main():
    state = load_state()
    changed = False

    for name in CHARACTERS:
        try:
            current = get_profile(name)
            previous = state.get(name)

            if previous is None:
                print(f"[BASELINE] {name}: level {current['level']}; histórico inicial salvo.")
                # First run establishes a baseline and does not send old deaths.
                current["known_deaths"] = [
                    f"{d['date']}|{d['level']}|{d['cause']}" for d in current["deaths"]
                ]
            else:
                if current["level"] > previous.get("level", current["level"]):
                    send_discord(
                        f"🎉 {name} subiu de level!",
                        f"**Level anterior:** {previous['level']}\n"
                        f"**Novo level:** {current['level']}\n"
                        f"**Vocação:** {current['vocation']}\n"
                        f"[Ver personagem]({current['url']})",
                        0x57F287,
                    )
                elif current["level"] < previous.get("level", current["level"]):
                    print(f"[INFO] {name}: level caiu; possível reborn/reset ou alteração no site.")

                known = set(previous.get("known_deaths", []))
                newly_seen = []
                for death in current["deaths"]:
                    key = f"{death['date']}|{death['level']}|{death['cause']}"
                    if key not in known:
                        newly_seen.append(death)
                        known.add(key)

                for death in reversed(newly_seen):
                    send_discord(
                        f"💀 Nova morte: {name}",
                        f"**Data:** {death['date']}\n"
                        f"**Level da morte:** {death['level']}\n"
                        f"**Causa:** {death['cause']}\n"
                        f"[Ver personagem]({current['url']})",
                        0xED4245,
                    )

                current["known_deaths"] = list(known)

            # Keep a compact level/experience timeline.
            history = (previous or {}).get("history", [])
            snapshot = {
                "checked_at_utc": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
                "level": current["level"],
                "experience": current["experience"],
            }
            if not history or history[-1]["level"] != snapshot["level"] or history[-1]["experience"] != snapshot["experience"]:
                history.append(snapshot)
            current["history"] = history[-500:]
            state[name] = current
            changed = True
            print(f"[OK] {name}: level {current['level']} | {current['vocation']} | {len(current['deaths'])} mortes")
        except Exception as exc:
            print(f"[ERRO] {name}: {exc}")

        time.sleep(2)  # Be polite to the game website.

    if changed:
        save_state(state)

if __name__ == "__main__":
    main()
