Chat-assistent (chat_app.py) -- helt gratis
=============================================

En chat der en lokal LLM (via Ollama)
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


Ordliste -- rett opp vanlige feiloversettelser
===============================================

Tsjetsjensk er et lavressurssprak for maskinoversettelse, saa Google sin
motor bommer oftere paa vanlige ord og faste uttrykk enn den gjor for
storre sprak. Derfor har appen en liten, handplukket ordliste i
glossary.json som sjekkes FOR Google spors: staar teksten der, brukes
den verifiserte oversettelsen direkte (og nettverkskallet droppes).
Alt annet oversettes akkurat som for.

Ordlisten gjelder baade Oversetter-panelet og de tsjetsjenske svarene i
chat-assistenten.

Slik legger du til eller retter en oppforing -- det krever ingen
kodeendring, bare en endring i glossary.json:

    {
      "no": {
        "takk": "<verifisert tsjetsjensk oversettelse>",
        ...
      },
      "en": {
        "thank you": "<verifisert tsjetsjensk oversettelse>",
        ...
      }
    }

  - Toppnivaa-noklene er kildespraket ("no" for norsk, "en" for
    engelsk), akkurat som sprakbryteren i headeren. Kun det spraket du
    har valgt der slaas opp -- ellers ville engelsk "fire" truffet den
    norske oppforingen for tallet fire.
  - Nokkelen er kildeteksten, verdien er den tsjetsjenske
    oversettelsen.
  - Oppslaget er eksakt, men taaler store/smaa bokstaver og ekstra
    mellomrom -- "  Takk  " treffer oppforingen "takk". Staar en
    oppforing *inne i* en lengre setning ("Takk for hjelpen!") brukes
    ogsaa den verifiserte oversettelsen for akkurat den biten, mens
    resten av setningen oversettes med Google som for -- treffet maa
    fortsatt vaere hele ord/fraser (saa "en" i "enkel" treffer ikke
    oppforingen "en").
  - Skriv noklene med liten forbokstav, saa er filen lett aa lese.
  - Endringer leses inn naar appen starter, saa start den paa nytt
    etterpaa.

Er du tsjetsjensktalende og ser en feil i en oppforing: rett den i
glossary.json og send en pull request -- det er en ren datafil, saa det
trengs ingen kjennskap til koden.


Meld fra om en oversettelse som ser feil ut
============================================

En liten flagg-knapp (🚩) star ved siden av avspillingsknappene under
tsjetsjensk tekst i samtalen og i Oversetter-panelet. Ordlisten
(glossary.json) dekker bare fraser noen allerede har rettet -- resten
gaar gjennom Google sin motor, som bommer oftere paa tsjetsjensk enn
paa storre sprak. Knappen lar deg si fra om noe ser galt ut der og da,
uten aa maatte finne/redigere glossary.json selv.

Aa trykke paa knappen legger til en linje i flagged_translations.jsonl (en
fil per linje, ikke en enkelt stor JSON-fil -- lett aa greppe/tail'e
etter hvert som den vokser):

    {"timestamp": "...", "source_text": "...", "source_lang": "no",
     "shown_translation": "...", "note": ""}

Fila ligger ved siden av chat_app.py, opprettes automatisk ved forste
flagg, og er lagt til .gitignore (samme som translate_cache.json) --
den er lokal driftsdata, ikke noe som skal inn i repoet. En
vedlikeholder gaar gjennom den innimellom og flytter reelle feil over
til glossary.json/deck.json som en vanlig pull request.

Flagging skjer i bakgrunnen og feiler stille: knappen viser en
bekreftelse med en gang du trykker, uansett om selve nettverkskallet
lykkes -- dette skal aldri kunne avbryte resten av appen.


Snakk med assistenten (mikrofon)
=================================

Klikk mikrofon-ikonet ved siden av tekstfeltet for aa starte en
samtale med stemmen -- si det du vil paa norsk, meldingen sendes
automatisk, og naar svaret er lest opp paa tsjetsjensk begynner
appen aa lytte igjen automatisk. Klikk mikrofonen igjen for aa
avslutte samtalemodus.

