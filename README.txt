Chat assistant (chat_app.py) -- completely free
===============================================

A chat where a local LLM (via Ollama)
replies, the reply is automatically translated into Chechen (the same
Google engine that Watu uses under the hood), and you can press an
audio button to hear the reply in Chechen with the same local
TTS model. Everything runs locally and is free, no API keys needed.

Prerequisites:
    1. Install Ollama: https://ollama.com/download
    2. Download a model, e.g.:
        ollama pull llama3.1
    3. Make sure Ollama is running in the background (it usually starts
       automatically after installation).

Running:
    python chat_app.py

    Optional: use a different Ollama model than the default (llama3.1):
        macOS/Linux:  export OLLAMA_MODEL=mistral
        Windows (PowerShell): $env:OLLAMA_MODEL="mistral"

Then open http://127.0.0.1:5000 in the browser.

Tips on choosing a model: the quality of Norwegian text varies between
Ollama models, since most are trained mainly on English. llama3.1
and mistral handle Norwegian well enough for a test; larger models
(if you have enough RAM/VRAM) usually give better Norwegian.


Glossary -- fix common mistranslations
======================================

Chechen is a low-resource language for machine translation, so Google's
engine misses more often on common words and fixed expressions than it
does for larger languages. The app therefore has a small, hand-picked
glossary in glossary.json which is checked BEFORE Google is asked: if the
text is there, the verified translation is used directly (and the network
call is skipped). Everything else is translated as before.

The glossary applies to both the Translator panel and the Chechen replies
in the chat assistant.

This is how you add or correct an entry -- it requires no code change,
only a change in glossary.json:

    {
      "no": {
        "takk": "<verified Chechen translation>",
        ...
      },
      "en": {
        "thank you": "<verified Chechen translation>",
        ...
      }
    }

  - The top-level keys are the source language ("no" for Norwegian, "en"
    for English), just like the language switch in the header. Only the
    language you have selected there is looked up -- otherwise English
    "fire" would have matched the Norwegian entry for the number four.
  - The key is the source text, the value is the Chechen translation.
  - The lookup is exact, but tolerates upper/lower case and extra
    spaces -- "  Takk  " matches the entry "takk". If an entry appears
    *inside* a longer sentence ("Takk for hjelpen!"), the verified
    translation is also used for exactly that part, while the rest of the
    sentence is translated with Google as before -- the match must still
    be whole words/phrases (so "en" in "enkel" does not match the entry
    "en").
  - Write the keys with a lowercase first letter, so the file is easy to
    read.
  - Changes are loaded when the app starts, so restart it afterwards.

If you speak Chechen and see an error in an entry: fix it in
glossary.json and send a pull request -- it is a pure data file, so no
knowledge of the code is needed.


Report a translation that looks wrong
=====================================

A small flag button (⚑) sits next to the playback buttons under
Chechen text in the conversation and in the Translator panel. The
glossary (glossary.json) only covers phrases someone has already
corrected -- the rest goes through Google's engine, which misses more
often on Chechen than on larger languages. The button lets you report
that something looks wrong there and then, without having to find/edit
glossary.json yourself.

Pressing the button adds a line to flagged_translations.jsonl (one file
per line, not a single large JSON file -- easy to grep/tail as it grows):

    {"timestamp": "...", "source_text": "...", "source_lang": "no",
     "shown_translation": "...", "note": ""}

The file sits next to chat_app.py, is created automatically on the first
flag, and has been added to .gitignore (same as translate_cache.json) --
it is local operational data, not something that should go into the repo.
A maintainer goes through it from time to time and moves real errors over
to glossary.json/deck.json as a normal pull request.

Flagging happens in the background and fails silently: the button shows a
confirmation as soon as you press it, regardless of whether the network
call itself succeeds -- this should never be able to interrupt the rest
of the app.


Talk to the assistant (microphone)
==================================

