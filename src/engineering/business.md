# Business software, data protection and licences

Most software in the world isn't an app with millions of users. It calculates wages, books goods, writes invoices. It pays most programmers' salaries, is hardly mentioned in forums, and has its own vocabulary. This chapter explains it, and the law that any product comes up against.

## The alphabet

| | Looks after | Examples |
|---|---|---|
| **ERP** enterprise resource planning | money, goods, orders, staff, all in one | SAP, Oracle, Dynamics, Odoo |
| **CRM** customer relationship management | customers, sales talks | Salesforce, HubSpot |
| **CMS** content management system | web pages, texts | WordPress, Contentful (**headless**: content by API only) |
| **HRIS**, **PIM**, **WMS**, **TMS** | staff; product data; warehouse; transport | |
| **BI** business intelligence | reports | Power BI, Tableau, Metabase |
| **iPaaS**, **ESB** | connects all of the above | MuleSoft, Zapier |

Why does SAP cost millions? Not the program, but *mapping* 40 years of one company's special cases. "Every invoice over 5000 needs two signatures, except for Mr Weber's."

**EDI**: companies have exchanged orders as structured files since the 1970s. Still trillions of dollars a year.

## Booking twice

Every money system rests on an invention from the 15th century: **double-entry bookkeeping**. Money never appears or disappears, it *moves*. Every booking consists of lines whose sum is 0.

```python
from collections import defaultdict
from fractions import Fraction

ledger = []
def post(text, **lines):
    assert sum(lines.values()) == 0, f"{text}: does not balance"
    ledger.append((text, lines))                              # only append; nothing is ever changed
def balance():
    b = defaultdict(int)
    for _, lines in ledger:
        for account, cents in lines.items(): b[account] += cents
    return dict(b)
def split(cents, shares):
    """Divide without losing a cent: largest remainders get the leftover ones."""
    exact = [Fraction(cents * s, sum(shares)) for s in shares]
    parts = [int(e) for e in exact]
    for i in sorted(range(len(parts)), key=lambda i: parts[i] - exact[i])[:cents - sum(parts)]: parts[i] += 1
    return parts

post("Ada buys tea", card_payments=1190, revenue=-1000, vat_owed=-190)
post("card company pays out", bank=1160, fees=30, card_payments=-1190)
post("refund half", revenue=500, vat_owed=95, bank=-595)
try: post("typing error", bank=100, revenue=-10)
except AssertionError as e: print("refused:", e)
print(balance(), "sum", sum(balance().values()))
print("100.00 divided by three:", split(10000, [1, 1, 1]), "| naive:", [round(100 / 3, 2)] * 3)
```

```output
refused: typing error: does not balance
{'card_payments': 0, 'revenue': -500, 'vat_owed': -95, 'bank': 565, 'fees': 30} sum 0
100.00 divided by three: [3334, 3333, 3333] | naive: [33.33, 33.33, 33.33]
```

Corrections are *counter-bookings*, never edits. It's an append-only log with derived state, so it was event sourcing, 500 years before the word. If you build a wallet, credits or billing, do it like this rather than with one column `balance`.

## Low-code

**Low-code/no-code** (Power Apps, Retool, Airtable, n8n): click together forms, tables, processes. Excellent for internal tools and trying things out. Limits: versions, tests, several developers, costs per user, and getting out again. And the most widespread programming environment on earth remains **Excel**. If a department runs on a spreadsheet, it's a specification, and one that works.

**Build or buy?** Build what sets you apart. Buy the rest (wages, invoices, login). Count for bought software: adapting, connecting, training, and the way out. For your own: maintaining it for ten years.

## Billing

It sounds easy and is a project for years: monthly and yearly, changing in the middle of the month (**proration**), discounts, taxes by country, failed cards (**dunning**), refunds, invoices with numbers without gaps. Take a provider. Never store card numbers yourself: with the provider's fields, they don't even touch your server, and most of **PCI DSS** doesn't concern you.

