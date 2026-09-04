#!/usr/bin/env python3
"""
Lokal tsjetsjensk AI-assistent -- helt gratis, kjorer alt paa din maskin.

Flyt:
    1. Du skriver en melding (norsk).
    2. En lokal LLM via Ollama svarer.
    3. Svaret oversettes automatisk til tsjetsjensk (samme motor Watu
       bruker under panseret -- Google sin gratis oversettelses-endepunkt).
    4. Du kan trykke paa lydikonet for aa hore svaret pa tsjetsjensk,
       generert lokalt med MMS-TTS-modellen.

Forutsetninger:
    1. Installer Ollama: https://ollama.com/download
    2. Last ned en modell, f.eks.: ollama pull llama3.1
    3. Sorg for at Ollama kjorer (den starter vanligvis automatisk i
       bakgrunnen etter installasjon; hvis ikke: kjor 'ollama serve').

Setup (kjores en gang):
    pip install -r requirements.txt

Valgfritt: bytt hvilken Ollama-modell som brukes ved aa sette
miljovariabelen OLLAMA_MODEL for du starter (standard er "llama3.1"):

    macOS/Linux:  export OLLAMA_MODEL=mistral
    Windows (PowerShell): $env:OLLAMA_MODEL="mistral"

Kjoring:
    python chat_app.py

Aapne deretter:
    http://127.0.0.1:5000
"""

import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
from collections import OrderedDict
from datetime import datetime, timezone

# Ma skje FOR faster_whisper/ctranslate2 importeres -- ctranslate2 sitt
# native lag slaar opp enkelte cuDNN-DLL-er (f.eks. cudnn_ops64_9.dll)
# forst naar transcribe() faktisk kjores, ikke bare ved modell-lasting.
# os.add_dll_directory() viste seg aa IKKE vaere nok her (ctranslate2 sin
# transitive DLL-lasting ser ikke ut til aa respektere den) -- den klassiske
# PATH-miljovariabelen er det som faktisk fungerer palitelig paa Windows.
if sys.platform == "win32":
    try:
        import nvidia.cudnn
        import nvidia.cublas
        cudnn_bin = os.path.join(list(nvidia.cudnn.__path__)[0], "bin")
        cublas_bin = os.path.join(list(nvidia.cublas.__path__)[0], "bin")
        os.environ["PATH"] = cudnn_bin + os.pathsep + cublas_bin + os.pathsep + os.environ.get("PATH", "")
    except ImportError:
        pass  # ingen GPU-pakker installert -- faster_whisper faller tilbake til CPU

try:
    import torch
    import scipy.io.wavfile
    import requests
    from curl_cffi import requests as curl_requests
    from faster_whisper import WhisperModel
    from flask import Flask, request, send_file, render_template, jsonify
    from transformers import VitsModel, AutoTokenizer
except ImportError:
    print("Mangler biblioteker. Kjor forst:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

# Lokale moduler (ligger ved siden av denne filen), saa de staar utenfor
# try-blokken over -- den handler om manglende pip-pakker.
import deck
import dictionary
import glossary
import grammar

MODEL_ID = "facebook/mms-tts-che"
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1")
WHISPER_MODEL_OVERRIDE = os.environ.get("WHISPER_MODEL")

AUDIO_SUFFIX_BY_MIMETYPE = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/mp4": ".mp4",
    "audio/aac": ".aac",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
}

# Google sitt uoffisielle oversettelses-endepunkt blokkerer trafikk som ikke
# har Chrome sin TLS-signatur (JA3-fingerprint) -- vanlige headere er ikke
# nok, siden Pythons "requests"-bibliotek har en annen signatur enn en ekte
# nettleser. curl_cffi etterligner selve TLS-handshaket til Chrome, som er
# det Watu sin nettside i praksis nyter godt av naar den kaller det samme
# endepunktet direkte fra brukerens nettleser.
TRANSLATE_IMPERSONATE = "chrome124"

TRANSLATE_CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "translate_cache.json")
# Litt over hvor mange unike fraser en typisk okt genererer, saa fila ikke
# vokser ubegrenset over lang tids bruk.
MAX_TRANSLATE_CACHE_ENTRIES = 2000


