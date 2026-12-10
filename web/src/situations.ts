// Every situation the app handles, defined once. Forms, tabs and answers are built from this list.

import type { IconName } from "./components/Icon";
import SAMPLE_STATEMENT from "./sample-statement.csv?raw";

/** Where a field can be filled from the family's money file. */
export type Prefill = "take_home" | "essentials" | "liquid" | "card_balance" | "health_sum" | "debts";

interface Base {
  label: string;
  help?: string;
  /** Fields the person may leave empty. Everything else is checked before the engine runs. */
  optional?: boolean;
  /** Shown only after "Add more detail". */
  more?: boolean;
  from?: Prefill;
}

export type Column =
  | { name: string; label: string; type: "text"; placeholder?: string }
  | { name: string; label: string; type: "money" | "percent" | "number"; loanOnly?: boolean }
  | { name: string; label: string; type: "select"; options: [string, string][] };

export type FieldSpec =
  | (Base & { type: "money" | "number" | "percent" | "text" | "date"; placeholder?: string; value?: string })
  | (Base & { type: "select"; options: [string, string][]; value: string })
  | (Base & { type: "longtext"; placeholder?: string; rows?: number; file?: boolean })
  | (Base & { type: "check" })
  | (Base & { type: "checks"; options: [string, string][] })
  | (Base & { type: "signs" })
  | (Base & { type: "person" })
  | (Base & { type: "list"; add: string; columns: Column[]; rows: number; item?: string });

export interface Tab {
  label?: string;
  short?: string; // label on small screens
  tool: string;
  fields: Record<string, FieldSpec>;
  /** Sample numbers. Omit where a made-up example would be out of place. */
  example?: Record<string, unknown>;
  /** Text on the main button. Default: "Work it out". */
  submit?: string;
  /** An urgent line shown above the form, with a link. */
  notice?: { text: string; href: string; link: string };
  /** The boxes say what happened, such as a hospital bill. The first change clears every sample box. */
  facts?: boolean;
}

export interface Situation {
  id: string;
  icon: IconName;
  title: string;
  lead: string;
  /** Other words people use for this, for search. */
  keywords: string;
  tabs: Tab[];
}

/** A fixed growth rate, for answers that compare a few simple choices. */
const GROWTH: FieldSpec = {
  type: "select", label: "Growth a year to assume", value: "10",
  options: [["8", "8%"], ["10", "10%"], ["12", "12%"]],
  help: "Careful, middle and hopeful. No one can promise a return, so try all three.",
};

const SHARES: FieldSpec = {
  type: "select", label: "Share of the money in shares", value: "auto",
  options: [["auto", "By years"], ["0", "0%"], ["30", "30%"], ["50", "50%"], ["70", "70%"], ["100", "100%"]],
  help: "Shares here means a Nifty 50 index fund. The rest earns the FD rate. By years: less in shares when you need the money soon.",
};

const OUTLOOK: FieldSpec = {
  type: "select", label: "Share returns from here on", value: "slower",
  options: [["same", "Like 2000–2024"], ["slower", "2% a year less"], ["much_slower", "4% a year less"]],
  help: "The model replays real Nifty 50 years. The future may be slower than the past, so by default each year earns 2% less than it did.",
};

const FD_RATE: FieldSpec = { type: "percent", label: "FD rate", value: "7", more: true, help: "Before tax." };

const STATEMENT: FieldSpec = {
  type: "longtext", label: "Your bank statement", file: true, rows: 7,
  placeholder: "Date, description, withdrawal, deposit, balance",
  help: "Download it from net banking as a CSV file, or copy the rows from the statement and paste them. A year works best: TaxIQ then finds the costs that come once a year, such as school fees.",
};