## Data protection

(An overview for engineers, no legal advice.) The European **GDPR** has shaped the world; there are similar laws in California, Brazil, India and elsewhere. **Personal data**: anything that can be traced to a person, so also an IP address, a customer number, a device ID.

| Principle | In the code |
|---|---|
| Legal basis (contract, consent, …) | note *why* you store something |
| Purpose limitation | login data aren't advertising data |
| **Minimisation** | what you don't collect can't leak |
| Storage limitation | automatic deletion after a period |
| Right of access, deletion, portability | export and delete *across all systems*, incl. logs and providers |
| Privacy by design | the default is the economical one |
| Report breaches | within 72 hours |

- **Pseudonymised** (number instead of name) is still personal. **Anonymous** is hard: date of birth + postcode + sex identify most people uniquely.
- Deleting from backups: note the deletion, repeat it after a restore, let backups expire. Or encrypt per person and throw away the key (**crypto-shredding**).
- **Processor**: your cloud provider processes on your behalf; it needs a contract. Transfer to other countries is a chapter of its own.
- Cookie banners: only needed for what isn't necessary. Refusing must be as easy as agreeing.

**Others**: **SOC 2** and **ISO 27001** (audited security processes, required by large customers), **HIPAA** (health, USA), **EU AI Act**, **European Accessibility Act**. The common core: write down what you do, do it, prove it. If your infrastructure is in Git with reviews, you already have half.

## Licences

Without a licence, others may *not* use your code, even if it's public on GitHub.

| Licence | In short |
|---|---|
| **MIT, BSD, Apache 2** | do what you like, name me. Apache: plus patents |
| **LGPL, MPL** | changes to *this* library must be open, your program needn't be |
| **GPL** | if you *pass on* a program that contains it, all of it goes under the GPL with source code |
| **AGPL** | also if users only reach it over the network |
| **SSPL, BSL, Elastic** | source visible, but not open source: competing offers forbidden |
| **Creative Commons** | for texts and pictures, not for code |

**Copyleft** is the idea of using copyright to keep things free. In a company: a tool in CI that checks the licences of all dependencies. With a **dual licence**, the software is free under the AGPL, or you pay for other terms. **CLA**: contributors grant rights, so that the company can change the licence later, which some have done.

**Patents** protect concrete inventions (not mere ideas), **copyright** the text, **trademarks** the name.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ERP, CRM, CMS | Whole firm; customers; content |
| Headless | Without its own interface |
| Line of business (LOB) app | Internal specialist program |
| B2B, B2C, SaaS, on-prem | To firms; to people; rented; at the customer's |
| General ledger, reconciliation | All bookings; comparing with the bank |
| Accounts receivable / payable | What others owe us / we owe |
| Proration, dunning | Share of a month; reminding of payment |
| GDPR, PII, DPA | EU law; personal data; contract with processors |
| SOC 2, ISO 27001, PCI DSS | Proof of security; the same internationally; card data |
| Copyleft, permissive | Must stay open; hardly any conditions |
| TCO, RFP, SLA | Total cost; call for offers; promised quality |

## Exercises

1. Book in the program: Ada tops up a voucher with 50, and buys something for 20 with it. Which accounts?
2. A user demands deletion. List all places where their data are in a system you know.
3. May a closed-source app use a GPL library if it only runs on your server? And an AGPL one?

<details><summary>Answers</summary>

1. Top-up: `bank +5000, voucher_debt −5000` (you *owe* her, it isn't revenue yet). Purchase: `voucher_debt +2000, revenue −1681, vat_owed −319`.
3. GPL: yes, as you aren't passing it on. AGPL: if you change it, you must offer the users its source code; how far that reaches into your own program is disputed, which is why many companies forbid it.

</details>

## Going deeper

- "Accounting for Developers", Modern Treasury (series).
- choosealicense.com; *Open Source Licensing*, Van Lindberg.
- The text of the GDPR itself, articles 5–34. Better readable than one thinks.