Click the microphone icon next to the text field to start a voice
conversation -- say what you want in Norwegian, the message is sent
automatically, and when the reply has been read aloud in Chechen the app
automatically starts listening again. Click the microphone again to end
conversation mode.

In Chrome and Edge (desktop and Android), the browser's built-in speech
recognition (Web Speech API) is used -- lightning fast, nothing is sent
to the server before the text is fully recognized, and it stops
automatically when you stop speaking.

Safari (including iPhone/iPad) does not support this API at all -- it is
a limitation in iOS/Safari itself, not something the app can work around
on the client side. There the app uses a fallback instead: the microphone
records your audio (MediaRecorder), sends it to the server, which
transcribes it locally with Whisper (faster-whisper, completely free, no
API key). The first time the server starts, the Whisper model is
downloaded automatically (as with the other models).

On Safari/iPhone, recording stops automatically when you stop speaking
(about 1.6 seconds of silence), just like in Chrome -- plus a safety cap
of 20 seconds regardless. You can also press the microphone once more to
stop earlier if you like. When the reply has been read aloud, the app
automatically starts recording again for the next round. Press the
microphone while it is waiting (not recording) to end conversation mode
completely.

Speech recognition follows the language switch (NO/EN flag) in the
header, in both paths.

Speech recognition (Whisper) uses the GPU automatically if it finds a
usable NVIDIA GPU on the machine running the server -- then "large-v3"
is used (best quality, still fast). Without a GPU it automatically falls
back to "small" on CPU. No configuration needed, the app chooses by
itself.

For GPU acceleration on Windows, two extra, optional packages are needed
(commented out in requirements.txt since they are large downloads and
only relevant with an NVIDIA GPU):
    pip install nvidia-cudnn-cu12 nvidia-cublas-cu12

Optional: override which Whisper model size is used (regardless of
GPU/CPU):
    macOS/Linux:  export WHISPER_MODEL=medium
    Windows (PowerShell): $env:WHISPER_MODEL="medium"


Tap a word to see what it means
===============================

A whole sentence in Chechen says little about which word is which.
So tap a single word in a reply (or in the translation in the panel),
and exactly that word is looked up on its own and shown in a small box
next to it. Tap outside, or press Escape, to close it.

The lookup is a machine translation of the word alone, without the
sentence around it, so it is meant as a hint -- not a dictionary. The box
also says so. The same word is only looked up once; after that the answer
is kept in memory (both in the browser and in the server's translation
cache).


Practise pronunciation: hear it again, and slower
=================================================

Under every Chechen text -- both in the chat and in the translator panel
-- there are two buttons: an arrow that replays the audio, and a turtle
that plays it slowly (0.7x) so you can catch the individual sounds.

The slow setting applies to the whole app and is remembered for next
time, so new replies are also read at the speed you have chosen. Both
buttons use the audio that has already been generated -- no new round to
the TTS model -- so they respond immediately. You can still click the
bubble itself (or the translation) to hear it again as before.


Word practice -- learn words with spaced repetition
===================================================

The third button in the header ("Ordtrening") is a deck of common words
and phrases. You see the word in Chechen, can tap the card to hear it
(the same local TTS as elsewhere in the app, with the same buttons to
replay and play slowly), and press "Show translation" once you have tried
to remember it yourself.

Then you say how well it stuck:

    Again   didn't stick -- the card comes back in this session
    Hard    barely remembered it -- short interval
    Good    remembered it -- the interval grows (1 day, 3 days, ...)
    Easy    came instantly -- longer jumps

Scheduling is a simplified SM-2, the classic spaced repetition
algorithm: each card has an ease factor that is adjusted up when the card
sticks and down when it doesn't, and the interval is multiplied by it.
Words you struggle with therefore come back often, while those you know
appear less often -- that is the part that makes words actually stick.

The card icon in the header shows how many cards are due today; tap the
number to go straight to the session. When you are done for today, the
mode tells you when the next review is.

The review schedule is stored in the browser (localStorage), like the
conversation and the practice streak -- no account, no database, nothing
is sent to any server. A reviewed card also counts towards the streak.