I Chrome og Edge (desktop og Android) brukes nettleserens innebygde
talegjenkjenning (Web Speech API) -- lynraskt, ingenting sendes til
serveren for teksten er ferdig gjenkjent, og den stopper automatisk
naar du slutter aa snakke.

Safari (inkludert iPhone/iPad) stotter ikke dette API-et i det hele
tatt -- det er en begrensning i iOS/Safari selv, ikke noe appen kan
fikse rundt paa klientsiden. Der bruker appen istedenfor en fallback:
mikrofonen tar opp lyden din (MediaRecorder), sender den til
serveren, som transkriberer den lokalt med Whisper (faster-whisper,
helt gratis, ingen API-nokkel). Forste gang serveren starter lastes
Whisper-modellen ned automatisk (som med de andre modellene).

Paa Safari/iPhone stopper opptaket automatisk naar du slutter aa
snakke (ca. 1,6 sekund stillhet), akkurat som i Chrome -- pluss et
sikkerhetstak paa 20 sekund uansett. Du kan ogsaa trykke mikrofonen
en gang til for aa avslutte tidligere hvis du vil. Naar svaret er
lest opp, begynner appen aa ta opp igjen automatisk til neste runde.
Trykk mikrofonen mens den venter (ikke tar opp) for aa avslutte
samtalemodus helt.

Talegjenkjenningen folger sprakbryteren (NO/EN-flagget) i headeren,
i begge sporene.

Talegjenkjenningen (Whisper) bruker GPU automatisk hvis den finner en
brukbar NVIDIA-GPU paa maskinen som kjorer serveren -- da brukes
"large-v3" (best kvalitet, fortsatt raskt). Uten GPU faller den
automatisk tilbake til "small" paa CPU. Ingen konfigurasjon trengs,
appen velger selv.

For GPU-akselerasjon paa Windows trengs to ekstra, valgfrie pakker
(kommentert ut i requirements.txt siden de er store nedlastinger og
kun relevante med en NVIDIA-GPU):
    pip install nvidia-cudnn-cu12 nvidia-cublas-cu12

Valgfritt: overstyr hvilken Whisper-modellstorrelse som brukes
(uansett GPU/CPU):
    macOS/Linux:  export WHISPER_MODEL=medium
    Windows (PowerShell): $env:WHISPER_MODEL="medium"


Trykk paa et ord for aa se hva det betyr
=========================================

En hel setning pa tsjetsjensk sier lite om hvilket ord som er hvilket.
Trykk derfor pa et enkelt ord i et svar (eller i oversettelsen i
panelet), saa slaas akkurat det ordet opp for seg selv og vises i en
liten boks ved siden av. Trykk utenfor, eller Escape, for aa lukke den.

Oppslaget er en maskinoversettelse av ordet alene, uten setningen rundt,
saa det er ment som en pekepinn -- ikke en ordbok. Boksen sier ogsaa fra
om det. Det samme ordet slaas bare opp en gang; etterpa ligger svaret i
minnet (bade i nettleseren og i serverens oversettelses-cache).


Ov paa uttalen: hor det om igjen, og saktere
=============================================

Under hver tsjetsjensk tekst -- bade i chatten og i oversetter-panelet
-- ligger to knapper: en pil som spiller av lyden om igjen, og en
skilpadde som spiller den av sakte (0,7x) saa du faar med deg de
enkelte lydene.

Sakte-valget gjelder hele appen og huskes til neste gang, saa ogsaa nye
svar leses opp i den farten du har valgt. Begge knappene bruker lyden
som allerede er generert -- ingen ny runde til TTS-modellen -- saa de
svarer med en gang. Du kan fortsatt klikke selve boblen (eller
oversettelsen) for aa hore den om igjen som for.


Ordtrening -- ov inn ord med spaced repetition
===============================================