const DEBTS: FieldSpec = {
  type: "list", label: "Your loans and cards", add: "Add a loan or card", from: "debts", rows: 1,
  help: "For a card, use the monthly rate on the statement. For a loan, use the yearly rate and the EMI.",
  columns: [
    { name: "name", label: "Name", type: "text", placeholder: "HDFC card" },
    { name: "kind", label: "Type", type: "select", options: [["card", "Card"], ["loan", "Loan"]] },
    { name: "balance", label: "Still owed", type: "money" },
    { name: "rate", label: "Rate", type: "percent" },
    { name: "min_payment", label: "EMI", type: "money", loanOnly: true },
  ],
};

const EXAMPLE_DEBTS = [
  { name: "HDFC card", kind: "card", balance: "1,50,000", rate: "3.5" },
  { name: "Personal loan", kind: "loan", balance: "4,00,000", rate: "14", min_payment: "12,000" },
];

export const GROUPS: { title: string; situations: Situation[] }[] = [
  {
    title: "Forecasts",
    situations: [
      {
        id: "forecast", icon: "trend", title: "Where will my money go next month?",
        lead: "Paste your bank statement. TaxIQ predicts next month's spending, says how much is safe to save, and warns you before your balance runs short.",
        keywords: "statement spending budget forecast predict prediction expense next month balance cash flow bounce emi salary category subscription unusual model ai",
        tabs: [
          {
            label: "Next month's spending", short: "Spending", tool: "spending", submit: "Forecast",
            example: { statement: SAMPLE_STATEMENT },
            fields: {
              statement: STATEMENT,
              monthly_income: { type: "money", label: "Money in a month", optional: true, more: true, help: "Leave empty to use the credits in the statement." },
            },
          },
          {
            label: "Will my balance last?", short: "Balance", tool: "cash_flow", submit: "Forecast",
            example: { statement: SAMPLE_STATEMENT, days_ahead: "30" },
            fields: {
              statement: STATEMENT,
              days_ahead: { type: "number", label: "Days to look ahead", value: "30" },
              balance_now: { type: "money", label: "Balance today", optional: true, help: "Leave empty to use the last balance in the statement." },
              keep_minimum: { type: "money", label: "Minimum balance your bank asks for", optional: true, more: true },
            },
          },
        ],
      },
      {
        id: "invest", icon: "chart", title: "What will my investments grow to?",
        lead: "A forecast from 25 years of real Nifty 50 returns: the likely amount, a bad case and a good case.",
        keywords: "sip mutual fund invest investment returns nifty index fund forecast predict prediction xirr cagr stock market shares grow lumpsum fd compare model",
        tabs: [
          {
            label: "SIP forecast", short: "SIP", tool: "sip", submit: "Forecast",
            example: { monthly_amount: "10,000", years: "15", shares_pct: "auto", outlook: "slower", step_up_pct: "10" },
            fields: {
              monthly_amount: { type: "money", label: "Amount a month" },
              years: { type: "number", label: "Years" },
              shares_pct: SHARES,
              outlook: OUTLOOK,
              step_up_pct: { type: "percent", label: "Raise it each year by", optional: true, help: "Many people raise the SIP with each pay rise." },
              have_now: { type: "money", label: "Invested already", optional: true, more: true },
              fd_rate: FD_RATE,
            },
          },
          {
            label: "What it really earned", short: "Real return", tool: "real_return",
            example: { monthly_amount: "5,000", months_invested: "36", value_now: "2,25,000" },
            fields: {
              value_now: { type: "money", label: "What it is worth today", help: "In your fund app or statement." },
              months_invested: { type: "number", label: "Months you have invested" },
              monthly_amount: { type: "money", label: "Amount a month", optional: true },
              lump_sum: { type: "money", label: "One-time amount at the start", optional: true },
              fd_rate: FD_RATE,
            },
          },
        ],
      },
      {
        id: "save", icon: "target", title: "I want to save for something",
        lead: "A home, a wedding, a child's education or retirement: the monthly amount, and your chance of getting there.",
        keywords: "sip mutual fund goal wedding education car retirement corpus step up chance probability forecast",
        tabs: [
          {
            label: "A goal", short: "A goal", tool: "goal",
            example: { goal_name: "a car", goal_today: "8,00,000", years: "4", have_now: "50,000", shares_pct: "auto", outlook: "slower", inflation_pct: "6" },
            fields: {
              goal_name: { type: "text", label: "What for", optional: true, placeholder: "a car" },
              goal_today: { type: "money", label: "What it costs today" },
              years: { type: "number", label: "Years from now" },
              have_now: { type: "money", label: "Saved for it already", optional: true },
              shares_pct: SHARES,
              outlook: { ...OUTLOOK, more: true },
              inflation_pct: { type: "percent", label: "Prices rise each year", value: "6" },
              fd_rate: FD_RATE,
            },
          },
          {
            label: "Retirement", short: "Retirement", tool: "retirement",
            example: { age: "28", retire_at: "55", monthly_need_today: "50,000", saved_now: "3,00,000", shares_pct: "auto", outlook: "slower", live_to: "85" },
            fields: {
              age: { type: "number", label: "Your age" },
              retire_at: { type: "number", label: "Age you want to stop working", value: "60" },
              monthly_need_today: { type: "money", label: "Monthly costs in today's money" },
              saved_now: { type: "money", label: "Saved for retirement already", optional: true, help: "EPF, PPF, NPS, funds." },
              shares_pct: SHARES,
              outlook: { ...OUTLOOK, more: true },
              live_to: { type: "number", label: "Plan until age", value: "85" },
              fd_rate: FD_RATE,
            },
          },
        ],
      },
    ],
  },
  {
    title: "Something happened",
    situations: [
      {
        id: "hospital", icon: "hospital", title: "Someone is in hospital",
        lead: "See how much of the bill your health cover pays, and check a claim the insurer cut.",
        keywords: "health insurance mediclaim claim cashless reimbursement room rent co-pay copay TPA discharge bill surgery ICU deduction",
        tabs: [
          {
            label: "Check a bill", short: "Check a bill", tool: "hospital_bill", facts: true,
            example: {
              sum_insured: "5,00,000", room_cap_per_day: "5,000", room_rent_per_day: "7,500", days: "4", bill_total: "2,18,000", not_covered: "3,000", copay_pct: "10",
              doctor_fees: "40,000", surgery: "1,00,000", nursing: "8,000", medicines: "25,000", tests: "12,000",
            },
            fields: {
              sum_insured: { type: "money", label: "Sum insured", help: "On the first page of the policy.", from: "health_sum" },
              room_cap_per_day: { type: "money", label: "Room-rent limit a day", optional: true, help: "Leave empty if there is none. If the limit is a share of the sum insured, such as 1%, enter that amount." },
              room_rent_per_day: { type: "money", label: "Room rent the hospital charges a day" },
              days: { type: "number", label: "Days in hospital" },
              bill_total: { type: "money", label: "Bill total", optional: true, help: "Enough for a quick answer. Add the bill parts for the exact amount." },
              copay_pct: { type: "percent", label: "Co-pay", optional: true, help: "Your share of every claim. Common in policies for parents." },
              not_covered: { type: "money", label: "Items the policy does not pay", optional: true, help: "Registration, toiletries, attendant food." },
              doctor_fees: { type: "money", label: "Doctor and surgeon fees", optional: true, more: true },
              surgery: { type: "money", label: "Operation theatre and procedure", optional: true, more: true },
              nursing: { type: "money", label: "Nursing and hospital services", optional: true, more: true },
              icu: { type: "money", label: "ICU charges", optional: true, more: true },
              medicines: { type: "money", label: "Medicines and consumables", optional: true, more: true },
              implants: { type: "money", label: "Implants and devices", optional: true, more: true, help: "Stents, lenses, plates." },
              tests: { type: "money", label: "Tests and scans", optional: true, more: true },
              deductible: { type: "money", label: "Deductible", optional: true, more: true, help: "An amount you pay yourself before the cover starts. Most policies have none." },
              cut_only_room: { type: "check", label: "My policy cuts only the room rent, not the other charges", more: true },
            },
          },
          {
            label: "My claim was cut", short: "Claim was cut", tool: "claim_cut", facts: true,
            example: { bill_total: "2,18,000", insurer_paid: "1,10,000", sum_insured: "5,00,000", room_rent_per_day: "7,500", days: "4", room_cap_per_day: "5,000", copay_pct: "10", not_covered: "3,000" },
            fields: {
              bill_total: { type: "money", label: "Bill total" },
              insurer_paid: { type: "money", label: "What the insurer paid", help: "On the settlement letter." },
              sum_insured: { type: "money", label: "Sum insured", from: "health_sum" },
              room_rent_per_day: { type: "money", label: "Room rent the hospital charged a day", optional: true },
              days: { type: "number", label: "Days in hospital", optional: true },
              room_cap_per_day: { type: "money", label: "Room-rent limit a day", optional: true },
              copay_pct: { type: "percent", label: "Co-pay", optional: true },
              not_covered: { type: "money", label: "Items the letter lists as not payable", optional: true },
              doctor_fees: { type: "money", label: "Doctor and surgeon fees", optional: true, more: true },
              surgery: { type: "money", label: "Operation theatre and procedure", optional: true, more: true },
              nursing: { type: "money", label: "Nursing and hospital services", optional: true, more: true },
              icu: { type: "money", label: "ICU charges", optional: true, more: true },
              medicines: { type: "money", label: "Medicines and consumables", optional: true, more: true },
              implants: { type: "money", label: "Implants and devices", optional: true, more: true },
              tests: { type: "money", label: "Tests and scans", optional: true, more: true },
            },
          },
        ],
      },
      {
        id: "scam", icon: "shield", title: "Is this a scam?",
        lead: "Paste the message, or tick what happened on the call. Get a straight answer and the right helpline.",
        keywords: "fraud otp kyc digital arrest police cbi customs courier parcel upi lottery prize job task telegram trading tips whatsapp group app loan sms message link",
        tabs: [{
          label: "Check a message", short: "Message", tool: "message_check", submit: "Check it",
          notice: { text: "Already lost money? Call 1930 now. The sooner you call, the more the bank can stop.", href: "tel:1930", link: "Call 1930" },
          example: { text: "Dear customer, your electricity power will be disconnected tonight at 9:30 pm because your last bill was not updated. Call our officer now on 9876501234." },
          fields: {
            text: { type: "longtext", label: "The message", rows: 5, placeholder: "Paste the SMS, WhatsApp or email here", help: "Two trained models read the text. Do not paste OTPs or passwords." },
          },
        }, {
          label: "A call or an offer", short: "Call or offer", tool: "scam_check", submit: "Check it",
          notice: { text: "Already lost money? Call 1930 now. The sooner you call, the more the bank can stop.", href: "tel:1930", link: "Call 1930" },
          fields: {
            already_paid: { type: "check", label: "I have already paid or shared a code" },
            signs: { type: "signs", label: "What happened" },
            promised_return_pct: { type: "percent", label: "Return they promised", optional: true },
            return_period: { type: "select", label: "Per", value: "year", options: [["year", "year"], ["month", "month"]] },
            guaranteed: { type: "check", label: "They said it is guaranteed" },
          },
        }],
      },
      {
        id: "death", icon: "clipboard", title: "Someone in the family passed away",
        lead: "A claims checklist for what they held, in the order to do it.",
        keywords: "death died passed away claim nominee legal heir succession certificate transmission bank account insurance claim",
        tabs: [{
          tool: "after_a_death",
          submit: "Make my checklist",
          fields: {
            kinds: {
              type: "checks", label: "What they had",
              options: [["bank", "Bank accounts or FDs"], ["mutual_fund", "Mutual funds"], ["shares", "Shares"], ["epf", "EPF"], ["life_cover", "Life insurance"], ["health_cover", "Health insurance"], ["other_loan", "Loans or cards"], ["property", "Property"], ["vehicle", "Vehicle"]],
            },
            owner: { type: "person", label: "Also check what My money lists for", optional: true, help: "Adds their accounts and shows which ones have no nominee." },
          },
        }],
      },
    ],
  },
  {
    title: "Loans and offers",
    situations: [
      {
        id: "debts", icon: "card", title: "My EMIs or card bills feel heavy",
        lead: "Find the fastest way out, and what paying only the minimum costs.",
        keywords: "credit card emi debt minimum due personal loan app loan consolidate balance transfer recovery agent payoff",
        tabs: [
          {
            label: "Plan to be debt-free", short: "Payoff plan", tool: "debt_plan", facts: true,
            example: { debts: EXAMPLE_DEBTS, monthly_budget: "30,000" },
            fields: { debts: DEBTS, monthly_budget: { type: "money", label: "What you can pay towards debts each month" } },
          },
          {
            label: "Card minimum due", short: "Minimum", tool: "card_minimum",
            example: { outstanding: "1,50,000", monthly_rate_pct: "3.5", fixed_payment: "15,000" },
            fields: {
              outstanding: { type: "money", label: "Card balance", from: "card_balance" },
              monthly_rate_pct: { type: "percent", label: "Interest a month", value: "3.6", help: "On your card statement, usually 3% to 3.75%." },
              fixed_payment: { type: "money", label: "What you could pay each month instead", optional: true },
            },
          },
          {
            label: "One loan for all", short: "One loan", tool: "consolidate", facts: true,
            example: { debts: EXAMPLE_DEBTS, new_rate: "14", new_years: "3", fee_pct: "2", monthly_budget: "30,000" },
            fields: {
              debts: DEBTS,
              monthly_budget: { type: "money", label: "What you can pay towards debts each month", optional: true, help: "TaxIQ compares the loan with paying this yourself." },
              new_rate: { type: "percent", label: "Rate on the new loan", value: "14" },
              new_years: { type: "number", label: "Years for the new loan", value: "3" },
              fee_pct: { type: "percent", label: "Processing fee", value: "2", optional: true },
            },
          },
        ],
      },
      {
        id: "loan", icon: "percent", title: "My loan rate changed, or I want to pay it off early",
        lead: "See what the bank's change does to your end date, and what a prepayment saves.",
        keywords: "home loan floating rate repo rate hike tenure prepay prepayment part payment foreclose close early",
        tabs: [
          {
            label: "Rate changed", short: "Rate changed", tool: "rate_reset",
            example: { outstanding: "25,00,000", old_rate: "6.9", new_rate: "9.2", emi_now: "20,000" },
            fields: {
              outstanding: { type: "money", label: "Still owed", help: "On your latest loan statement." },
              old_rate: { type: "percent", label: "Old rate a year" },
              new_rate: { type: "percent", label: "New rate a year" },
              emi_now: { type: "money", label: "Your EMI now" },
            },
          },
          {
            label: "Pay early", short: "Pay early", tool: "prepay",
            example: { outstanding: "30,00,000", rate_pct: "8.5", emi_now: "30,000", amount: "3,00,000", savings_after: "2,40,000", monthly_essentials: "40,000" },
            fields: {
              outstanding: { type: "money", label: "Still owed" },
              rate_pct: { type: "percent", label: "Rate a year" },
              emi_now: { type: "money", label: "Your EMI now" },
              amount: { type: "money", label: "Amount you want to prepay" },
              savings_after: { type: "money", label: "Savings left after prepaying", optional: true },
              monthly_essentials: { type: "money", label: "Essential costs a month", optional: true, from: "essentials" },
            },
          },
        ],
      },
      {
        id: "policy", icon: "umbrella", title: "Someone is selling me a policy or plan",
        lead: "Check what a savings or money-back plan really earns, against an FD.",
        keywords: "lic endowment money back ulip guaranteed return traditional plan insurance agent surrender free look tax 80c 10(10d) slab tax free",
        tabs: [{
          tool: "policy_return",
          example: { yearly_premium: "50,000", pay_years: "10", payouts: [{ year: "15", amount: "9,00,000" }], fd_rate: "7", tax_rate: "20" },
          fields: {
            yearly_premium: { type: "money", label: "Premium a year" },
            pay_years: { type: "number", label: "Years you pay" },
            payouts: {
              type: "list", label: "What you get back", add: "Add a payout", item: "Payout", rows: 1,
              help: "From the benefit illustration. Use the guaranteed column.",
              columns: [{ name: "year", label: "End of year", type: "number" }, { name: "amount", label: "Amount", type: "money" }],
            },
            fd_rate: { type: "percent", label: "FD rate to compare with", value: "7" },
            tax_rate: {
              type: "select", label: "Your income-tax slab", value: "",
              options: [["", "Pick your slab"], ["0", "0%"], ["5", "5%"], ["10", "10%"], ["15", "15%"], ["20", "20%"], ["25", "25%"], ["30", "30%"]],
              help: "FD interest is taxed at this rate. Under the new regime, income up to ₹12 lakh pays no tax, so pick 0%.",
            },
            bought_on: { type: "date", label: "Date you bought it", optional: true, help: "Leave empty if you have not bought it." },
            years_paid: { type: "number", label: "Years paid so far", optional: true, more: true },
            surrender_value: { type: "money", label: "Surrender value today", optional: true, more: true, help: "Ask the insurer in writing." },
          },
        }],
      },
      {
        id: "emi-offer", icon: "bag", title: "I'm buying something on EMI",
        lead: "Find out what a no-cost EMI really costs you.",
        keywords: "no cost emi zero emi bnpl buy now pay later phone laptop card emi interest free",
        tabs: [{
          tool: "true_cost",
          example: { cash_price: "60,000", months: "6", monthly_payment: "10,200", upfront_fee: "199", monthly_extra: "90" },
          fields: {
            cash_price: { type: "money", label: "Price if you pay in full today" },
            months: { type: "number", label: "Number of EMIs", value: "6" },
            monthly_payment: { type: "money", label: "EMI" },
            upfront_fee: { type: "money", label: "Processing fee", optional: true },
            monthly_extra: { type: "money", label: "Extra charges each month", optional: true, help: "GST on interest and other charges from your card statement." },
          },
        }],
      },
    ],
  },
  {
    title: "Planning ahead",
    situations: [
      {
        id: "first-salary", icon: "wallet", title: "I got my first salary",
        lead: "What to do first, and the month you can start investing.",
        keywords: "first job salary budget emergency fund start investing fresher tax regime ctc",
        tabs: [{
          tool: "first_salary",
          example: { take_home: "65,000", essentials: "30,000", wants: "12,000", savings: "20,000", card_debt: "40,000", return_pct: "10" },
          fields: {
            take_home: { type: "money", label: "Take-home pay a month", help: "What reaches your bank account." },
            essentials: { type: "money", label: "Essential costs a month", help: "Rent, food, travel, bills, money you send home." },
            wants: { type: "money", label: "Spending on wants a month", optional: true, help: "Eating out, shopping, trips." },
            savings: { type: "money", label: "Savings you have now", optional: true },
            card_debt: { type: "money", label: "Credit card or app-loan dues", optional: true },
            return_pct: GROWTH,
          },
        }],
      },
      {
        id: "bonus", icon: "gift", title: "I got a bonus or a lump sum",
        lead: "Compare prepaying a loan with investing, after a safety cushion.",
        keywords: "bonus lump sum windfall gratuity inheritance prepay or invest tax",
        tabs: [{
          tool: "windfall",
          example: { amount: "3,00,000", savings: "1,50,000", essentials: "35,000", loan_outstanding: "25,00,000", loan_rate: "8.5", loan_emi: "25,000", return_pct: "10", years: "10" },
          fields: {
            amount: { type: "money", label: "Amount" },
            savings: { type: "money", label: "Savings you have now", optional: true, from: "liquid" },
            essentials: { type: "money", label: "Essential costs a month", from: "essentials" },
            loan_outstanding: { type: "money", label: "Loan still owed", optional: true, help: "Leave empty if you have no loan." },
            loan_rate: { type: "percent", label: "Loan rate a year", optional: true },
            loan_emi: { type: "money", label: "Loan EMI", optional: true },
            return_pct: GROWTH,
            years: { type: "number", label: "Years to compare over", value: "10" },
          },
        }],
      },
      {
        id: "home", icon: "home", title: "We're buying a home",
        lead: "The cash you need, the EMI, and what share of your pay it takes.",
        keywords: "buy flat house down payment stamp duty home loan eligibility rent or buy",
        tabs: [{
          tool: "buy_house",
          example: { price: "75,00,000", savings_for_house: "22,00,000", take_home: "1,60,000", other_emis: "8,000", rate: "8.5", years: "20", stamp_and_registration_pct: "7", rent_now: "28,000" },
          fields: {
            price: { type: "money", label: "Price of the home" },
            savings_for_house: { type: "money", label: "Savings you can put in" },
            take_home: { type: "money", label: "Household take-home pay a month", from: "take_home" },
            other_emis: { type: "money", label: "Other EMIs a month", optional: true },
            rate: { type: "percent", label: "Loan rate a year", value: "8.5" },
            years: { type: "number", label: "Loan years", value: "20" },
            stamp_and_registration_pct: { type: "percent", label: "Stamp duty and registration", value: "7", help: "Varies by state and city." },
            rent_now: { type: "money", label: "Rent you pay now", optional: true },
          },
        }],
      },
      {
        id: "family", icon: "heart", title: "My family depends on my income",
        lead: "How much money your family would need if your income stopped.",
        keywords: "term insurance life cover term plan how much cover dependents",
        tabs: [{
          tool: "life_cover",
          example: { yearly_family_expenses: "6,00,000", years_needed: "20", loans: "25,00,000", goals: "15,00,000", existing_cover: "50,00,000", savings: "5,00,000" },
          fields: {
            yearly_family_expenses: { type: "money", label: "Family's living costs a year" },
            years_needed: { type: "number", label: "Years they would need support", help: "Until your youngest child earns, or your partner retires." },
            loans: { type: "money", label: "Loans still owed", optional: true },
            goals: { type: "money", label: "Big goals to fund", optional: true, help: "Children's education, a wedding." },
            existing_cover: { type: "money", label: "Life cover you own", optional: true, help: "Do not count your employer's group cover." },
            savings: { type: "money", label: "Savings and investments", optional: true },
          },
        }],
      },
      {
        id: "parents", icon: "sunset", title: "My parents are retiring",
        lead: "How long their money lasts, and how much a month it can safely pay.",
        keywords: "retirement senior citizen scss pension fd interest parents money last",
        tabs: [{
          tool: "parents_retiring",
          example: { corpus: "60,00,000", monthly_need: "40,000", monthly_pension: "15,000", younger_parent_age: "60", return_pct: "7", plan_to_age: "90" },
          fields: {
            corpus: { type: "money", label: "Lump sum they have", help: "PF, gratuity, savings, FDs." },
            monthly_need: { type: "money", label: "Their costs a month" },
            monthly_pension: { type: "money", label: "Pension or rent they get a month", optional: true },
            younger_parent_age: { type: "number", label: "Age of the younger parent" },
            return_pct: { type: "percent", label: "Return on the lump sum", value: "7" },
            plan_to_age: { type: "number", label: "Plan until age", value: "90" },
          },
        }],
      },
    ],
  },
];

export const ALL: Situation[] = GROUPS.flatMap((g) => g.situations);

export const SITUATIONS: Record<string, Situation> = Object.fromEntries(GROUPS.flatMap((g) => g.situations.map((s) => [s.id, s])));
