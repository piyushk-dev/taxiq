# TaxIQ

TaxIQ gives an Indian family plain answers about its money. You pick what is going on, type a few numbers, and get the answer, the working behind it, and what to do next. The maths runs on your phone. TaxIQ sells nothing and never names a fund, policy or lender.


## Who it is for

| Person | When they open it | What TaxIQ does first |
| --- | --- | --- |
| First job | First salary, an LIC policy bought by family, a card offer | Orders the first steps: clear costly debt, build a 6-month cushion, then invest |
| Salaried with loans | Bank raised the rate, bonus arrived, EMIs feel heavy | Shows the new end date, what a prepayment saves, the fastest way out of debt |
| Family money person | Parents retire, someone is in hospital, someone dies | How long the money lasts, what the insurer pays, a claims checklist |
| Anyone being sold something | A "guaranteed" plan, a "no-cost EMI", a call from "police" | The real return, the real cost, or a scam warning with the right helpline |

## What it does

Every situation is one screen. The same engine also answers through the MCP server.

| Situation | The question it answers | Engine tool |
| --- | --- | --- |
| Someone is in hospital | How much of this bill does the insurer pay? Was my cut claim fair? | `hospital_bill`, `claim_cut` |
| Is this a scam? | Does this match a known scam pattern? What do I do now? | `scam_check` |
| Someone in the family passed away | What do we claim, in what order, with which papers? | `after_a_death` |
| My EMIs or card bills feel heavy | How do I get out fastest? What does the minimum due cost? Is one loan cheaper? | `debt_plan`, `card_minimum`, `consolidate` |
| My loan rate changed, or I want to pay it off early | When does my loan end now? What does a prepayment save? | `rate_reset`, `prepay` |
| Someone is selling me a policy or plan | What does this plan really earn against an FD? When does the free-look period end? | `policy_return` |
| I'm buying something on EMI | Is this "no-cost EMI" free? | `true_cost` |
| I got my first salary | What do I do first, and from which month can I invest? | `first_salary` |
| I got a bonus or a lump sum | Prepay the loan or invest, after a cushion? | `windfall` |
| I want to save for something | How much a month for a goal or retirement? What does a SIP become? | `goal`, `retirement`, `sip` |
| We're buying a home | Cash needed, the EMI, and its share of our pay? | `buy_house` |
| My family depends on my income | How much would my family need if my income stopped? | `life_cover` |
| My parents are retiring | How long does their money last? How much a month is safe? | `parents_retiring` |
| My money | What does the family have and owe? What needs fixing? | `money_summary` |

Each answer has the same parts:

1. A verdict (good news, worth a look, act now) and one sentence with the result.
2. The numbers the sentence does not already say, a dated plan or a chart where they help.
3. What the answer assumes, with a link back to change it.
4. The working, line by line, with the rule behind it.
5. What would change the result.
6. What to do, with deadlines and the right official links, and what is good to know.
7. Send on WhatsApp and save as PDF.

## How it works

```
 web/ (React, Vite, TypeScript)           src/taxiq_money/ (plain Python, no dependencies)
 ------------------------------           ------------------------------------------------
 situations.ts  every situation ─┐        loans.py      EMIs, rate resets, prepaying, cards, debt plans
 pages/         home, situation, ├ Pyodide grow.py       SIPs, goals, retirement, how long money lasts
                My money, About  │ in the  cover.py      hospital bills, cut claims, life cover, policies
 components/    fields, answer,  │ browser scam.py       scam signs and what to do
                chart            ┘        moments.py    life situations built from the above
 My money: localStorage                   household.py  the family money file and its alerts
                                          api.py        one entry point: a tool name and JSON
 AI assistants ─ MCP (taxiq-money-mcp) ─┘
```

- **On the device.** The browser downloads the engine once and runs it with Pyodide. Nothing a person types leaves the phone. The money file lives in the browser and can be saved as a JSON file.
- **One source.** The app reads its lists (scam signs, account types) and the home-page example from the engine, so the two never disagree. Every card uses one rule (monthly rate plus GST, minimum due 5%), so the same card gives the same answer in every tool.
- **Tested.** `tests/money` holds hand-worked cases (bank EMI tables, the SIP formula, a hospital bill worked line by line). Two tests guard against redundancy: no big figure repeats the headline, and every linked step names its link inside the sentence.

## What people told us

Reddit blocks automated tools, so these come from thread titles and excerpts in search results.

