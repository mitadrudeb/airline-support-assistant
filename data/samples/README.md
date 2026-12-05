# Sample material

Everything in this folder is fictional and only used to test the assistant.

| File | What it is |
|---|---|
| `boarding_pass_DA410.png` | boarding pass for booking DA7K2M (Priya Sharma, flight DA410) |
| `eticket_DA102.png` | e-ticket for booking QX4P9L (Arnab Das, flight DA102) |
| `receipt_unrelated.png` | a cafe receipt, used to check how the assistant reacts to an unrelated image |
| `voice_baggage_question.wav` | spoken baggage question |
| `voice_booking_question.wav` | spoken booking reference, last name and flight status question |

The three images are drawn by `scripts/make_samples.py`, so they can be recreated with
`uv run python scripts/make_samples.py`.

The two voice clips are synthetic speech made with the espeak-ng speech synthesiser. They are good enough to test the pipeline, but a real recording with background noise or an accent is harder to transcribe. For a more realistic test, record your own question and use it instead.
