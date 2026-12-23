# Bajaj Finance EMI reminder voice agent

Asha is an outbound voice agent built on Bolna. She checks who she is speaking to, tells them their EMI amount and due date, and records a promise to pay or creates a payment link. She speaks English and can switch to Hindi.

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
  V --> STT[Speech to text<br/>Deepgram nova-3<br/>Sarvam for Hindi]
  STT --> LLM[Language model<br/>gpt-5.4-mini]
  LLM --> TTS[Voice<br/>Sarvam bulbul v3]
  TTS --> V
  LLM -- "verify_loan<br/>record_promise_to_pay<br/>send_payment_link" --> API[(Loan system<br/>mock class API)]
  LLM -- "dispute, hardship,<br/>asks for a person" --> H[Handoff<br/>promises a human follow-up<br/>and marks the call]
  H -. "pilot: live transfer" .-> P[Human agent]
  STT -. "backup" .-> STT2[Sarvam saaras v4]
  LLM -. "backup" .-> LLM2[GPT-5.6 Luna<br/>on Bedrock]
  TTS -. "backup" .-> TTS2[Azure Neerja<br/>Swara for Hindi]
  STT -. "backup for Hindi" .-> STT3[Deepgram nova-3]
```

Solid lines are how the live agent works, and all of them were used in test calls. Dotted lines are backups or plans, and none of them has been tested.

## Why each part

| Part | Choice | Why |
|---|---|---|
| Speech to text | Deepgram nova-3 for English, Sarvam saaras v4 for Hindi | nova-3 answers fast; Sarvam is built for Indian languages |
| Language model | gpt-5.4-mini, reasoning low | Quick enough for a call. With no reasoning it invented a date of birth in our first test |
| Voice | Sarvam bulbul v3 | One Indian voice that speaks both languages |
| Safety | Rules in the prompt and in the tool descriptions, plus checks in the loan API | If the model slips, the API still refuses a paid loan, a past date or a date after 4 January |
| Date | Fixed in the prompt, with a weekday list | The model got weekdays wrong when it worked them out itself |

## At 10,000 calls a day

Our numbers: the median call lasted 88 seconds, so we use 1.5 minutes and cost ₹7.7. The rest is simple arithmetic.

| What | Number |
|---|---|
| Talk time | 10,000 x 1.5 minutes = 15,000 minutes a day |
| Calls at once, spread evenly from 8 am to 7 pm | 15,000 / 660 minutes = about 23 |
| Calls at once at the busiest time | about 70 (estimate: 3 times the average) |
| What this account can do | 2 at once, so about 880 calls a day |
| Loan system requests | about 12,300 a day (1.23 per call in our tests) |
| Bolna cost | about ₹77,000 a day at our median call cost |

**What breaks first:** the limit of 2 calls at once. Next is the loan system, because calls bunch up and we have never load tested it. After that, the limits of the speech, model and voice providers.

**What I would change, in order:**

1. Ask Bolna for about 80 calls at once, because the busiest time needs about 70.
2. Spread calls evenly through the day, because fewer at once means fewer failures.
3. Load test the loan system at twice the busiest rate before going live.
4. Have people listen to a daily sample, plus every call marked for follow-up, because nobody can check 10,000.
5. Stop new calls automatically if tool errors or reply times jump.

## If a provider goes down

| Part | What happens now | Set up? | Tested? |
|---|---|---|---|
| Speech to text (Deepgram) | Bolna should switch to Sarvam saaras v4 | Yes. For Hindi, Sarvam is first and Deepgram nova-3 is the backup | No |
| Language model (OpenAI) | Bolna should switch to GPT-5.6 Luna on Bedrock | Yes | No |
| Voice (Sarvam) | Bolna should switch to Azure: Neerja for English, Swara for Hindi | Yes | No |
| Loan system | She says she could not confirm it, promises that a human agent will get back, and saves nothing | Yes | Yes, with a wrong key (test 16). A system that never answers was not tested |
| Bolna | No calls go out | No backup. Reminders would go back to the human team | No |

## What we tried that did not work

All of these come from the [test log](tests/results.md).

| What we tried | What happened | What we changed |
|---|---|---|
| No reasoning, and a loose tool description | She invented a date of birth to check the loan faster | Low reasoning, and the tool says never to guess |
| Letting the model work out weekdays | "Wednesday" for a Thursday, in two tests | A fixed list of weekdays |
| Read-back with no example | She asked "Shall I note this?" with no date or amount | An exact example sentence |
| Fixing one path at a time | We stopped her promising a call-back in one place, and she did it in another | One hard rule for every path |
| "Let me connect you to a person" | There was no transfer number, so the call went silent | She promises a human follow-up, ends the call, and Bolna marks it `escalate: true` |
| "Always check the loan ID they say" | She heard one digit and checked that | She asks for the missing digits and joins them |
| "Save after a clear yes" | She took "Okay, I will pay on 4 January" as the yes and saved it with no read-back | Only a yes to "Shall I note this?" counts |
| Letting her say amounts in Hindi words | She said fifteen thousand for twelve thousand four hundred and fifty | She writes digits and the voice reads them |
| A shorter reply delay, 400 ms for 900 ms | No clear gain on 9 replies | We put it back |
| Trusting Bolna's log for reply time | It showed 0.84 seconds. Callers really waited 1.90 | We measure from the recordings |

## Files

| File | What it is |
|---|---|
| `prompt.md` | The full agent prompt, under 600 words. |
| `tools/*.json` | The three tool definitions, with a placeholder key |
| `scripts/bolna.py` | Builds the agent config and pushes it to Bolna |
| `scripts/report.py` | Reads calls from Bolna: words, tool calls, reply time, cost |
| `scripts/audio_gaps.py` | Measures the silence callers hear, from the recordings |
| `scripts/call_lab.py`, `web/lab.html` | Local test page: your own voice, or a scripted caller |
| `scripts/mesa.py` | Copies the tested agent to the submitted account and compares the two |
| `scripts/check_keys.py` | Searches the full git history for keys before a push |
| `docs/index.html` | The public call page |

## Setup

1. Python 3 with `certifi`. Nothing else to install.
2. Create `.env.txt` with `BOLNA_API_KEY=...`. The class API key is read from `pack.txt`. Both files are gitignored.
3. `python scripts/bolna.py check` validates the config. `python scripts/bolna.py push` creates or updates the agent.
4. `python scripts/call_lab.py` serves a local page at http://localhost:8765 to call the agent with your microphone or a scripted caller.
5. `python scripts/bolna.py run <call id>` prints one call: turns, tool calls and latency.

## Known limits

- Tested in my development account. The same agent was then copied to the submitted account and checked with one call.
- 21 of 25 tests pass. Tests 12 to 14 end in a promised human follow-up, not a live transfer. Hindi (15) works, but one line came out in English. The [test log](tests/results.md) shows which edge cases were tested in a call and which are only a rule in the prompt.
- Hindi: she completes a full call, but in the last test one line ("One moment. I'll note the promise.") came out in English.
- Handoff is a promised follow-up, not a live transfer, because no phone number is connected in this demo. Asha says "A human agent will get back to you" and Bolna marks the call `escalate: true`, so a person can see who needs a reply. In this demo, nobody actually calls back. Live transfer is the first step of the pilot.
- A caller who reads digits slowly can still be cut off. Asha then asks for the missing digits.
- Earlier tests passed on earlier versions of the prompt. The fixed caring line in the handoff was not re-tested.
- Calls from the public page end after 3 minutes, to protect the credit.
- Callers hear a 1.9 second gap before most replies. The worst was 4.45 seconds.
- The browser call is a demo. A real rollout needs an Indian phone number, consent checks and the lender's own loan system.
- Asha has no caller ID check on a web call, so identity rests on loan ID and date of birth.
- After a saved promise she says goodbye and waits for the caller's "bye". If they say nothing for 10 seconds, she asks "Are you still there?"
- The 8 am to 7 pm calling window is a Bolna setting for outbound phone calls. It does not apply to the browser demo.
- Backup speech and language models are set, but they have not been tested in an outage.
- Today's date is fixed to 23 December 2026 to match the mock data. In production it would come from the system.