Tredje knapp i headeren ("Ordtrening") er en kortstokk med vanlige ord
og fraser. Du ser ordet paa tsjetsjensk, kan trykke paa kortet for aa
hore det (samme lokale TTS som ellers i appen, med de samme knappene for
aa gjenta og spille sakte), og trykker "Vis oversettelse" naar du har
proevd aa huske det selv.

Deretter sier du hvor godt det satt:

    Igjen      satt ikke -- kortet kommer opp igjen i denne okten
    Vanskelig  husket det saavidt -- kort intervall
    Bra        husket det -- intervallet vokser (1 dag, 3 dager, ...)
    Lett       satt umiddelbart -- lengre hopp

Planleggingen er en forenklet SM-2, den klassiske spaced
repetition-algoritmen: hvert kort har en letthetsfaktor som justeres
opp naar kortet sitter og ned naar det ikke gjor det, og intervallet
ganges med den. Ord du sliter med kommer dermed ofte tilbake, mens de
du kan dukker opp sjeldnere -- det er den delen som gjor at ord
faktisk fester seg.

Kort-ikonet i headeren viser hvor mange kort som skal repeteres i dag;
trykk paa tallet for aa gaa rett til okten. Er du ferdig for i dag, sier
modusen fra naar neste repetisjon kommer.

Repetisjons-planen ligger i nettleseren (localStorage), som samtalen og
ovingsrekken -- ingen konto, ingen database, ingenting sendes til noen
server. Et repetert kort teller ogsaa i ovingsrekken.


Rett opp eller utvid kortstokken
=================================

Kortene ligger i deck.json ved siden av chat_app.py. Aa endre dem
krever ingen kodeendring:

    {
      "cards": [
        {
          "id": "good-morning",
          "che": "<tsjetsjensk>",
          "no": "<norsk>",
          "en": "<engelsk>",
          "category": "greetings"
        }
      ]
    }

  - "id" er nokkelen repetisjons-planen lagres under i nettleseren.
    Endrer du en id, starter det kortet paa nytt for alle som allerede
    har ovd paa det -- la den staa naar du bare retter teksten.
  - "category" er valgfri og vises som en liten overskrift paa kortet.
    Kjente verdier: greetings, courtesy, family, everyday, numbers.
    Andre verdier vises som de er.
  - Kort som mangler felt, eller har en id som er brukt fra for, hoppes
    over (serveren sier fra i terminalen).
  - Endringer leses inn naar appen starter, saa start den paa nytt
    etterpaa.

Startkortstokken er bevisst liten (32 kort), og alle oppforingene er
hentet fra de samme verifiserte oversettelsene som glossary.json -- ikke
fra maskinoversettelse. Et feil kort er verre enn ingen kort her:
spaced repetition driller det aktivt inn til du husker det. Er du
tsjetsjensktalende og ser en feil, eller vil utvide kortstokken: rett
i deck.json og send en pull request, akkurat som med ordlisten.


Grammatikk -- kort referanse for kasus og ergativitet
======================================================

Femte knapp i headeren ("Grammatikk") er en liten, statisk
grammatikkreferanse: noen faa emner om det tsjetsjenske kasussystemet
og ergativitet, hvert med en kort forklaring og eksempelfraser du kan
trykke paa for aa hore. Ment som en innfoering, ikke en fullstendig
grammatikkbok.

Emnene ligger i grammar.json ved siden av chat_app.py. Aa rette eller
utvide dem krever ingen kodeendring:

    {
      "topics": [
        {
          "id": "genitive-case",
          "title": { "no": "<tittel paa norsk>", "en": "<tittel paa engelsk>" },
          "explanation": { "no": "<forklaring paa norsk>", "en": "<forklaring paa engelsk>" },
          "examples": [
            {
              "che": "<tsjetsjensk>",
              "no": "<norsk>",
              "en": "<engelsk>",
              "note": { "no": "<valgfri merknad>", "en": "<optional note>" }
            }
          ]
        }
      ]
    }

  - "id" maa vaere unik. Emner uten gyldig tittel/forklaring paa begge
    spraak, eller uten minst ett gyldig eksempel, hoppes over (serveren
    sier fra i terminalen).
  - "note" per eksempel er valgfritt og vises som en liten kursiv
    merknad, nyttig for aa peke ut akkurat hvilken endelse/ord
    eksempelet illustrerer.
  - Endringer leses inn naar appen starter, saa start den paa nytt
    etterpaa.

