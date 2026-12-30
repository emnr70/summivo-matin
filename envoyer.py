#!/usr/bin/env python3
"""Envoie la banniere du jour dans Discord avec un webhook, puis une petite phrase."""
import json, os, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Paris")
HEURE = 7

PHRASE = (
    "-# 🇬🇧 *We mostly speak English here so everyone can understand each other. "
    "You're welcome to chat in French too, as long as nobody feels left out.*\n"
    "-# 🇫🇷 *Ici, on parle surtout anglais pour que tout le monde se comprenne. "
    "Vous pouvez aussi discuter en français, l'essentiel est que personne ne se sente exclu.*"
)


def poster(url, data, type_contenu):
    """Envoie un message a Discord, avec 4 essais."""
    for essai in range(4):
        req = urllib.request.Request(url, data=data, method="POST", headers={
            "Content-Type": type_contenu,
            "User-Agent": "DiscordBot (https://discord.com, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=60):
                return
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                sys.exit(f"Discord a refusé l'envoi (erreur {e.code}). Vérifie le webhook.")
            time.sleep(10 * (essai + 1))
    sys.exit("Discord ne répond pas.")


def main():
    url = os.environ.get("SUMMIVO_WEBHOOK", "").strip()
    if not url.startswith(("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/")):
        sys.exit("Secret SUMMIVO_WEBHOOK absent ou incorrect : colle l'URL du webhook Discord.")
    images = sorted((Path(__file__).resolve().parent / "bannieres").glob("*.png"))
    if not images:
        sys.exit("Dossier bannieres vide ou absent.")
    automatique = os.environ.get("ATTENDRE") == "oui"
    if automatique:
        now = datetime.now(ZONE)
        attente = (now.replace(hour=HEURE, minute=0, second=0, microsecond=0) - now).total_seconds()
        if 0 < attente < 3600:
            print(f"Attente de {attente / 60:.0f} min")
            time.sleep(attente)
        numero = datetime.now(ZONE).toordinal()
    else:
        numero = int(time.time())
    image = images[numero % len(images)]

    lim = uuid.uuid4().hex
    corps = {"flags": 4096, "allowed_mentions": {"parse": []},
             "attachments": [{"id": 0, "filename": image.name, "description": "Summivo daily motivation"}]}
    data = (f'--{lim}\r\nContent-Disposition: form-data; name="payload_json"\r\n'
            f'Content-Type: application/json\r\n\r\n{json.dumps(corps)}\r\n'
            f'--{lim}\r\nContent-Disposition: form-data; name="files[0]"; filename="{image.name}"\r\n'
            f'Content-Type: image/png\r\n\r\n').encode() + image.read_bytes() + f"\r\n--{lim}--\r\n".encode()
    poster(url, data, "multipart/form-data; boundary=" + lim)
    print("Envoyée :", image.name)

    # Si la phrase echoue, on ne plante pas : sinon l'image serait renvoyee.
    try:
        time.sleep(2)
        texte = {"content": PHRASE, "flags": 4096, "allowed_mentions": {"parse": []}}
        poster(url, json.dumps(texte).encode(), "application/json")
        print("Phrase envoyée")
    except (SystemExit, Exception) as e:
        print("Image envoyée, mais pas la phrase :", e)


if __name__ == "__main__":
    main()