def _load_translate_cache() -> OrderedDict:
    """Leser oversettelses-cachen fra forrige kjoring, saa fraser appen
    allerede har oversatt ikke koster en ny tur til Google etter en
    omstart. Som med deck.py/glossary.py sin lasting skal en manglende
    eller odelagt fil ikke ta ned appen -- da starter vi bare med en tom
    cache."""
    try:
        with open(TRANSLATE_CACHE_PATH, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return OrderedDict()
    except (OSError, ValueError) as e:
        print(f"Kunne ikke lese oversettelses-cachen ({TRANSLATE_CACHE_PATH}): {e} -- starter med tom cache.")
        return OrderedDict()

    if not isinstance(raw, list):
        print(f"Oversettelses-cachen ({TRANSLATE_CACHE_PATH}) har feil format -- starter med tom cache.")
        return OrderedDict()

    cache = OrderedDict()
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        try:
            key = (entry["text"], entry["target"], entry["source"])
            value = (entry["translated"], entry.get("detected_lang"))
        except KeyError:
            continue
        cache[key] = value
    return cache


def _save_translate_cache():
    # Best-effort -- en mislykket skriving (f.eks. skrivebeskyttet disk)
    # skal ikke stoppe selve oversettelsen, bare det at den caches til
    # neste omstart.
    entries = [
        {"text": key[0], "target": key[1], "source": key[2],
         "translated": value[0], "detected_lang": value[1]}
        for key, value in _translate_cache.items()
    ]
    try:
        with open(TRANSLATE_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
    except OSError as e:
        print(f"Kunne ikke lagre oversettelses-cachen: {e}")


_translate_cache = _load_translate_cache()

FLAGGED_TRANSLATIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flagged_translations.jsonl")


def _append_flagged_translation(record: dict):
    """Legger en flagget oversettelse til slutten av
    flagged_translations.jsonl, saa en maintainer senere kan gaa gjennom
    dem og rette opp i glossary.json/deck.json der det trengs.

    Best-effort, som resten av fil-handteringen i appen (se
    glossary.load_glossary): en mislykket skriving (skrivebeskyttet disk,
    full disk, ...) skal aldri gi brukeren en feilmelding for noe saa
    lite kritisk som en tilbakemelding -- da logges det bare i
    terminalen, og selve meldingen kastes."""
    try:
        with open(FLAGGED_TRANSLATIONS_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"Kunne ikke lagre flagget oversettelse ({FLAGGED_TRANSLATIONS_PATH}): {e}")


app = Flask(__name__)

print("Laster TTS-modellen, kan ta litt tid forste gang...")
tts_model = VitsModel.from_pretrained(MODEL_ID)
tts_tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
tts_model.eval()

def load_whisper_model():
    """Proever en GPU forst (gir raad til "large-v3" -- best kvalitet,
    fortsatt raskt paa en moderne NVIDIA-GPU), og faller automatisk
    tilbake til CPU med en mindre, raskere modell hvis ingen brukbar
    GPU finnes. Fungerer helt uten manuell konfigurasjon uansett
    maskinvare -- fortsatt 100% lokalt og gratis."""
    gpu_model_size = WHISPER_MODEL_OVERRIDE or "large-v3"
    try:
        model = WhisperModel(gpu_model_size, device="cuda", compute_type="float16")
        print(f"Talegjenkjenning: {gpu_model_size} pa GPU.")
        return model
    except Exception as e:
        print(f"Fant ingen brukbar GPU for talegjenkjenning ({e}), bruker CPU.")

    cpu_model_size = WHISPER_MODEL_OVERRIDE or "small"
    model = WhisperModel(cpu_model_size, device="cpu", compute_type="int8")
    print(f"Talegjenkjenning: {cpu_model_size} pa CPU.")
    return model


print("Laster talegjenkjenningsmodell, kan ta litt tid forste gang...")
whisper_model = load_whisper_model()
print("Alt er klart.")


def translate(text: str, target: str, source: str = "auto", glossary_lang: str = None, retries: int = 3):
    """Oversetter tekst med Google sitt gratis oversettelses-endepunkt
    (samme underliggende motor som Watu bruker). Returnerer
    (oversatt_tekst, oppdaget_kildesprak).

    Den lokale ordlisten (glossary.json) sjekkes forst: staar teksten der,
    brukes den verifiserte tsjetsjenske oversettelsen istedenfor Google
    sin, og nettverkskallet droppes helt.

    glossary_lang er hvilket sprak ordlisten skal slaas opp i naar source
    er "auto" -- Oversetter-panelet lar Google gjore spraakgjenkjenningen
    (saa brukeren ogsaa kan skrive tsjetsjensk), men vet hvilket sprak
    brukeren har valgt i headeren. Ordlisten trenger det, mens Google skal
    fortsette aa faa sl=auto."""
    lookup_lang = glossary_lang or source
    glossary_hit = glossary.lookup(text, target, lookup_lang)
    if glossary_hit is not None:
        return glossary_hit, lookup_lang

    phrase_segments = glossary.find_phrases(text, target, lookup_lang)
    if phrase_segments:
        parts = []
        for segment, glossary_translation in phrase_segments:
            if glossary_translation is not None:
                parts.append(glossary_translation)
                continue
            segment = segment.strip()
            if not segment:
                continue
            segment_translated, _ = translate(segment, target, source=source, glossary_lang=glossary_lang)
            parts.append(segment_translated)
        return " ".join(parts), lookup_lang

    cache_key = (text, target, source)
    if cache_key in _translate_cache:
        return _translate_cache[cache_key]

    url = "https://translate.googleapis.com/translate_a/single"
    params = {
        "client": "gtx",
        "sl": source,
        "tl": target,
        "dt": "t",
        "q": text,
    }

    response = None
    for attempt in range(retries):
        response = curl_requests.get(
            url, params=params, impersonate=TRANSLATE_IMPERSONATE, timeout=30
        )
        if response.status_code == 429 and attempt < retries - 1:
            time.sleep(2 ** attempt)  # 1s, 2s, ...
            continue
        break
    response.raise_for_status()

    data = response.json()
    # data[0] er en liste av [oversatt_segment, original_segment, ...]
    segments = [seg[0] for seg in data[0] if seg[0]]
    translated = "".join(segments)
    detected_lang = data[2] if len(data) > 2 else None

    _translate_cache[cache_key] = (translated, detected_lang)
    # Enkel FIFO-utkasting: det eldste oppslaget forsvinner forst, saa
    # fila har en fast, dokumentert grense uansett hvor lenge appen kjorer.
    if len(_translate_cache) > MAX_TRANSLATE_CACHE_ENTRIES:
        _translate_cache.popitem(last=False)
    _save_translate_cache()

    return translated, detected_lang


SUPPORTED_LANGS = ("no", "en")
LANG_NAMES = {"no": "norsk (bokmål)", "en": "engelsk"}


def translate_to_chechen(text: str, source: str = "no") -> str:
    translated, _ = translate(text, target="ce", source=source)
    return translated


def translate_to_lang(text: str, lang: str):
    """Oversetter tekst (tsjetsjensk eller et annet sprak) til malspraket
    (norsk/engelsk), med spraakgjenkjenning, slik at brukeren kan skrive pa
    tsjetsjensk hvis de kan det, eller malspraket hvis de er darlig i det."""
    return translate(text, target=lang, source="auto")


# Ollama-modellen (llama3.1) kan ikke tsjetsjensk og finner stadig opp egne,
# feilaktige "oversettelser" naar den blir spurt direkte om hvordan man sier
# noe -- selv med eksplisitt forbud i systempromten. Fanger derfor opp denne
# type sporsmal her og oversetter fasen direkte med den samme palitelige
# motoren som Oversetter-modus bruker, uten aa involvere LLM-en i det hele
# tatt.
TRANSLATION_REQUEST_PATTERNS = {
    "no": [
        re.compile(r"hvordan (?:sier|sa)\s+(?:jeg|man|du|vi)\s+['\"]?(?P<phrase>.+?)['\"]?\s*(?:på|pa|paa)\s*tsjetsjensk\s*\??$", re.IGNORECASE),
        re.compile(r"hvordan oversetter\s+(?:jeg|man|du|vi)\s+['\"]?(?P<phrase>.+?)['\"]?\s*til\s*tsjetsjensk\s*\??$", re.IGNORECASE),
        re.compile(r"oversett\s+['\"]?(?P<phrase>.+?)['\"]?\s*til\s*tsjetsjensk\s*\??$", re.IGNORECASE),
        re.compile(r"hva heter\s+['\"]?(?P<phrase>.+?)['\"]?\s*(?:på|pa|paa)\s*tsjetsjensk\s*\??$", re.IGNORECASE),
    ],
    "en": [
        re.compile(r"how (?:do|would|can|might)\s+(?:i|you|we|one)\s+say\s+['\"]?(?P<phrase>.+?)['\"]?\s*in\s*chechen\s*\??$", re.IGNORECASE),
        re.compile(r"how (?:do|would|can|might)\s+(?:i|you|we|one)\s+translate\s+['\"]?(?P<phrase>.+?)['\"]?\s*(?:to|into)\s*chechen\s*\??$", re.IGNORECASE),
        re.compile(r"translate\s+['\"]?(?P<phrase>.+?)['\"]?\s*(?:to|into)\s*chechen\s*\??$", re.IGNORECASE),
        re.compile(r"what(?:'s| is)\s+['\"]?(?P<phrase>.+?)['\"]?\s*in\s*chechen\s*\??$", re.IGNORECASE),
    ],
}

BYPASS_REPLY_TEMPLATES = {"no": "Du kan si: {phrase}", "en": "You can say: {phrase}"}


def extract_translation_request(text: str, lang: str):
    """Returnerer frasen brukeren vil ha oversatt hvis meldingen matcher et
    'hvordan sier jeg X pa tsjetsjensk'-monster (pa gjeldende sprak), ellers
    None."""
    for pattern in TRANSLATION_REQUEST_PATTERNS.get(lang, []):
        match = pattern.search(text.strip())
        if match:
            phrase = match.group("phrase").strip().strip("'\"")
            if phrase:
                return phrase
    return None


@app.route("/")
def index():
    return render_template("chat.html")


@app.route("/sw.js")
def service_worker():
    # Serveres fra rot (ikke /static/) saa scope blir hele appen, ikke
    # bare /static/ (default-scope for en service worker er mappen den
    # ligger i).
    return app.send_static_file("sw.js")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    history = data.get("history") or []
    lang = data.get("lang", "no")
    if lang not in SUPPORTED_LANGS:
        lang = "no"

    if not user_message:
        return jsonify({"error": "Ingen melding oppgitt."}), 400

    try:
        lang_input, detected_lang = translate_to_lang(user_message, lang)
    except Exception as e:
        return jsonify({"error": f"Feil ved oversettelse av input: {e}"}), 500

    # Hvis brukeren allerede skrev pa malspraket, bruk originalteksten
    # uendret (unngaar at oversetteren omformulerer den unodvendig).
    llm_input = user_message if detected_lang == lang else lang_input

    translation_phrase = extract_translation_request(llm_input, lang)
    if translation_phrase is not None:
        try:
            chechen_text = translate_to_chechen(translation_phrase, source=lang)
        except Exception as e:
            return jsonify({"error": f"Feil ved oversettelse: {e}"}), 500

        template = BYPASS_REPLY_TEMPLATES.get(lang, BYPASS_REPLY_TEMPLATES["no"])
        return jsonify({
            "reply_no": template.format(phrase=translation_phrase),
            "reply_che": chechen_text,
            "user_no": llm_input,
            "detected_lang": detected_lang,
        })

    system_prompt = {
        "role": "system",
        "content": (
            "Du er samtalepartneren til en bruker som trener på morsmålet "
            "sitt, tsjetsjensk, ved å snakke med deg. Svar derfor alltid "
            f"på {LANG_NAMES[lang]} og aldri på tsjetsjensk -- du kan ikke "
            "språket, så ikke gjett eller finn opp tsjetsjenske ord. Et "
            "eget system oversetter svaret ditt til tsjetsjensk etterpå. "
            "Svar naturlig, som i en vanlig samtale, men ikke lag så lange svar med mindre det gir mening."
        ),
    }
    messages = [system_prompt] + history + [{"role": "user", "content": llm_input}]

    try:
        ollama_response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
            },
            timeout=120,
        )
        ollama_response.raise_for_status()
        reply_text = ollama_response.json()["message"]["content"]
    except requests.exceptions.ConnectionError:
        return jsonify({
            "error": "Fikk ikke kontakt med Ollama. Sjekk at Ollama kjører "
                     "(kommandoen 'ollama serve', eller at Ollama-appen er "
                     "startet)."
        }), 500
    except Exception as e:
        return jsonify({"error": f"Feil fra Ollama: {e}"}), 500

    try:
        chechen_text = translate_to_chechen(reply_text, source=lang)
    except Exception as e:
        return jsonify({"error": f"Feil ved oversettelse: {e}"}), 500

    return jsonify({
        "reply_no": reply_text,
        "reply_che": chechen_text,
        "user_no": llm_input,
        "detected_lang": detected_lang,
    })


