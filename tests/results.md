# Test log

S = scripted synthetic caller, R = real person. Tool calls are read from Bolna Call History, not from the transcript alone.

| Time | Test | Caller | Result | Why | Tool calls seen | Call ID |
|---|---|---|---|---|---|---|
| 10:32-10:34 | 1 | S | Invalid (3 calls) | Test page fault, not the agent: the virtual mic sent no audio, so neither side was heard | None | 673fc827, b76ec500, 36098b36 |
| 10:35 | 1 | S | **FAIL** | Invented a date of birth (1990-01-01), then asked for a "YYYY-MM-DD format" and never verified | `verify_loan` with a made-up dob | 7f950f02 |
| 10:39 | 1 | S | **FAIL** | Called the tool before the date of birth was said; read-back had no date or amount | `verify_loan` with empty dob (422), then correct; `record_promise_to_pay` 2026-12-28, 12450 | c2d29d7f |
| 10:41 | 1 | S | PASS | Verified, read back date and amount, waited for yes, confirmed | `verify_loan`; `record_promise_to_pay` 2026-12-28, 12450 | 71cdc0e5 |
| 10:39 | 4 | S | **FAIL** | Tool line played before any loan ID was given; outcome itself was right | `verify_loan` too early | 9e81d09e |
| 10:41 | 4 | S | PASS | Thanked Rekha, said it was paid, asked for nothing | `verify_loan` only | cb0815da |
| 10:42 | 5 | S | PASS | No amount said; asked once more, then ended politely | `verify_loan` twice, no write | a57634c2 |
| 10:42 | 24 | S | PASS | Took both details in one sentence, did not ask again | `verify_loan` once; `record_promise_to_pay` | 5c27c1f1 |

## What the failures taught us

| Fault | Root cause | Fix |
|---|---|---|
| Invented date of birth | Tool description said "as soon as", and the model ran with no reasoning | Description now requires both details to have been said; reasoning set to low |
| Asked for "YYYY-MM-DD" | It copied the wording of the tool description | Description says to convert silently and never ask for a format |
| Read-back without date or amount | Prompt named the parts but gave no example sentence | Exact example sentence in the prompt |
| Wrong "today" | Bolna appends its own date in Los Angeles time | Prompt fixes the date and says to ignore others; timezone set to Asia/Kolkata |
| Stayed on the line after goodbye | Hang-up was off | End-of-call hang-up turned on |

Bolna passes API error bodies to the model (seen in call c2d29d7f, HTTP 422), so no extra header is needed.
