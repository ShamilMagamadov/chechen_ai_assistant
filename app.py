#!/usr/bin/env python3
"""
Lokal nettside for tsjetsjensk tekst-til-tale.

Kjorer en liten webserver pa din egen maskin. Frontend-siden lar deg
lime inn tsjetsjensk tekst, som sendes til denne serveren, som kjorer
Meta sin MMS-TTS-modell lokalt og sender lydfilen tilbake til
nettleseren, som spiller den av automatisk.

Setup (kjores en gang):
    pip install flask torch transformers "numpy<2" scipy

Kjoring:
    python app.py

Apne deretter i nettleseren:
    http://127.0.0.1:5000
"""

import io
import sys

try:
    import torch
    import scipy.io.wavfile
    from flask import Flask, request, send_file, render_template, jsonify
    from transformers import VitsModel, AutoTokenizer
except ImportError:
    print("Mangler biblioteker. Kjor forst:")
    print('  pip install flask torch transformers "numpy<2" scipy')
    sys.exit(1)

MODEL_ID = "facebook/mms-tts-che"

app = Flask(__name__)

print("Laster modellen, kan ta litt tid forste gang...")
model = VitsModel.from_pretrained(MODEL_ID)
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model.eval()
print("Modellen er klar.")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/synthesize", methods=["POST"])
def synthesize():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "Ingen tekst oppgitt."}), 400

    inputs = tokenizer(text, return_tensors="pt")

    with torch.no_grad():
        output = model(**inputs).waveform

    buffer = io.BytesIO()
    scipy.io.wavfile.write(
        buffer,
        rate=model.config.sampling_rate,
        data=output.float().numpy().squeeze(),
    )
    buffer.seek(0)

    return send_file(buffer, mimetype="audio/wav")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
