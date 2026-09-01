Lokal tsjetsjensk TTS + oversetter-side
========================================

Oppsett (kjores en gang):
    pip install -r requirements.txt

Kjoring:
    python app.py

Deretter aapne i nettleseren:
    http://127.0.0.1:5000

Siden har to felt:
  - Venstre: Watu sin oversetter (norsk/engelsk -> tsjetsjensk) embedded.
    Hvis Watu blokkerer visning i en ramme (vanlig sikkerhetstiltak fra
    mange nettsteder), vises en lenke i stedet for aa aapne den i egen
    fane -- kopier teksten derfra manuelt.
  - Hoyre: lim inn tsjetsjensk tekst, trykk "Generer og spill av"
    (eller Ctrl+Enter / Cmd+Enter i tekstfeltet), sa genereres og
    spilles lyden av automatisk.

Alt kjorer lokalt paa din maskin -- ingen API-nokler eller eksterne
tjenester trengs for selve tale-genereringen. Foerste gang appen
starter lastes modellvekten ned automatisk fra Hugging Face (offentlig,
ingen konto trengs).


Chat-assistent (chat_app.py) -- helt gratis
=============================================

Dette er en egen, nyere app: en chat der en lokal LLM (via Ollama)
svarer, svaret oversettes automatisk til tsjetsjensk (samme
Google-motor som Watu bruker under panseret), og du kan trykke paa en
lydknapp for aa hore svaret pa tsjetsjensk med samme lokale
TTS-modell. Alt kjorer lokalt og er gratis, ingen API-nokler trengs.

Forutsetninger:
    1. Installer Ollama: https://ollama.com/download
    2. Last ned en modell, f.eks.:
        ollama pull llama3.1
    3. Sorg for at Ollama kjorer i bakgrunnen (starter vanligvis
       automatisk etter installasjon).

Kjoring:
    python chat_app.py

    Valgfritt: bruk en annen Ollama-modell enn standard (llama3.1):
        macOS/Linux:  export OLLAMA_MODEL=mistral
        Windows (PowerShell): $env:OLLAMA_MODEL="mistral"

Aapne deretter http://127.0.0.1:5000 i nettleseren.

Tips om modellvalg: kvaliteten pa norsk tekst varierer mellom
Ollama-modeller siden de fleste er trent mest pa engelsk. llama3.1
og mistral haandterer norsk grei nok for en test; storre modeller
(hvis du har nok RAM/VRAM) gir vanligvis bedre norsk.


Snakk med assistenten (mikrofon)
=================================

Klikk mikrofon-ikonet ved siden av tekstfeltet for aa starte en
samtale med stemmen -- si det du vil paa norsk, meldingen sendes
automatisk, og naar svaret er lest opp paa tsjetsjensk begynner
appen aa lytte igjen automatisk. Klikk mikrofonen igjen for aa
avslutte samtalemodus.

Bruker nettleserens innebygde talegjenkjenning (Web Speech API),
saa ingen ekstra oppsett trengs -- men stott varierer:
  - Fungerer i Chrome og Edge.
  - Fungerer ikke i Firefox eller Safari.
  - Talegjenkjenningen er satt til norsk (nb-NO). Det finnes ingen
    god talegjenkjenning for tsjetsjensk tale, saa du snakker paa
    norsk (eller engelsk om du bytter sprakkode i koden), akkurat
    som med tekst-chatten.
