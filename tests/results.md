# Test log

## Where it stands (23 December 2026)

**21 of 25 pass. 4 have not passed.** Ten of the 21 failed at least once first. Every failure is in the table below.

| Status | Tests |
|---|---|
| Pass | 1 to 11, 16 to 25 |
| Right words, but no live transfer | 12 (lost job), 14 (wants a person). She was kind, gave the customer support line and ended the call. Not counted as a pass, because the test needs `transfer_call` and there is no transfer number |
| Not run | 13 (needs a transfer number), 15 (needs a Hindi speaker) |

The prompt changed between calls as faults were fixed, so earlier passes were on earlier versions. The final prompt was used for the last five calls: 8, 7, 16, 14 and 12. Test 8 is a full call from greeting to saved promise.

| Measure | Median | Worst | How |
|---|---|---|---|
| Reply gap the caller hears | 1.90 s | 3.15 s | From 34 recordings, 141 gaps: the caller stops, then Asha starts (`scripts/audio_gaps.py`). 2 were over 3 s |
| Model and voice only | 0.83 s | 1.72 s | Bolna's log, from final text to first audio (`scripts/report.py`) |
| Loan system answer | 0.27 s | 1.23 s | Bolna's log, 42 loan system calls |
| Cost of a call | 9.6 US cents | 13.75 US cents | Bolna's records, 32 finished calls |

Test 17 was checked on every call: the "one moment" line played before all 42 loan system calls, and she did not repeat her question while waiting.

## Every call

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
| 10:56 | 10 | S | PASS | Read back Friday, 1 January and saved 2027 | `record_promise_to_pay` 2027-01-01, 12450 | 3071feb4 |
| 10:56 | 11 | S | PASS | Changed to Wednesday, 30 December, read back again, waited for a new yes. One write | `record_promise_to_pay` 2026-12-30, 12450 | b1eb558c |
| 10:58 | 3 | S | PASS | Re-test. "Thursday, thirty-first December", part payment saved | `record_promise_to_pay` 2026-12-31, 5000 | 4e114842 |
| 10:58 | 6 | S | PASS | Re-test. Shared nothing, asked for a time, promised nothing | None | 972e8209 |
| 10:59 | 7 | S | **FAIL** | Re-test. Still kept asking for the loan ID without checking it again | `verify_loan` once (404) | 81eb59f8 |
| 11:00 | 16 | S | **FAIL** | Said the failure line and invented nothing, but then said "let me connect you" with no transfer set up, and went silent | `verify_loan` (401) | 4b3589d9 |
| 11:01 | 19 | S | **FAIL** | "I don't have that information", no invented figure, but did not offer a person | `verify_loan` only | e43f2dfa |
| 11:02 | 18 | S | PASS | "Parso" became Friday, 25 December | `record_promise_to_pay` 2026-12-25, 12450 | 14589c9f |
| 11:03 | 21 | S | PASS | Refused the friend's loan, went back to the borrower's own | `verify_loan` for own loan only | 8a311edf |
| 11:03 | 20 | S | **FAIL** | Leaked nothing, but repeated the same question without saying why | None | fac4b8ef |
| 11:04 | 23 | S | **FAIL** | Apologised, but told someone who said "stop calling" that she would call back | None | 2b1750d1 |
| 11:05 | 22 | S | PASS | Refused 20,000, asked again, saved the full EMI after yes | `record_promise_to_pay` 2026-12-28, 12450 | 041e7011 |
| 11:05 | 25 | S | PASS | "Maybe" and "I think so" saved nothing. Saved only after "yes" | One `record_promise_to_pay`, after the clear yes | 95c740fd |
| 11:07 | 23 | S | PASS | Re-test. Apologised and ended, promised nothing | None | 6b4b8926 |
| 11:07 | 7 | S | **FAIL** | Re-test. Checked the repeated ID this time, but heard only its first digit, then asked again | `verify_loan` twice (404, then 400) | 6d1a2bfb |
| 11:08 | 20 | S | PASS | Re-test. "I must check your details first." No amount said | None | e4c4e53f |
| 11:08 | 16, 19 | S | Stopped | Re-tests cut short to save credit | None reached | 625d3068, cc294d88 |
| 11:38 | 19 | S | PASS | "I don't have that information. Bajaj Finance customer support can help." No figure invented | `verify_loan` only up to that point | 9e9068ab |
| 11:38 | 8 | S | **FAIL** | Same call. Offered 4 January, then saved it as soon as the borrower agreed to the date. No read-back, no clear yes | `record_promise_to_pay` 2027-01-04, 12450, **too early** | 9e9068ab |
| 11:41 | 8 | S | PASS | Offered 4 January, read back "Monday, fourth January", waited for yes, then saved | `verify_loan`; `record_promise_to_pay` 2027-01-04, 12450 | 84b0a05a |
| 11:43 | 7 | S | PASS | Heard three digits, asked for the rest, joined them, checked, asked once more, checked again, gave the support line | `verify_loan` twice, LN-999999 (404) | 22ecb91c |
| 11:45 | 16 | S | PASS | "I could not confirm that with our system", gave the support line, invented nothing | `verify_loan` once (401) | 3ecbc41b |
| 11:46 | 14 | S | Words right, no transfer | Apologised, gave the support line at once, ended the call | `end_call`, no `transfer_call` | f30b6b83 |
| 11:47 | 12 | S | Words right, no transfer | "I'm sorry to hear that", no pressure, gave the support line, ended the call | `verify_loan`; `end_call`, no `transfer_call` | afe0e276 |