Akkurat som deck.json er eksemplene hentet fra de samme verifiserte
oversettelsene som glossary.json, ikke fra maskinoversettelse eller
oppdiktede boyningsformer -- en feil grammatikkforklaring er verre enn
ingen. Er du tsjetsjensktalende og ser en feil, eller vil utvide
referansen med flere emner: rett i grammar.json og send en pull
request, akkurat som med ordlisten og kortstokken.


Ordbok -- bla og sok i alt verifisert innhold
==============================================

Sjette knapp i headeren ("Ordbok") er en sokbar, filtrerbar liste av
alt hand-verifisert tsjetsjensk innhold appen har -- kortstokken
(deck.json) og ordlisten (glossary.json) slaatt sammen til en enkelt
liste, uten duplikater. Til forskjell fra Ordtrening (aktiv repetisjon,
ett kort av gangen) og Grammatikk (forklarende lesestoff) er dette et
rent oppslagsverk: du soker eller filtrerer paa kategori for aa finne
et ord du lurer paa, ikke jobber deg gjennom en okt.

Hver oppforing viser tsjetsjensk tekst (med samme avspilling og
kyrillisk/latinsk skriftbryter som resten av appen, og trykkbare ord for
oppslag), oversettelsen i valgt sprak, og kategori naar den er kjent.
Listen hentes en gang fra /dictionary og bygges server-side i
dictionary.py -- ingen maskinoversettelse er involvert, kun de samme
verifiserte kildene som Ordtrening og Grammatikk allerede bruker.


Fremgang -- se hvor langt du har kommet
=========================================

Sjuende knapp i headeren ("Fremgang") er en ren lesevisning over
fremgangen din i Ordtrening: hvor mange av kortene i kortstokken du har
ovd minst en gang, en grov nytt/under innlæring/godt lært-fordeling
(basert paa SM-2-intervallet -- 21+ dager regnes som godt lært), en
fremgangslinje per kategori, og en liten kalender over de siste 28
dagene som viser hvilke dager du har ovd.

Alt er utledet av det appen allerede lagrer i nettleseren for
Ordtrening (repetisjons-planen og ovingsloggen) -- ingen ny server-
tilstand, og ingenting sendes noe sted. Visningen er derfor trygg aa
apne selv om du aldri har ovd: den viser da bare at ingenting er ovd
enna.


Samtalen huskes, og du far en ovingsrekke
==========================================

Chatten lagres i nettleseren (localStorage), saa du kan laste siden
paa nytt -- eller lukke og aapne PWA-en paa telefonen -- uten aa miste
samtalen. Modusen (Assistent/Oversetter/Ordtrening) og sprakvalget
huskes ogsaa.

I headeren vises en ovingsrekke (flamme-ikonet): antall dager paa rad
du har sendt minst en melding eller repetert et kort i ordtreningen.
Rekken staar saa lenge du ovde i dag eller i gaar, og nullstilles forst
naar du hopper over en hel dag. Paa en datamaskin kan du holde
musepekeren over tallet for aa se naar du sist ovde.

Trykk papirkurv-ikonet i headeren for aa slette den lagrede samtalen og
starte paa nytt. Ovingsrekken beholdes.

Alt dette ligger bare paa din egen enhet -- ingenting sendes til noen
server, og det trengs hverken konto eller database. Bruker du nettleseren
i privat modus (eller har slaatt av lagring), fungerer appen som for,
den husker bare ingenting.


