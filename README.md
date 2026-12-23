# Bajaj Finance EMI reminder voice agent

Asha is an outbound voice agent built on Bolna. She checks who she is speaking to, tells them their EMI amount and due date, and records a promise to pay or creates a payment link. She speaks English. Hindi is set up but not yet tested.

Student project for Mesa School, MRS #4. All loans, borrowers and payments are mock data. This is not a Bajaj Finance product.

- **Call the agent:** https://sisonpiy-droid.github.io/bajaj-emi-reminder-agent/
- **Eval set:** [tests/tests.md](tests/tests.md) (25 scenarios)
- **Test log:** [tests/results.md](tests/results.md), failures included
- **Listen to one full call:** [74 seconds](docs/one-full-call.mp3)
- **One-page note:** [ONE-PAGER.md](ONE-PAGER.md)
- **Prompt:** [prompt.md](prompt.md)
- **Tools:** [tools/](tools/), with the API key replaced by `<CLASS_KEY>`

## Architecture

```mermaid
flowchart LR
  B[Borrower] <--> V[Bolna call]
  V --> STT[Speech to text<br/>Deepgram nova-3, Sarvam for Hindi]
  STT --> LLM[LLM<br/>gpt-5.4-mini]
  LLM --> TTS[Voice<br/>Sarvam bulbul v3]
  TTS --> V
  LLM -- verify_loan --> API[(Mesa class API)]
  LLM -- record_promise_to_pay --> API
  LLM -- send_payment_link --> API
```

## Why each part

| Part | Choice | Why |
|---|---|---|
| Speech to text | Deepgram nova-3 for English, Sarvam saaras v4 for Hindi | nova-3 answers fast; Sarvam is built for Indian languages |
| Language model | gpt-5.4-mini, reasoning low | Quick enough for a call. With no reasoning it invented a date of birth in our first test |
| Voice | Sarvam bulbul v3 | One Indian voice that speaks both languages |
| Safety | Rules in the prompt and in the tool descriptions, plus checks in the loan API | If the model slips, the API still refuses a paid loan, a past date or a date after 4 January |
| Date | Fixed in the prompt, with a weekday list | The model got weekdays wrong when it worked them out itself |

## Files

| File | What it is |
|---|---|
| `prompt.md` | The full agent prompt, under 600 words |
| `tools/*.json` | The three tool definitions, with a placeholder key |
| `scripts/bolna.py` | Builds the agent config and pushes it to Bolna |
| `scripts/report.py` | Reads calls from Bolna: words, tool calls, reply time, cost |
| `scripts/audio_gaps.py` | Measures the silence callers hear, from the recordings |
| `scripts/call_lab.py`, `web/lab.html` | Local test page: your own voice, or a scripted caller |
| `scripts/check_keys.py` | Searches the full git history for keys before a push |
| `docs/index.html` | The public call page |

## Setup

1. Python 3 with `certifi`. Nothing else to install.
2. Create `.env.txt` with `BOLNA_API_KEY=...`. The class API key is read from `pack.txt`. Both files are gitignored.
3. `python scripts/bolna.py check` validates the config. `python scripts/bolna.py push` creates or updates the agent.
4. `python scripts/call_lab.py` serves a local page at http://localhost:8765 to call the agent with your microphone or a scripted caller.
5. `python scripts/bolna.py run <call id>` prints one call: turns, tool calls and latency.

## Known limits

- 17 of 25 tests pass. 4 have not passed and 4 were not run. See the [test log](tests/results.md).
- Hindi is set up but has not been tested.
- Live transfer to a person is not connected, because it needs a phone number. Asha gives the customer support line instead.
- A caller who reads digits very slowly can be cut off after the first digit.
- Callers hear a 1.9 second gap before most replies. The worst was 3.15 seconds.
- The browser call is a demo. A real rollout needs an Indian phone number, consent checks and the lender's own loan system.
- Asha has no caller ID check on a web call, so identity rests on loan ID and date of birth.
- After "Goodbye" the line can stay open for a few seconds, and she may ask "Are you still there?" if the caller says nothing.
- The 8 am to 7 pm calling window is a Bolna setting for outbound phone calls. It does not apply to the browser demo.
- Backup speech and language models are set, but they have not been tested in an outage.
- Today's date is fixed to 23 December 2026 to match the mock data. In production it would come from the system.
