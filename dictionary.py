#!/usr/bin/env python3
"""Kombinerte, verifiserte ordbok-oppforinger til Ordbok-visningen (issue #26).

Slaar sammen deck.DECK (som allerede har che/no/en/category) og
glossary.GLOSSARY (som bare har kildefrase -> tsjetsjensk, uten kategori,
og separat per sprak) til en enkelt, de-duplisert liste. Kun verifisert
innhold -- aldri maskinoversettelse -- samme prinsipp som resten av appens
laerings-moduser.

Bygges en gang ved oppstart, akkurat som deck.DECK og grammar.TOPICS:
innholdet er statisk og likt for alle, saa serveren trenger bare levere
den ferdige listen.
"""

import deck
import glossary


def _build_entries() -> list:
    entries = []
    seen = set()

    # Kortstokken forst -- den har allerede category, og er den kilden vi
    # stoler mest paa naar samme tsjetsjenske tekst finnes begge steder.
    for card in deck.DECK:
        key = glossary.normalize(card["che"])
        if key in seen:
            continue
        seen.add(key)
        entries.append({
            "che": card["che"],
            "no": card["no"],
            "en": card["en"],
            "category": card["category"],
        })

    # Ordlisten er strukturert motsatt vei (kildefrase -> tsjetsjensk), og
    # norsk/engelsk ligger i hver sin, uavhengige tabell. For en oppforing
    # ordlisten har som kortstokken mangler: par den norske kildefrasen med
    # den forste engelske kildefrasen som peker til akkurat samme
    # tsjetsjenske tekst (om noen), saa oppforingen far begge sprak naar
    # det er mulig.
    en_by_che = {}
    for source, che in glossary.GLOSSARY.get("en", {}).items():
        en_by_che.setdefault(glossary.normalize(che), source)

    for source, che in glossary.GLOSSARY.get("no", {}).items():
        key = glossary.normalize(che)
        if key in seen:
            continue
        seen.add(key)
        entries.append({
            "che": che,
            "no": source,
            "en": en_by_che.get(key, ""),
            "category": "",
        })

    # Til slutt: engelske oppforinger som verken kortstokken eller den
    # norske ordlisten dekket.
    for source, che in glossary.GLOSSARY.get("en", {}).items():
        key = glossary.normalize(che)
        if key in seen:
            continue
        seen.add(key)
        entries.append({
            "che": che,
            "no": "",
            "en": source,
            "category": "",
        })

    entries.sort(key=lambda entry: glossary.normalize(entry["che"]))
    return entries


ENTRIES = _build_entries()
