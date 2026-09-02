#!/usr/bin/env python3
"""Lokal ordliste med verifiserte tsjetsjenske oversettelser.

Tsjetsjensk er et lavressurssprak for maskinoversettelse, saa Google sitt
endepunkt bommer oftere paa vanlige ord og faste uttrykk enn det gjor for
storre sprak. Denne ordlisten er et lite, handplukket lag som sjekkes FOR
vi spor Google: treffer teksten en oppforing, brukes den verifiserte
oversettelsen direkte (og nettverkskallet droppes helt).

Oppforingene ligger i glossary.json ved siden av denne filen, saa nye
rettelser krever bare en endring i datafilen -- ingen kodeendring. Se
README for formatet.
"""

import json
import os
import unicodedata

GLOSSARY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "glossary.json")

# Ordlisten inneholder kun tsjetsjenske oversettelser, saa den slaas bare
# opp naar det er tsjetsjensk som er malspraket.
CHECHEN_LANG_CODE = "ce"


def normalize(text: str) -> str:
    """Nokkelen et oppslag gjores paa: liten forbokstav og normalisert
    whitespace, slik at "  Hei  " og "hei" treffer samme oppforing.

    NFC-normaliserer ogsaa, siden "soster" med o-en skrevet som to
    kodepunkter (bokstav + ring) ellers ikke ville truffet den samme
    oppforingen skrevet som ett kodepunkt -- de ser helt like ut."""
    return unicodedata.normalize("NFC", " ".join(text.split()).lower())


def load_glossary(path: str = GLOSSARY_PATH) -> dict:
    """Leser glossary.json og normaliserer nokler. En manglende eller
    odelagt fil skal ikke ta ned appen -- da kjorer vi bare videre uten
    ordliste, som for."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        print(f"Fant ingen ordliste ({path}) -- fortsetter uten den.")
        return {}
    except (OSError, ValueError) as e:
        print(f"Kunne ikke lese ordlisten ({path}): {e} -- fortsetter uten den.")
        return {}

    if not isinstance(raw, dict):
        print(f"Ordlisten ({path}) har feil format -- fortsetter uten den.")
        return {}

    return {
        lang: {normalize(source): target for source, target in entries.items() if target}
        for lang, entries in raw.items()
        if isinstance(entries, dict)
    }


GLOSSARY = load_glossary()


def lookup(text: str, target: str, source: str):
    """Returnerer den verifiserte tsjetsjenske oversettelsen av teksten,
    eller None hvis den ikke staar i ordlisten (da skal den vanlige
    oversettelses-motoren brukes som for).

    Kildespraket maa oppgis eksplisitt. Aa lete gjennom alle spraakene
    ville gitt selvsikre feilsvar for ord som finnes i begge: engelsk
    "fire" ville truffet den norske oppforingen for tallet fire, og norsk
    "en" den engelske for "a/an". Uten et kjent kildesprak er det bedre aa
    la Google gjore spraakgjenkjenningen som for."""
    if target != CHECHEN_LANG_CODE or source not in GLOSSARY:
        return None

    key = normalize(text)
    if not key:
        return None

    return GLOSSARY[source].get(key) or None
