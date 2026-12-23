# One-page note: Asha, an EMI reminder agent for Bajaj Finance

**What she does.** Asha calls a borrower, checks loan ID and date of birth, says the EMI amount and due date, and then saves a promise to pay or creates a payment link. She saves nothing without a clear yes. All data is mock.

**Try it:** https://sisonpiy-droid.github.io/bajaj-emi-reminder-agent/

## Does it work?

21 of 25 tests pass, and 10 of those failed at first ([test log](tests/results.md)). Three more end in a promised human follow-up. It is not a live transfer, because no phone number is connected in this demo. Hindi works, but one line came out in English. Tested in my development account. The same agent was then copied to the submitted account and checked with one call.

## Speed

| | Median | Worst |
|---|---|---|
| Gap the caller hears before a reply | 1.90 s | 4.45 s |
| Part spent on the language model and voice | 0.82 s | 2.56 s |
| Loan system answer | 0.41 s | 1.23 s |

The first row is measured from 40 call recordings (165 replies). The other two come from Bolna's own log. About 1 second goes on noticing that the caller has stopped and carrying the sound, so that is the first thing to improve.

## Cost per call

- Bolna charged 5.5 US cents a minute, in 30-second steps.
- The median finished call cost 8.25 US cents, about ₹7.7 at [₹92.79 to the dollar](https://upstox.com/news/market-news/latest-updates/rupee-vs-dollar-dec-22-domestic-currency-logs-5th-straight-session-of-loss-slips-39-paise-to-92-79/article-205466/). The most expensive cost ₹12.8.
- Phone charges for real outbound calls still need to be confirmed with Bolna.

## Business case (estimates)

| Per month | People only | Asha first |
|---|---|---|
| Cost of a 2-minute call | ₹24 | ₹10.2 |
| Calls | 10 lakh | 10 lakh |
| Passed to a person | All | 30% |
| Total | ₹2.40 crore | ₹1.74 crore |

- **Saving:** about ₹66 lakh a month. A ₹30 lakh set-up is paid back in about 2 weeks at full volume, or about 9 months at 50,000 calls a month.
- **If we are wrong:** about ₹18 lakh (₹20 a call, 40% passed to a person) to ₹170 lakh (₹34 a call, 20% passed).
- **Limit:** if more than 57% of calls need a person, the saving is gone.
- **Volume:** [128.85 million customers](https://upstox.com/news/market-news/earnings/bajaj-finance-q2-results-profit-soars-29-yo-y-to-6-367-crore-nii-grows-to-13-335-crore-check-numbers/article-202104/) is sourced. That 1 in 4 has a live loan, and that 3% of those need a call each month, are our estimates.
- **Cost of a person:** ₹12 a minute, the lowest of the [₹12 to ₹17 a voice AI vendor gives for metros. It gives ₹6 to ₹10 for smaller cities](https://www.tribuneindia.com/news/business/the-real-cost-gap-between-ai-voice-agents-and-human-telecallers-voxturn-crunches-the-numbers/).
- The 30% passed to a person and the set-up cost are our estimates. The pilot replaces them with real numbers.