@app.route("/translate", methods=["POST"])
def translate_route():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    target = data.get("target", "ce")
    # Spraket brukeren har valgt i headeren -- brukes kun til aa slaa opp i
    # ordlisten. Selve oversettelsen bruker fortsatt spraakgjenkjenning,
    # saa man ogsaa kan skrive tsjetsjensk i Oversetter-feltet.
    lang = data.get("lang", "no")
    if lang not in SUPPORTED_LANGS:
        lang = "no"

    if not text:
        return jsonify({"error": "Ingen tekst oppgitt."}), 400

    try:
        translated, detected_lang = translate(text, target=target, source="auto", glossary_lang=lang)
    except Exception as e:
        return jsonify({"error": f"Feil ved oversettelse: {e}"}), 500

    return jsonify({"translated": translated, "detected_lang": detected_lang})


@app.route("/gloss", methods=["POST"])
def gloss_route():
    """Slaar opp ett enkelt tsjetsjensk ord for seg selv, saa brukeren kan
    trykke paa et ord i et svar og se hva akkurat det betyr.

    Kildespraket oppgis eksplisitt her, i motsetning til i /translate:
    spraakgjenkjenning paa ett enkelt ord bommer lett, og vi vet at ordet
    kommer fra tsjetsjensk tekst appen selv har vist. Oppslagene havner i
    den samme cachen som resten av oversettelsene, saa det samme ordet
    koster bare en tur til Google."""
    data = request.get_json(silent=True) or {}
    word = (data.get("word") or "").strip()
    lang = data.get("lang", "no")
    if lang not in SUPPORTED_LANGS:
        lang = "no"

    if not word:
        return jsonify({"error": "Ingen tekst oppgitt."}), 400

    try:
        translated, _ = translate(word, target=lang, source="ce")
    except Exception as e:
        return jsonify({"error": f"Feil ved oppslag: {e}"}), 500

    return jsonify({"gloss": translated})