Correct or expand the deck
==========================

The cards are in deck.json next to chat_app.py. Changing them requires no
code change:

    {
      "cards": [
        {
          "id": "good-morning",
          "che": "<Chechen>",
          "no": "<Norwegian>",
          "en": "<English>",
          "category": "greetings"
        }
      ]
    }

  - "id" is the key the review schedule is stored under in the browser.
    If you change an id, that card starts over for everyone who has
    already practised it -- leave it alone when you are only correcting
    the text.
  - "category" is optional and shown as a small heading on the card.
    Known values: greetings, courtesy, family, everyday, numbers.
    Other values are shown as they are.
  - Cards that are missing fields, or have an id that has already been
    used, are skipped (the server reports it in the terminal).
  - Changes are loaded when the app starts, so restart it afterwards.

The starter deck is deliberately small (32 cards), and all entries are
taken from the same verified translations as glossary.json -- not from
machine translation. A wrong card is worse than no card here: spaced
repetition actively drills it in until you remember it. If you speak
Chechen and see an error, or want to expand the deck: fix it in deck.json
and send a pull request, just as with the glossary.


Grammar -- short reference for cases and ergativity
===================================================

The fifth button in the header ("Grammatikk") is a small, static grammar
reference: a few topics on the Chechen case system and ergativity, each
with a short explanation and example phrases you can tap to hear. Meant
as an introduction, not a complete grammar book.

The topics are in grammar.json next to chat_app.py. Correcting or
expanding them requires no code change:

    {
      "topics": [
        {
          "id": "genitive-case",
          "title": { "no": "<title in Norwegian>", "en": "<title in English>" },
          "explanation": { "no": "<explanation in Norwegian>", "en": "<explanation in English>" },
          "examples": [
            {
              "che": "<Chechen>",
              "no": "<Norwegian>",
              "en": "<English>",
              "note": { "no": "<valgfri merknad>", "en": "<optional note>" }
            }
          ]
        }
      ]
    }

  - "id" must be unique. Topics without a valid title/explanation in both
    languages, or without at least one valid example, are skipped (the
    server reports it in the terminal).
  - "note" per example is optional and shown as a small note in italics,
    useful for pointing out exactly which ending/word the example
    illustrates.
  - Changes are loaded when the app starts, so restart it afterwards.

Just like deck.json, the examples are taken from the same verified
translations as glossary.json, not from machine translation or made-up
inflected forms -- a wrong grammar explanation is worse than none. If you
speak Chechen and see an error, or want to expand the reference with more
topics: fix it in grammar.json and send a pull request, just as with the
glossary and the deck.


Dictionary -- browse and search all verified content
====================================================

The sixth button in the header ("Ordbok") is a searchable, filterable
list of all the hand-verified Chechen content in the app -- the deck
(deck.json) and the glossary (glossary.json) merged into a single list,
without duplicates. Unlike Word practice (active repetition, one card at
a time) and Grammar (explanatory reading), this is a pure reference work:
you search or filter by category to find a word you are wondering about,
rather than working through a session.

Each entry shows the Chechen text (with the same playback and
Cyrillic/Latin script switch as the rest of the app, and tappable words
for lookup), the translation in the selected language, and the category
when known. The list is fetched once from /dictionary and built
server-side in dictionary.py -- no machine translation is involved, only
the same verified sources that Word practice and Grammar already use.


Progress -- see how far you have come
=====================================

The seventh button in the header ("Fremgang") is a read-only view of your
progress in Word practice: how many of the cards in the deck you have
practised at least once, a rough new/learning/well learned breakdown
(based on the SM-2 interval -- 21+ days counts as well learned), a
progress bar per category, and a small calendar of the last 28 days
showing which days you have practised.

Everything is derived from what the app already stores in the browser for
Word practice (the review schedule and the practice log) -- no new server
state, and nothing is sent anywhere. The view is therefore safe to open
even if you have never practised: it then just shows that nothing has
been practised yet.


