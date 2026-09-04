#!/usr/bin/env python3
"""Innhold til Grammatikk-modusen (issue #13): en liten, statisk
grammatikkreferanse -- kasusendelser, ergativitet osv. -- med
eksempelfraser hentet fra allerede verifiserte kilder (deck.json/
glossary.json), ikke maskinoversettelse.

Emnene ligger i grammar.json ved siden av denne filen, saa nye emner
eller rettelser krever bare en endring i datafilen -- ingen kodeendring,
samme mønster som deck.py og glossary.py. Se README for formatet.
"""

import json
import os

GRAMMAR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grammar.json")

REQUIRED_TITLE_LANGS = ("no", "en")


def _clean_lang_map(value, path_desc: str):
    """Validerer et {"no": "...", "en": "..."}-objekt med tekst for
    begge spraakene appen stotter. Returnerer None hvis noe mangler."""
    if not isinstance(value, dict):
        return None
    cleaned = {}
    for lang in REQUIRED_TITLE_LANGS:
        text = value.get(lang)
        if not isinstance(text, str) or not text.strip():
            return None
        cleaned[lang] = text.strip()
    return cleaned


def _clean_example(raw):
    if not isinstance(raw, dict):
        return None
    for field in ("che", "no", "en"):
        if not isinstance(raw.get(field), str) or not raw[field].strip():
            return None

    example = {field: raw[field].strip() for field in ("che", "no", "en")}

    note = raw.get("note")
    if note is not None:
        cleaned_note = _clean_lang_map(note, "note")
        if cleaned_note is not None:
            example["note"] = cleaned_note

    return example


def load_grammar(path: str = GRAMMAR_PATH) -> list:
    """Leser grammar.json og returnerer en liste av emner. En manglende
    eller odelagt fil skal ikke ta ned appen -- da kjorer vi bare videre
    uten grammatikkreferanse (Grammatikk-modusen sier fra at den er tom)."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        print(f"Fant ingen grammatikkreferanse ({path}) -- fortsetter uten den.")
        return []
    except (OSError, ValueError) as e:
        print(f"Kunne ikke lese grammatikkreferansen ({path}): {e} -- fortsetter uten den.")
        return []

    topics = raw.get("topics") if isinstance(raw, dict) else None
    if not isinstance(topics, list):
        print(f"Grammatikkreferansen ({path}) har feil format -- fortsetter uten den.")
        return []

    valid = []
    seen = set()
    for topic in topics:
        if not isinstance(topic, dict):
            continue

        topic_id = topic.get("id")
        if not isinstance(topic_id, str) or not topic_id.strip():
            print(f"Hopper over et emne i {path} som mangler id: {topic}")
            continue
        topic_id = topic_id.strip()
        if topic_id in seen:
            print(f"Hopper over emnet '{topic_id}' i {path} -- id-en er brukt fra for.")
            continue

        title = _clean_lang_map(topic.get("title"), "title")
        explanation = _clean_lang_map(topic.get("explanation"), "explanation")
        if title is None or explanation is None:
            print(f"Hopper over emnet '{topic_id}' i {path} som mangler tittel/forklaring.")
            continue

        raw_examples = topic.get("examples")
        examples = [_clean_example(e) for e in raw_examples] if isinstance(raw_examples, list) else []
        examples = [e for e in examples if e is not None]
        if not examples:
            print(f"Hopper over emnet '{topic_id}' i {path} som mangler gyldige eksempler.")
            continue

        seen.add(topic_id)
        valid.append({"id": topic_id, "title": title, "explanation": explanation, "examples": examples})

    return valid


TOPICS = load_grammar()
