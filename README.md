# CounterSign — service-counter two-way sign/speech bridge

Sign-Speak IRIS 5 Hackathon entry concept. Not a generic translator:
a **counter workflow** for Deaf customers and hearing staff.

1. Customer signs a short clip → IRIS 5 translation → **large-text order card**
2. Customer **confirms or corrects** the card (nothing is sent to staff unconfirmed)
3. Confirmed order joins the queue with a **number + visual ready-alert**
   (flashing card, no audio dependence)
4. Staff replies with **one-tap pictogram messages**, shown large to the customer

## Run (offline mock, no API key)

```bash
python3 app.py        # http://127.0.0.1:8765
python3 -m pytest test_countersign.py -q
```

Mock mode cycles canned phrases so the whole workflow demos without a key.
With `SIGN_SPEAK_API_KEY` set, `SignSpeakTranslator` posts clips to
`https://api.sign-speak.com/v1/sign/translations` (Bearer auth, per public
docs checked 2026-12-21; exact request encoding to confirm at activation).

## Demo script (≤3 min, draft)

- 0:00 Problem: at a service counter, a Deaf customer and hearing staff
  have no shared channel; notes on paper are slow and error-prone.
- 0:25 Customer signs "one coffee, no sugar" → large-text card appears,
  confidence shown. Customer corrects one word, confirms. Order #1 queued.
- 1:10 Staff taps "preparing" pictogram reply; customer sees it large.
- 1:40 Staff marks ready → card flashes green, order number big.
  No name called out, nothing audio-only.
- 2:10 How it works: IRIS 5 clip translation, confirm/correct loop,
  queue + visual alerts, staff one-tap replies. Privacy: only the
  customer's own clip, with consent; cards expire after pickup.
- 2:40 Close: counters everywhere — cafés, clinics, ticket desks —
  one screen, no special hardware.

## Status

Built 2026-12-21 (mock-first). API portal activated 2026-12-31 with the
registered email; $100 hackathon credit (400 credits) confirmed on the
portal Billing page. Set `SIGN_SPEAK_API_KEY` to run against the live
IRIS 5 endpoint; without it, the offline mock demos the full workflow.
48-second narrated demo video prepared for the submission (≤3 min rule).
