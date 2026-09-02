#!/usr/bin/env python3
"""Kortstokken til ordtreningen (spaced repetition).

Kortene ligger i deck.json ved siden av denne filen, saa nye ord eller
rettelser krever bare en endring i datafilen -- ingen kodeendring. Se
README for formatet.

Innholdet er hentet fra de samme verifiserte oppforingene som
glossary.json, ikke fra maskinoversettelse: et feil kort er verre enn
ingen kort, siden spaced repetition driller det aktivt inn til brukeren
husker det.

Selve planleggingen (naar hvert kort skal repeteres) ligger i
nettleseren, som resten av tilstanden i appen -- serveren leverer bare
kortene.
"""

import json
import os

DECK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck.json")

# Feltene et kort maa ha for aa kunne vises: teksten paa tsjetsjensk, og
# en oversettelse for hvert sprak i sprakbryteren.
REQUIRED_FIELDS = ("id", "che", "no", "en")


def load_deck(path: str = DECK_PATH) -> list:
    """Leser deck.json og returnerer kortene. En manglende eller odelagt
    fil skal ikke ta ned appen -- da kjorer vi bare videre uten kortstokk
    (ordtrenings-modusen sier fra om at den er tom)."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        print(f"Fant ingen kortstokk ({path}) -- fortsetter uten den.")
        return []
    except (OSError, ValueError) as e:
        print(f"Kunne ikke lese kortstokken ({path}): {e} -- fortsetter uten den.")
        return []

    cards = raw.get("cards") if isinstance(raw, dict) else None
    if not isinstance(cards, list):
        print(f"Kortstokken ({path}) har feil format -- fortsetter uten den.")
        return []

    # Id-en er nokkelen repetisjons-planen lagres under i nettleseren, saa
    # to kort med samme id ville delt plan. Beholder det forste og hopper
    # over resten istedenfor aa la dem overskrive hverandre stille.
    valid = []
    seen = set()
    for card in cards:
        if not isinstance(card, dict):
            continue
        if any(not isinstance(card.get(field), str) or not card[field].strip() for field in REQUIRED_FIELDS):
            print(f"Hopper over et kort i {path} som mangler felt: {card}")
            continue
        entry = {field: card[field].strip() for field in REQUIRED_FIELDS}
        if entry["id"] in seen:
            print(f"Hopper over kortet '{entry['id']}' i {path} -- id-en er brukt fra for.")
            continue

        category = card.get("category")
        entry["category"] = category.strip() if isinstance(category, str) else ""
        seen.add(entry["id"])
        valid.append(entry)

    return valid


DECK = load_deck()
