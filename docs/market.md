# Market and defensibility

Research done on 10 December 2026, from public pages. "Not found" means we did not find the feature on the app's website, app-store page or help pages. Some apps may have features they do not describe in public.

## Is the problem real in India?

| Figure | Period | Source | Kind |
| --- | --- | --- | --- |
| 5,00,59,252 of 19,72,48,697 NACH recurring debits (EMI, insurance premium and similar) were returned: 25.4% by count. A debit presented again after failing counts again, and all return reasons are included. | November 2026 | [NPCI NACH statistics](https://www.npci.org.in/product/nach/product-statistics) | Official |
| Bajaj Finance charges ₹700 to ₹1,200 for each bounced EMI on a personal loan. Banks add their own charge, for example ₹250 plus GST at SBI. | Current | [Bajaj Finserv fees page](https://www.bajajfinserv.in/all-fees-and-charges), [India.com on SBI](https://www.india.com/business/rs-295-deducted-from-your-sbi-saving-account-check-charges-and-how-to-avoid-it-5926819/) | Lender page; news |
| 81% of private-school parents said fees rose by 10% or more for 2025-26. 18,902 replies. | 2025 | [LocalCircles](https://www.localcircles.com/a/press/page/private-school-fee-increase) | Survey |
| Credit card spending rose from ₹2.04 lakh crore in September 2026 to ₹2.45 lakh crore in October 2026. | Sep to Oct 2026 | [Angel One, from RBI data](https://www.angelone.in/news/economy/credit-card-transactions-rise-32-to-683-million-in-october-2026-rbi-data-shows) | News of official data |
| UPI payments were ₹27.28 lakh crore in October 2025, the Diwali month, against ₹24.90 lakh crore in September. | Sep to Oct 2025 | [Business Standard, from NPCI](https://www.business-standard.com/amp/economy/news/upi-transactions-hit-record-high-of-rs-27-28-lakh-crore-in-oct-125110300839_1.html) | News of official data |
| Household debt was 45.5% of GDP. Non-housing retail loans were 58.4% of household debt. | September 2025 | [Business Today, from the RBI Financial Stability Report](https://www.businesstoday.in/latest/economy/story/indias-household-debt-rises-to-45-5-of-gdp-non-housing-retail-loans-account-for-58-4-show-data-544604-2026-07-22) | News of official data |
| 62% of Indian millennials and 55% of Gen Z live paycheque to paycheque. India sample of 809. | 2025 | [The Federal, on the Deloitte survey](https://thefederal.com/category/business/deloittes-survey-how-indians-are-living-paycheque-to-paycheque-250076) | Survey |

Household financial savings are not a strong argument: they rose from 5.3% of GDP in 2022-23 to 7.0% in 2024-25 on the new GDP series ([RBI Bulletin, June 2026](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24298)).

## What Indian apps do

We checked 15 apps for four features: a forecast of next month, yearly costs turned into a monthly set-aside, a safe-to-save amount, and a warning before a debit bounces.

| App | Forecast | Set-aside | Safe to save | Before a bounce | Data |
| --- | --- | --- | --- | --- | --- |
| INDmoney | Not found | Not found | Not found | Compares card dues with the bank balance | Linked accounts |
| CRED Money | Not found | Not found | Not found | Reminders for EMIs, SIPs, rent and premiums | Linked accounts (Account Aggregator) |
| Jupiter | Not found | Not found | Not found | A list of upcoming bills | Its account or linked accounts |
| axio | Not found | Not found | Not found | Bill reminders | Reads bank SMS |
| Spenco | Month-end balance, one figure | Not found | Not found | Days until money runs out | Bank emails forwarded to it |
| Google Pay, Paytm | Not found | Not found | Not found | Bill reminders | Its own UPI history |
| ICICI iMobile, SBI YONO | Not found | Not found | Not found | Bill and autopay reminders | The bank's own data |
| HDFC, Axis, PhonePe, ET Money | Not found | Not found | Not found | Not found | |

Fi Money stopped banking in its app in March 2026 ([TechCrunch](https://techcrunch.com/2026/03/11/india-neobank-fi-winds-down-banking-services-on-its-platform)).

Closest competitor: Spenco. It projects the month-end balance from salary date, EMIs, SIPs and recent spending. We found no range, no yearly costs and no safe-to-save amount. Data goes to its servers.

## The idea abroad

| App | Feature | Sign of demand |
| --- | --- | --- |
| YNAB, US | "True expenses": yearly bills split into monthly amounts ([YNAB](https://www.ynab.com/blog/understanding-your-true-expenses-the-power-of-rule-two)) | $14.99 a month |
| Monarch, US | Balance forecast from bills ([Monarch help](https://help.monarch.com/hc/en-us/articles/48344305092244-Forecasting-in-Monarch)) | Raised $75 million in 2025 ([Monarch](https://www.monarch.com/blog/series-b)) |
| Simplifi, US | Cash flow projected up to 12 months ([Quicken](https://quicken.com/features/projected-cashflow)) | |
| Monzo, UK | A warning the day before a direct debit may fail ([Monzo community forum](https://community.monzo.com/t/implemented-warning-of-insufficient-funds-for-direct-debit/45792)) | |

None of them reads Indian bank data.

## What could defend TaxIQ

- An Indian money calendar: school fees, LIC and health premiums, and Diwali, found in each family's own statement and turned into a monthly set-aside. We found this in no Indian app.
- Nothing on a server. The statement never leaves the device. The DPDP Rules were notified on 14 November 2025 ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655)); most duties start in 2027, with fines up to ₹250 crore. The Act does not cover data a person processes for personal use (section 3(c)(i)); whether that covers TaxIQ is our reading, not legal advice.
- A tested forecast, with its error and range published against simpler methods ([evaluation.md](evaluation.md)).

## The weak point

Pasting a CSV is effort, and big apps already have linked accounts. Account Aggregator links over 310 million accounts ([Sahamati, September 2026](https://sahamati.org.in/?p=1274421)). Only entities regulated by RBI, SEBI, IRDAI or PFRDA can receive that data ([Setu](https://setu.co/blog/licences-for-fintechs-to-go-live-on-account-aggregator)), so the route is a bank as partner, running the engine inside its app.