| Problem | What people post | Where TaxIQ answers |
| --- | --- | --- |
| Hospital pays less than expected | [₹3,500 room on a ₹3,000 cap cut every bill item](https://www.reddit.com/r/IndiaInvestments/comments/mf26sm/) | Someone is in hospital |
| Bank stretches the loan | [Rate 6.9% to 9.2%, tenure 20 to 75 years](https://www.reddit.com/r/personalfinanceindia/comments/1avcnke/) | My loan rate changed |
| Debt spiral | [₹17 lakh across loans, cards and apps](https://www.reddit.com/r/personalfinanceindia/comments/1cw79uf/), [nine loan apps](https://www.reddit.com/r/personalfinanceindia/comments/18pvmaf/) | My EMIs or card bills feel heavy |
| Mis-selling | [Mother went to open an FD, came back with a policy](https://www.reddit.com/r/personalfinanceindia/comments/1bb6fza/), [surrender value 30% in year 2](https://www.reddit.com/r/personalfinanceindia/comments/1b4opya/) | Someone is selling me a policy |
| "No-cost" EMI charges | [Card adds ₹119 plus GST to each EMI](https://www.reddit.com/r/personalfinanceindia/comments/17mmle8/) | I'm buying something on EMI |
| After a death | [Father passed away, what next](https://www.reddit.com/r/personalfinanceindia/comments/1cr35q4/), [family has no list of his investments](https://www.reddit.com/r/IndiaInvestments/comments/qh3y17/) | Someone passed away, My money |
| First salary | [What do I do first](https://www.reddit.com/r/personalfinanceindia/comments/15jim23/) | I got my first salary |
| Bonus | [Prepay the loan or invest ₹13 lakh](https://www.reddit.com/r/personalfinanceindia/comments/1bkpbqh/) | I got a bonus |
| Parents' money | [Both parents retired today](https://www.reddit.com/r/IndiaInvestments/comments/rsurwe/) | My parents are retiring |
| Distrust of money apps | [Groww's data policy](https://www.reddit.com/r/IndiaInvestments/comments/wgqix1/), [people build apps that keep data on the phone](https://www.reddit.com/r/IndiaInvestments/comments/d5v74d/) | Everything runs on the device |

The numbers behind the need:

| Signal | Number | Source |
| --- | --- | --- |
| Unique demat investors, Sep 2025 | over 12 crore | [Free Press Journal](https://www.freepressjournal.in/business/india-adds-235-lakh-new-demat-accounts-in-fy26-unique-demat-investors-cross-12-crore-economic-survey) |
| SEBI-registered investment advisers, Mar 2026 | about 1,000 | [News On AIR](https://www.newsonair.gov.in/sebi-expresses-concern-over-decline-in-number-of-registered-investment-advisers/) |
| Unclaimed mutual fund money, FY 2025-26 | ₹3,811 crore | [Cafemutual](https://cafemutual.com/news/industry/38475-unclaimed-mutual-fund-money-rises-153-in-three-years-to-rs-3811-crore) |
| Insurance Samadhan grievances resolved since 2019 | over 20,000 | [StartupTalky](https://startuptalky.com/news/insurance-samadhan-q2-report-mis-selling-claims/) |

## Where we stand

| Who | What they do | How they earn | What they miss |
| --- | --- | --- | --- |
| Groww ([GR-1](https://entrackr.com/news/groww-showcases-ai-powered-investing-tools-at-groww-next-2026-11168623)), Zerodha ([Kite MCP](https://zerodha.com/products/mcp/)) | Investing, AI on your portfolio | Trading and products | Loans, insurance, family |
| [INDmoney](https://www.indmoney.com/), [FOLO](https://yourstory.com/2025/11/folo-wants-to-redefine-net-worth-management), [Pivot.Money](https://apps.apple.com/in/app/pivot-money-networth-tracker/id6746093850) | Net worth, family tracking, nominee checks | Broking, advice | What to do next in a situation |
| [Ditto](https://joinditto.in/articles/general/dittos-cut/), [Policy Check](https://policycheck.online/), [Gaido](https://policygaido.com/), [Zyra](https://heyzyra.ai/blog/best-health-insurance-india) | Insurance advice and policy checks | Mostly commission; Policy Check charges ₹299 a year | Everything outside insurance |
| [Insurance Samadhan](https://www.businesstoday.in/amp/personal-finance/insurance/story/this-startup-helps-customers-fight-insurance-claim-rejection-243124-2020-01-28) | Fights rejected claims | A share of the money recovered | Before the claim goes wrong |
| [FREED](https://yourstory.com/2026/02/debt-relief-platform-freed-raises-rs-60-crore-funding-led-aavishkaar-capital) | Debt settlement and consolidation | Fees | Before you are in trouble |
| [finpe](https://www.tribuneindia.com/news/business/ex-shriram-finance-digital-growth-leader-launches-finpe-app-indias-first-data-driven-home-loan-savings-platform) | Home-loan savings report | Referrals | Other loans, cards |
| Fee-only advisers | Full plans | ₹10,000 or more a year | Scarce: about 1,000 for 12 crore investors |

TaxIQ covers every situation in one place, shows its working, keeps data on the phone, and earns nothing from what people choose. It loses on reach and trust today: it cannot file, trade or give a human opinion, and it has no users yet. Several of these players can copy single features. The defence is breadth with checkable numbers and no product to push.

## Lines we do not cross

- **No product picks.** Advice on buying or selling securities needs SEBI registration. TaxIQ compares only the options a person names.
- **No logins and no money movement.** TaxIQ never signs in to a bank, broker or insurer.
- **No account aggregator.** Aggregator data goes only to regulated institutions. TaxIQ uses what people type or save in their own file.
- **Rules stated only when checked.** Facts the app states (the 30-day free-look period, the room-rent rule's exceptions, four bank nominees, recovery calls between 8 am and 7 pm, the RBI loan-to-value caps) come from regulator notices or news reports of them. Facts we could not confirm, such as prepayment charges on floating-rate loans, the app does not state.

## Known limits

- Returns are assumptions the person picks (8%, 10% or 12%). The app says so on every answer that uses them.
- Policies differ. The hospital bill follows IRDAI's standard room-rent rule and lets the person switch to "cuts only the room rent".
- The debt plan treats each minimum payment as fixed. Real card minimums fall as the balance falls, so the real time to clear is a little longer.
- Stamp duty varies by state. The app asks for it.
- The bereavement checklist gives the common steps. Banks and fund houses each have their own forms.

## Next

1. Read CAS, Form 16 and bank statement PDFs on the device to fill My money.
2. Hindi, then two more languages. Mukta already supports Devanagari.
3. Work offline after the first visit (a service worker).
4. Moving abroad, marriage and a new child as situations.
5. A user study with 20 people from our batch and their parents.

Run it: see [web/README.md](../web/README.md).