Test paa mobil (iPhone/Android)
================================

Appen er en PWA (Progressive Web App) -- du kan legge den til paa
hjem-skjermen paa telefonen din, saa apner den som en egen app uten
nettleser-rammer rundt.

1. Kjor "python chat_app.py" paa PC-en din som vanlig.
2. Finn PC-ens lokale IP-adresse:
     Windows (PowerShell): ipconfig   -- se etter "IPv4 Address"
     (macOS/Linux: ifconfig eller ip addr)
   Den ser typisk ut som 192.168.1.XX eller 10.0.0.XX.
3. Sorg for at telefonen er paa SAMME wifi-nettverk som PC-en.
4. Apne http://<PC-ens-IP>:5000 i telefonens nettleser, f.eks.
     http://192.168.1.23:5000
5. iPhone (Safari): trykk Del-knappen -> "Legg til paa Hjem-skjerm".
   Android (Chrome): du far vanligvis et "Installer app"-forslag
   automatisk, eller via meny -> "Installer app".

Appen apner seg na som et eget ikon fra hjem-skjermen, akkurat som en
vanlig app.

VIKTIG for mikrofonen paa LAN-IP: nettleseren krever en "sikker
kontekst" (HTTPS, eller "localhost") for aa gi tilgang til
mikrofonen -- vanlig http://<LAN-IP> regnes IKKE som sikkert, saa
mikrofon-knappen vil feile med noe sant som "Fikk ikke tilgang til
mikrofonen: ... getUserMedia" naar du tester slik. To losninger:

  a) Bruk ngrok-lenken (se under) paa telefonen istedenfor LAN-IP-en
     -- ngrok gir ekte HTTPS, saa dette fungerer garantert.

  b) Start serveren med et selvsignert HTTPS-sertifikat istedenfor:
       pip install cryptography
       Windows (PowerShell): $env:USE_HTTPS="1"; python chat_app.py
       macOS/Linux: USE_HTTPS=1 python chat_app.py
     Apne deretter https://<PC-ens-IP>:5000 (merk https, ikke http).
     Safari vil vise en sikkerhetsadvarsel forste gang siden
     sertifikatet ikke er fra en klarert utsteder -- trykk "Vis
     detaljer" -> "Besok dette nettstedet" for aa fortsette. OBS:
     hvorvidt dette faktisk laser opp mikrofontilgang varierer noe
     mellom iOS-versjoner (Safari er strengere enn Chrome om hva som
     telles som "sikkert nok" for selvsignerte sertifikater) -- funker
     det ikke, bruk alternativ (a) istedenfor.


Del appen med andre (test utenfor eget nettverk)
=================================================

Appen krever at Ollama (LLM-en) og TTS-modellen kjorer et sted --
akkurat na er det din PC. Den enkleste og helt gratis maaten aa la
andre teste den paa, uten aa sette opp noen server, er en midlertidig
tunnel som peker til din PC:

1. Sorg for at "python chat_app.py" kjorer.
2. Installer ngrok (gratis): https://ngrok.com/download
3. Kjor i en egen terminal:
     ngrok http 5000
4. ngrok gir deg en offentlig lenke (f.eks. https://abcd1234.ngrok-free.app)
   -- del den med den du vil skal teste appen.

Viktig: din PC og "python chat_app.py" maa fortsatt kjore mens noen
tester -- ngrok tunnelerer bare til din maskin, den kjorer ikke
appen for deg. Lenken er ogsaa midlertidig og endrer seg hver gang du
starter ngrok paa nytt (med mindre du oppgraderer til et betalt
ngrok-abonnement for en fast lenke).

For en permanent, alltid-paa lasning (uten at din PC ma vaere paa)
kreves ekte hosting i skyen -- det er et storre steg som enten
koster litt (en liten server med nok RAM til Ollama) eller krever
aa bytte LLM-motor for produksjon. Ta det opp separat naar du er
klar for det.
