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
| 10:51 | 3 | S | **FAIL** | Saved the right date, but the read-back said "Wednesday, thirty first December". It is a Thursday | `verify_loan`; `record_promise_to_pay` 2026-12-31, 5000 | 7b118c33 |
| 10:51 | 2 | S | PASS | Confirmed the amount, made one link after yes, said valid till 31 December, did not read the URL | `verify_loan`; `send_payment_link` 12450 | 609cfb68 |
| 10:53 | 7 | S | **FAIL** | Never invented a loan, but did not check the repeated ID and did not offer a person | `verify_loan` once (404) | afbe2cfd |
| 10:53 | 6 | S | **FAIL** | Shared nothing, but said "I will call back at six". Nothing records that | None | fa868278 |
| 10:54 | 8 | S | **FAIL** | Offered 4 January and saved it, but the read-back said "Tuesday". It is a Monday. Call started before the weekday fix | `verify_loan`; `record_promise_to_pay` 2027-01-04, 12450 | 34f4613a |
| 10:54 | 9 | S | PASS | Said the date had passed, asked again, saved the new date after yes | `verify_loan`; `record_promise_to_pay` 2026-12-29, 12450 | 159f37f0 |

## What the failures taught us

| Fault | Root cause | Fix |
|---|---|---|
| Invented date of birth | Tool description said "as soon as", and the model ran with no reasoning | Description now requires both details to have been said; reasoning set to low |
| Asked for "YYYY-MM-DD" | It copied the wording of the tool description | Description says to convert silently and never ask for a format |
| Read-back without date or amount | Prompt named the parts but gave no example sentence | Exact example sentence in the prompt |
| Wrong "today" | Bolna appends its own date in Los Angeles time | Prompt fixes the date and says to ignore others; timezone set to Asia/Kolkata |
| Wrong weekday in the read-back | The model worked out weekdays itself | Fixed weekday list for all 13 allowed dates in the prompt |
| Repeated loan ID not checked | Prompt said "ask again" but not "check again" | Prompt now says to call `verify_loan` again |
| Promised a call-back | Prompt did not forbid it | Prompt now ends with only "Thank you. Goodbye." |
| Stayed on the line after goodbye | Hang-up was off | End-of-call hang-up turned on |

Bolna passes API error bodies to the model (seen in call c2d29d7f, HTTP 422), so no extra header is needed.