The conversation is remembered, and you get a practice streak
=============================================================

The chat is saved in the browser (localStorage), so you can reload the
page -- or close and reopen the PWA on your phone -- without losing the
conversation. The mode (Assistant/Translator/Word practice) and the
language choice are remembered too.

The header shows a practice streak (flame icon): the number of days in a
row you have sent at least one message or reviewed a card in word
practice. The streak stands as long as you practised today or yesterday,
and is only reset when you skip a whole day. On a computer you can hover
the mouse over the number to see when you last practised.

Tap the trash can icon in the header to delete the saved conversation and
start over. The practice streak is kept.

All of this stays only on your own device -- nothing is sent to any
server, and neither an account nor a database is needed. If you use the
browser in private mode (or have turned off storage), the app works as
before, it just doesn't remember anything.


Testing on mobile (iPhone/Android)
==================================

The app is a PWA (Progressive Web App) -- you can add it to your phone's
home screen, and it then opens as its own app without browser frames
around it.

1. Run "python chat_app.py" on your PC as usual.
2. Find the PC's local IP address:
     Windows (PowerShell): ipconfig   -- look for "IPv4 Address"
     (macOS/Linux: ifconfig or ip addr)
   It typically looks like 192.168.1.XX or 10.0.0.XX.
3. Make sure the phone is on the SAME Wi-Fi network as the PC.
4. Open http://<PC-IP>:5000 in the phone's browser, e.g.
     http://192.168.1.23:5000
5. iPhone (Safari): tap the Share button -> "Add to Home Screen".
   Android (Chrome): you usually get an "Install app" suggestion
   automatically, or via the menu -> "Install app".

The app now opens from its own icon on the home screen, just like a
normal app.

IMPORTANT for the microphone on a LAN IP: the browser requires a "secure
context" (HTTPS, or "localhost") to give access to the microphone --
plain http://<LAN-IP> is NOT considered secure, so the microphone button
will fail with something like "Could not access the microphone: ...
getUserMedia" when you test this way. Two solutions:

  a) Use the ngrok link (see below) on the phone instead of the LAN IP
     -- ngrok gives real HTTPS, so this is guaranteed to work.

  b) Start the server with a self-signed HTTPS certificate instead:
       pip install cryptography
       Windows (PowerShell): $env:USE_HTTPS="1"; python chat_app.py
       macOS/Linux: USE_HTTPS=1 python chat_app.py
     Then open https://<PC-IP>:5000 (note https, not http).
     Safari will show a security warning the first time since the
     certificate is not from a trusted issuer -- tap "Show Details" ->
     "Visit this website" to continue. NOTE: whether this actually
     unlocks microphone access varies somewhat between iOS versions
     (Safari is stricter than Chrome about what counts as "secure enough"
     for self-signed certificates) -- if it doesn't work, use option (a)
     instead.


Share the app with others (testing outside your own network)
============================================================

The app requires Ollama (the LLM) and the TTS model to be running
somewhere -- right now that is your PC. The easiest and completely free
way to let others test it, without setting up any server, is a temporary
tunnel pointing to your PC:

1. Make sure "python chat_app.py" is running.
2. Install ngrok (free): https://ngrok.com/download
3. Run in a separate terminal:
     ngrok http 5000
4. ngrok gives you a public link (e.g. https://abcd1234.ngrok-free.app)
   -- share it with whoever you want to test the app.

Important: your PC and "python chat_app.py" must still be running while
someone is testing -- ngrok only tunnels to your machine, it does not run
the app for you. The link is also temporary and changes every time you
restart ngrok (unless you upgrade to a paid ngrok subscription for a
fixed link).

For a permanent, always-on solution (without your PC having to be on),
real cloud hosting is required -- that is a bigger step that either costs
a little (a small server with enough RAM for Ollama) or requires switching
the LLM engine for production. Bring it up separately when you are ready
for it.