@app.route("/deck")
def deck_route():
    """Kortstokken til ordtreningen. Selve repetisjons-planen ligger i
    nettleseren (localStorage), saa serveren leverer bare selve kortene
    -- de er like for alle."""
    return jsonify({"cards": deck.DECK})


@app.route("/flag", methods=["POST"])
def flag_translation():
    """Lar brukeren melde fra om at en tsjetsjensk oversettelse ser feil
    ut (issue #31). Loses ikke live -- ordlisten rettes fortsatt av et
    menneske -- dette fjerner bare friksjonen ved AA melde fra, ved aa
    logge det et sted en vedlikeholder kan gaa gjennom senere.

    Skal aldri gi brukeren en feilmelding: en tom/ugyldig melding
    ignoreres stille, og en mislykket skriving haandteres i
    _append_flagged_translation()."""
    data = request.get_json(silent=True) or {}
    source_text = (data.get("source_text") or "").strip()
    shown_translation = (data.get("shown_translation") or "").strip()
    source_lang = (data.get("source_lang") or "").strip()
    note = (data.get("note") or "").strip()

    if source_text and shown_translation:
        _append_flagged_translation({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source_text": source_text,
            "source_lang": source_lang,
            "shown_translation": shown_translation,
            "note": note,
        })

    return jsonify({"ok": True})