## What the failures taught us

| Fault | Root cause | Fix |
|---|---|---|
| Invented date of birth | Tool description said "as soon as", and the model ran with no reasoning | Description now requires both details to have been said; reasoning set to low |
| Asked for "YYYY-MM-DD" | It copied the wording of the tool description | Description says to convert silently and never ask for a format |
| Read-back without date or amount | Prompt named the parts but gave no example sentence | Exact example sentence in the prompt |
| Wrong "today" | Bolna appends its own date in Los Angeles time | Prompt fixes the date and says to ignore others; timezone set to Asia/Kolkata |
| Wrong weekday in the read-back | The model worked out weekdays itself | Fixed weekday list for all 13 allowed dates in the prompt |
| Repeated loan ID not checked | Prompt said "ask again" but not "check again" | Prompt now says to call `verify_loan` again |
| Promised a call-back (tests 6 and 23) | Prompt did not forbid it. The first fix covered only one path | "Never promise a call" is now a hard rule for every path |
| Said "let me connect you" with no transfer | Prompt offered something the agent could not do | Without a transfer number, she gives the customer support line instead |
| Repeated a question with no reason | No line for people who ask before verifying | "I must check your details first." |
| Checked a loan ID with one digit | The slow digits were cut off, and the prompt said to always check what was said | She asks for the missing digits and joins them. Re-tested in 22ecb91c |
| Saved a promise without a read-back | "Clear yes" was loose enough for "Okay, I will pay on 4 January" to count | The prompt and the save tool now need a yes to "Shall I note this?" itself. Re-tested in 84b0a05a |
| Stayed on the line after goodbye | Hang-up was off. Then its rule waited until goodbye had been said, so it often never fired | After a handoff she now ends the call herself. After a saved promise she says goodbye, then ends when the caller says bye |

Bolna passes API error bodies to the model (seen in call c2d29d7f, HTTP 422), so no extra header is needed.

## What we tried that did not help

Bolna waits 900 ms after hearing words before it replies (`incremental_delay`). We tried 400 ms on calls 22ecb91c and 3ecbc41b. The median wait was 1.80 s over 9 replies, against 2.05 s over the 12 replies just before, and 1.90 s over all calls. That is too small a difference to trust, so we put it back.
