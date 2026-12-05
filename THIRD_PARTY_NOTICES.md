# Hinweise zu Drittanbieter-Bausteinen

moonvoice nutzt freie Software und frei lizenzierte Modelle. Diese Bausteine liefern wir nicht mit: Das
Einrichtungsskript (`scripts/setup.ps1`) lädt sie auf deinem PC direkt aus den offiziellen Quellen (PyPI,
PyTorch, Hugging Face), die Modelle in fest geprüften Versionen. Ist Hugging Face nicht erreichbar, lädt es
unveränderte Kopien der Modelle aus dem Release `models-1` dieses Repos (mit Prüfsumme und den Lizenztexten in
`MODEL_LICENSES.txt`). Sie stehen unter ihren eigenen Lizenzen, nicht unter der Lizenz von moonvoice. Die
vollständigen Lizenztexte liegen den Paketen bei (Ordner `site-packages/<Paket>-<Version>.dist-info` in der
Python-Umgebung von moonvoice) bzw. stehen auf den unten verlinkten Seiten.

Stand: 05.12.2026, Lizenzen aus den Paketdaten bzw. den Modellkarten.

## Modelle

| Modell | Zweck | Lizenz | Quelle |
|---|---|---|---|
| Qwen3-TTS-12Hz-1.7B-Base | Stimme (mit NVIDIA-Karte) | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base |
| faster-whisper-large-v3-turbo (mobiuslabsgmbh) | Spracherkennung (mit NVIDIA-Karte) | MIT | https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo |
| faster-whisper-small (Systran) | Spracherkennung (ohne NVIDIA-Karte) | MIT | https://huggingface.co/Systran/faster-whisper-small |
| Supertonic 3 (Supertone) | Stimme im Performance-Modus | BigScience Open RAIL-M | https://huggingface.co/Supertone/supertonic-3 |
| Smart Turn v3 (pipecat-ai) | Satzende-Erkennung | BSD-2-Clause | https://huggingface.co/pipecat-ai/smart-turn-v3 |
| AudioSeal (Meta), Generator „streaming“ | unhörbares Wasserzeichen in der künstlichen Stimme | MIT (Code und Gewichte) | https://github.com/facebookresearch/audioseal |

### Nutzungsbeschränkungen für Supertonic 3

Das Modell Supertonic 3 steht unter der BigScience Open RAIL-M License
(https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE). Ihre Nutzungsbeschränkungen (Absatz 5 und
Anhang A) gelten für jede Nutzung von moonvoice, siehe Abschnitt 4 der Lizenz von moonvoice (`LICENSE`).
Sinngemäß darf das Modell nicht genutzt werden: für Rechtsverstöße; um Minderjährige auszubeuten oder ihnen zu
schaden; um nachweislich falsche Inhalte zu erzeugen oder zu verbreiten, die anderen schaden sollen; um
personenbezogene Daten zu erzeugen oder zu verbreiten, die einem Menschen schaden können; um maschinell erzeugte
Inhalte zu verbreiten, ohne klar darauf hinzuweisen, dass sie maschinell erzeugt sind; um andere zu verleumden,
herabzusetzen oder zu belästigen; um andere ohne ihre Einwilligung nachzuahmen (etwa Deepfakes); für
vollautomatische Entscheidungen, die Rechte eines Menschen beeinträchtigen oder ihn rechtlich binden; zur
Diskriminierung oder Schädigung von Menschen oder Gruppen nach ihrem Verhalten, ihren Eigenschaften oder
gesetzlich geschützten Merkmalen; um Schwächen bestimmter Gruppen (Alter, soziale, körperliche oder geistige
Merkmale) auszunutzen und dadurch körperlichen oder seelischen Schaden zu verursachen; für medizinische
Beratung oder die Auswertung medizinischer Befunde; für Justiz, Strafverfolgung, Einwanderungs- oder
Asylverfahren, etwa zur Vorhersage von Straftaten. Maßgeblich ist der englische Lizenztext.

## Programmpakete

| Paket | Lizenz | Quelle |
|---|---|---|
| faster-whisper | MIT | https://github.com/SYSTRAN/faster-whisper |
| CTranslate2 | MIT | https://github.com/OpenNMT/CTranslate2 |
| faster-qwen3-tts | MIT | https://github.com/andimarafioti/faster-qwen3-tts |
| qwen-tts-hf | Apache-2.0 | https://github.com/Qwen/Qwen3-TTS |
| supertonic | MIT | https://github.com/supertone-inc/supertonic |
| onnxruntime | MIT | https://onnxruntime.ai |
| PyTorch, torchaudio | BSD-3-Clause | https://pytorch.org |
| transformers, tokenizers, safetensors, huggingface_hub, accelerate | Apache-2.0 | https://github.com/huggingface |
| livekit (Echo-Unterdrückung, WebRTC) | Apache-2.0 | https://github.com/livekit/python-sdks |
| mcp | MIT | https://modelcontextprotocol.io |
| anyio | MIT | https://github.com/agronholm/anyio |
| sounddevice | MIT | https://github.com/spatialaudio/python-sounddevice |
| soundfile | BSD-3-Clause | https://github.com/bastibe/python-soundfile |
| NumPy | BSD-3-Clause (mit Teilen unter 0BSD, MIT, Zlib, CC0-1.0) | https://numpy.org |
| Pillow | MIT-CMU | https://python-pillow.org |
| psutil | BSD-3-Clause | https://github.com/giampaolo/psutil |
| cryptography | Apache-2.0 oder BSD-3-Clause | https://github.com/pyca/cryptography |
| pystray | LGPL-3.0 | https://github.com/moses-palmer/pystray |
| soxr | LGPL-2.1 oder neuer | https://github.com/dofuuz/python-soxr |
| NVIDIA cuBLAS, cuDNN (nur mit NVIDIA-Karte) | NVIDIA-Lizenz (proprietär) | https://developer.nvidia.com/cuda-zone |

pystray und soxr stehen unter der LGPL: moonvoice nutzt sie unverändert als eigenständig installierte Pakete,
du kannst sie jederzeit durch eine andere Version ersetzen. Die NVIDIA-Bibliotheken lädt das Einrichtungsskript
von PyPI; für sie gelten die Lizenzbedingungen von NVIDIA.

## Mitgeliefertes Wasserzeichen-Modell

`models/watermark.onnx` ist der Generator von AudioSeal, von uns ins ONNX-Format umgewandelt (Gewichte als
float16 gespeichert, `scripts/make_watermark.py`). Er steht unter der MIT-Lizenz, Copyright (c) Meta Platforms,
Inc. and affiliates; der Lizenztext liegt daneben in `models/watermark.LICENSE`. Damit kennzeichnet moonvoice
seine Sprachausgabe maschinenlesbar als künstlich erzeugt (KI-Verordnung Art. 50 Abs. 2).

## Mitgelieferte Stimmen

Die Standardstimmen von moonvoice (`models/voice.wav`, `models/standard/`) wurden mit Qwen3-TTS (VoiceDesign)
entworfen und gehören keiner echten Person.
