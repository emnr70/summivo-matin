#!/usr/bin/env python3
"""Envoie la banniere du jour dans Discord avec un webhook."""
import json, os, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Paris")
HEURE = 7


def main():
    url = os.environ.get("SUMMIVO_WEBHOOK", "").strip()
    if not url.startswith(("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/")):
        sys.exit("Secret SUMMIVO_WEBHOOK absent ou incorrect : colle l'URL du webhook Discord.")
    images = sorted((Path(__file__).resolve().parent / "bannieres").glob("*.png"))
    if not images:
        sys.exit("Dossier bannieres vide ou absent.")
    if os.environ.get("ATTENDRE") == "oui":
        now = datetime.now(ZONE)
        attente = (now.replace(hour=HEURE, minute=0, second=0, microsecond=0) - now).total_seconds()
        if 0 < attente < 3600:
            print(f"Attente de {attente / 60:.0f} min")
            time.sleep(attente)
    image = images[datetime.now(ZONE).toordinal() % len(images)]
    lim = uuid.uuid4().hex
    corps = {"flags": 4096, "allowed_mentions": {"parse": []},
             "attachments": [{"id": 0, "filename": image.name, "description": "Summivo daily motivation"}]}
    data = (f'--{lim}\r\nContent-Disposition: form-data; name="payload_json"\r\n'
            f'Content-Type: application/json\r\n\r\n{json.dumps(corps)}\r\n'
            f'--{lim}\r\nContent-Disposition: form-data; name="files[0]"; filename="{image.name}"\r\n'
            f'Content-Type: image/png\r\n\r\n').encode() + image.read_bytes() + f"\r\n--{lim}--\r\n".encode()
    for essai in range(4):
        req = urllib.request.Request(url, data=data, method="POST", headers={
            "Content-Type": "multipart/form-data; boundary=" + lim,
            "User-Agent": "DiscordBot (https://discord.com, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=60):
                print("Envoyée :", image.name)
                return
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                sys.exit(f"Discord a refusé l'envoi (erreur {e.code}). Vérifie le webhook.")
            time.sleep(10 * (essai + 1))
    sys.exit("Discord ne répond pas. Nouvel essai demain.")


if __name__ == "__main__":
    main()
