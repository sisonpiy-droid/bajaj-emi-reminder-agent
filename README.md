# Bajaj Finance EMI reminder voice agent

Asha is an outbound voice agent built on Bolna. She checks who she is speaking to, tells them their EMI amount and due date, and records a promise to pay or creates a payment link. She speaks English and Hindi.

Student project for Mesa School, MRS #4. All loans, borrowers and payments are mock data. This is not a Bajaj Finance product.

- **Call the agent:** https://sisonpiy-droid.github.io/bajaj-emi-reminder-agent/
- **Eval set:** [tests/tests.md](tests/tests.md) (25 scenarios)
- **Test log:** [tests/results.md](tests/results.md), failures included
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

## Setup

1. Python 3 with `certifi`. Nothing else to install.
2. Create `.env.txt` with `BOLNA_API_KEY=...`. The class API key is read from `pack.txt`. Both files are gitignored.
3. `python scripts/bolna.py check` validates the config. `python scripts/bolna.py push` creates or updates the agent.
4. `python scripts/call_lab.py` serves a local page at http://localhost:8765 to call the agent with your microphone or a scripted caller.
5. `python scripts/bolna.py run <call id>` prints one call: turns, tool calls and latency.