@app.route("/dictionary")
def dictionary_route():
    """Ordbok-visningen (issue #26): de kombinerte, verifiserte oppforingene
    fra kortstokken og ordlisten, samlet ett sted brukeren kan bla og soeke
    i pa egen haand. Statisk innhold, samme monster som /deck og
    /grammar."""
    return jsonify({"entries": dictionary.ENTRIES})


@app.route("/grammar")
def grammar_route():
    """Emnene til Grammatikk-modusen. Statisk innhold, saa serveren
    leverer bare listen -- den er like for alle, som kortstokken."""
    return jsonify({"topics": grammar.TOPICS})


@app.route("/synthesize", methods=["POST"])
def synthesize():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "Ingen tekst oppgitt."}), 400

    inputs = tts_tokenizer(text, return_tensors="pt")

    with torch.no_grad():
        output = tts_model(**inputs).waveform

    buffer = io.BytesIO()
    scipy.io.wavfile.write(
        buffer,
        rate=tts_model.config.sampling_rate,
        data=output.float().numpy().squeeze(),
    )
    buffer.seek(0)

    return send_file(buffer, mimetype="audio/wav")


@app.route("/transcribe", methods=["POST"])
def transcribe():
    # Brukes av mikrofonen i nettlesere uten innebygd talegjenkjenning
    # (Safari/iOS mangler Web Speech API sin SpeechRecognition helt). Der
    # tar frontend opp lyd med MediaRecorder og sender den hit istedenfor,
    # og vi kjorer Whisper lokalt for aa gjore lyd om til tekst.
    if "audio" not in request.files:
        return jsonify({"error": "Ingen lyd mottatt."}), 400

    audio_file = request.files["audio"]
    lang = request.form.get("lang", "no")
    if lang not in SUPPORTED_LANGS:
        lang = "no"

    mimetype = request.form.get("mimeType", "")
    suffix = AUDIO_SUFFIX_BY_MIMETYPE.get(mimetype.split(";")[0].strip(), ".webm")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            audio_file.save(tmp)
            tmp_path = tmp.name

        # vad_filter bruker Silero VAD til aa hoppe over stillhet/stoy i
        # opptaket -- forbedrer treffsikkerheten merkbart for mobilopptak
        # med mer bakgrunnsstoy enn en vanlig datamaskin-mikrofon.
        segments, _ = whisper_model.transcribe(tmp_path, language=lang, vad_filter=True)
        text = " ".join(segment.text.strip() for segment in segments).strip()
    except Exception as e:
        return jsonify({"error": f"Feil ved talegjenkjenning: {e}"}), 500
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

    return jsonify({"text": text})


if __name__ == "__main__":
    # 0.0.0.0 -- ikke bare localhost -- saa mobilen din (eller andre paa
    # samme nettverk) kan naa appen via din PC sin lokale IP, f.eks.
    # http://192.168.1.23:5000. Se README for hvordan du finner IP-en din.
    #
    # Mikrofon (getUserMedia) krever en "sikker kontekst" -- HTTPS, eller
    # localhost -- saa den er blokkert av nettleseren over vanlig http fra
    # en LAN-IP. Sett USE_HTTPS=1 for aa starte med et selvsignert
    # sertifikat, som lar deg proeve dette lokalt uten ngrok (du maa
    # godkjenne en sikkerhetsadvarsel i Safari forste gang). Se README.
    use_https = os.environ.get("USE_HTTPS") == "1"
    ssl_context = "adhoc" if use_https else None
    if use_https:
        print("Starter med selvsignert HTTPS (USE_HTTPS=1).")
    app.run(host="0.0.0.0", port=5000, debug=False, ssl_context=ssl_context)
