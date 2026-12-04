# RenewalDesk

_A flat-price subscription that turns a small nonprofit's Form 990 into a multi-state charitable solicitation renewal calendar and pre-filled renewal packets that the nonprofit reviews, signs and files itself._

# Summary

- **Category:** Vertical compliance-prep SaaS with AI-assisted document preparation (B2B, nonprofit niche)
- **Customer:** US 501(c)(3)s with roughly $50k-$2M revenue that take online donations and are registered (or need to be) in about 5-41 states. The buyer is usually a part-time executive director or bookkeeper. They pay because incumbents charge $175-500 per state per year and free spreadsheets do not prepare the forms.
- **Offering:** (1) A per-state renewal calendar built from the org's registered-state list and fiscal year end, with email reminders. (2) For each renewal, a packet with a pre-filled form draft, a checklist of attachments (Form 990, financials, fee amount, signatory), the portal link, and a plain-language summary of what the state's published instructions ask for. (3) A fee and filing tracker and a document vault. (4) Change alerts when a state's published form or fee changes. The customer reviews, signs, pays and files. RenewalDesk is not a registered agent, does not file on the customer's behalf and gives no legal opinions.
- **Revenue model:** Annual or monthly subscription with public pricing. Free: calendar and reminders for up to 3 states (lead generation, which also competes directly with free templates). Essentials: $49/month or $490/year for up to 10 states, with calendar plus pre-filled renewal packets. Plus: $99/month or $990/year for up to 25 states, with added priority email support and an annual compliance-readiness check. Multi-Everywhere: $149/month or $1,490/year for up to 42 jurisdictions. Optional one-off 'single renewal packet' at $79. These work out to about $50-100 per state per year, versus $175-500 at incumbents. Pricing is a hypothesis to test, not a proven fact.
- **Startup cost:** $2500
- **Monthly cost:** $450
- **Month-12 revenue (est.):** $2900
- **Agent-operable (claimed):** 72%

## Human checkpoints

- Attorney review of terms of service, disclaimers and the 'document preparation, not legal advice' positioning before launch, and again annually. This is needed to manage unauthorized-practice-of-law risk, and only a licensed professional can judge it.
- Initial verification of each state's requirements (forms, fees, due dates, exemptions) by a qualified human, such as a compliance paralegal or nonprofit accountant, then a quarterly spot-check of the highest-volume states. Agents extract and monitor state sources, but errors here harm customers.
- The customer's own review, signature and filing or payment on state portals. Agents must not sign, pay or submit for customers, and some states require an authorized officer.
- Founder decisions on pricing changes, refunds and disputes, and the handling of any customer who received a state notice, penalty or legal threat. These get routed to the customer's own counsel.
- Company formation, bank account, Stripe identity verification, tax filings and business insurance (E&O). These involve legal identity and signatures.
- Relationship-based partnership outreach (state nonprofit associations, donation platforms) after agents draft the first contact. Partners expect a named human.
- Security and privacy review of how customer documents are stored. This covers access controls, a vendor DPA and breach procedure, and is signed off by a human.

---

# RenewalDesk: Plan

## 1. The idea in brief
Small online-fundraising nonprofits are legally expected to register for charitable solicitation in many states, and most states require annual renewals that fall in every month. Incumbents (Harbor Compliance, Labyrinth, CSC, Cogency, Wolters Kluwer) price at roughly $175-500 per state per year, which is thousands of dollars for a nonprofit with a part-time bookkeeper. Small orgs therefore skip states, geo-block donors, or run spreadsheets. RenewalDesk targets that gap with public, flat pricing and AI-assisted renewal *preparation*, and leaves review, signature and filing with the customer.

**Honest caveats up front.** The scout rated this niche only partly open (crowded on both software and service layers). Several evidence items come from vendor pages or search snippets, and the price wedge of $50-100 per state is unproven. Free trackers cap what a reminder-only product can charge, so the paid value must be the prepared packets. The product handles *renewals*. Initial registrations are more complex, vary by state and can need legal judgment, so they are out of scope in v1 (we point people to incumbents or counsel).

## 2. Why customers would choose us
| Competitor | What they do | Our difference |
|---|---|---|
| Harbor Compliance | Full-service plus dashboard, quote-based pricing, main incumbent | Public price, self-serve, built for tiny orgs |
| Labyrinth | $900 + $500/state/year Essentials, aimed at 1-3 states | About 5-10x cheaper at 10+ states |
| CSC / Cogency / Wolters Kluwer | Enterprise, about $175-240/state, $4,950 all states | Fits orgs under $500k revenue |
| Foundation Group, Bloomerang, Qgiv guides | Lead-gen guides, referrals to Harbor | We are the tool, and could be a referral option |
| Free trackers (MangoApps etc.), Nolo guide | Reminders or DIY instructions | We prepare the packet, not only remind |
| Pro Bono Partnership of Atlanta sheet | Lists cheaper and free-help providers | We offer a self-serve option for 5+ states |

The trade-off is stated plainly on the site: we are cheaper because the customer does the final review and filing, and we are not a registered agent or law firm. Customers who want white-glove filing should use an incumbent.

## 3. Product
**Core features (MVP):**
1. Onboarding intake: legal name, EIN, fiscal year end, states registered, login portal notes, signatory.
2. Form 990 ingestion (PDF upload, or public 990 data pulled via the IRS or a nonprofit data source) to extract revenue, expenses, and officer data for packets.
3. Rules database: per state, the renewal due date rule (often tied to fiscal year end), fee schedule (e.g., Washington lists a $40 renewal and a $50 late penalty), required attachments, form name, portal URL, and a 'last verified' date plus source link.
4. Calendar and reminders (email at 60/30/14/3 days) plus an ICS feed.
5. Packet generator: pre-filled draft form data, attachment checklist, and a one-page 'what this state asks for' summary with citations to the state's own instructions.
6. Tracker: status per state (not started, ready for review, filed, confirmation uploaded) and a document vault.
7. Change monitor: agent checks state pages weekly for form or fee changes and queues diffs for human review.

Every screen carries the notice: 'Preparation assistance based on published state instructions. Not legal advice. Verify with the state before filing.'

**Agent vs human:** Agents write the code, tests, rules extraction, packet logic and UI copy. A human verifies the rules data for each state before it goes live and approves the legal language.

## 4. Build (weeks 1-8)
- **Stack:** Next.js or Rails app on a managed host (Vercel/Render), Postgres (Supabase or Neon), object storage with encryption, Stripe Billing, Postmark or Resend for email, an LLM API for extraction and drafting, and PDF form-filling libraries. A help center (Docs site) and a status page.
- **Agent work:** A coding agent scaffolds the app, writes integration tests, builds PDF fill templates and sets up CI. A research agent collects each state's renewal instructions, forms and fees into structured records with source URLs. A QA agent runs the packet generator against sample 990s and flags missing fields.
- **Human work:** An accountant or compliance paralegal (about 20-30 hours, roughly $1,000-1,500) verifies the top 15-20 states first (by donor volume: CA, NY, TX, FL, IL, PA, OH, MA, NJ, etc.), then the rest on a rolling basis. Launch with only verified states labelled 'supported', and show others as 'calendar only'. Counsel reviews terms and disclaimers (about $800-1,000).

## 5. Launch (weeks 8-12)
- **Free tier first:** the 3-state calendar and a public 'state renewal deadline lookup' page per state (SEO content built from the rules database, with sources and last-verified dates).
- **Design partners:** recruit 8-10 nonprofits in exchange for discounted first-year pricing and honest feedback. No fake reviews: testimonials are published only if real and with permission, and design-partner discounts are disclosed.
- **Agent work:** drafts landing page, pricing page, onboarding emails, state SEO pages and a launch post. **Human work:** reviews all claims, posts under their own name in communities that allow it, and handles partner calls.

## 6. Customer acquisition
All channels are organic and disclosed. No spam, no multiple accounts, no astroturfing.
1. **SEO (primary):** pages like 'charitable solicitation renewal in [state]: deadline, fee, documents', a cost calculator comparing DIY, incumbent and RenewalDesk, and a 'which states do I need' explainer (informational, with a pointer to counsel). Agents draft and refresh; the human spot-checks facts.
2. **Community participation:** a human answers questions on r/nonprofit and nonprofit Facebook groups where self-promotion rules allow, disclosing affiliation. Agents prepare draft answers and monitor for relevant threads, but a human posts. The scout's Reddit pain quotes were not fetched, so validate demand in these communities first.
3. **Partnerships:** state nonprofit associations (e.g., NC Nonprofits), TechSoup, and donation platforms such as Givebutter and Zeffy, offering an affiliate or co-branded checklist. A human holds these relationships; agents prepare one-pagers.
4. **Targeted outreach:** build a list from public Form 990 data (revenue band, online-donation signals) and send a small number of individual, relevant emails that comply with CAN-SPAM, with a clear opt-out. Low volume and manual review of each batch. No scraping that violates site terms.
5. **Content assets:** a free annual 'renewal calendar' PDF template as a lead magnet with a clear signup consent.

## 7. Operations
- **Support:** an AI agent answers tier-1 questions from the help center and the rules database, always citing the source and stating limits. It never answers 'do I have to register in X?' or 'will I be penalized?' and instead gives the state's own contact and recommends counsel. Humans handle escalations, refunds, and anything involving a state notice (target: reply within 1 business day).
- **Fulfilment:** packets generate automatically 45 days before each due date, and the customer receives a 'ready for review' email. Agent QA checks completeness; a human samples 10% of packets in the first 6 months, then 5%.
- **Upkeep:** weekly change monitor, with a human approving any rules change before it ships. Quarterly re-verification of the top 20 states. Annual legal review of terms. Dependency updates and security patches via agent PRs reviewed by a human.
- **Billing:** Stripe handles subscriptions, dunning and invoices, with a nonprofit-friendly annual option. Agents reconcile monthly. A human files taxes.
- **Data protection:** store only what is needed (990s are public, but financial statements and logins are sensitive). Never store state portal passwords; encrypt documents, and keep an access log.

## 8. Tools and services
Next.js/Rails, Postgres, Stripe, Postmark/Resend, an LLM API, PDF-fill libraries, S3-compatible storage, Plausible analytics, a help-desk (Crisp or Help Scout), Linear or GitHub Issues, Cloudflare. Legal: a nonprofit-law attorney (one-time review) and E&O insurance.

## 9. Costs
- **Startup (about $2,500):** attorney review $1,000, rules verification $1,000-1,500 (part of build), domain, LLC filing and misc. Insurance is a recurring cost on top.
- **Monthly (about $450):** hosting and database $60, LLM and API $120-200, email $30, support tool $30, storage and monitoring $30, E&O insurance about $80-100, and quarterly verification amortized. Stripe fees are about 3% of revenue.
- **Revenue scenario (conservative, unproven):** about 45 paying orgs at an average of $65/month gives roughly $2,900 in monthly recurring revenue by month 12, about $35k annual run rate. Cumulative first-year revenue is much lower, perhaps $12-15k. Break-even is around 8-10 customers.

## 10. Risks
- **Legal/UPL risk:** form preparation could be viewed as legal advice. Mitigate with attorney-reviewed scope, customer-directed preparation of factual forms, no recommendations about whether to register, and disclaimers.
- **Data accuracy:** a wrong fee or date could cause a late filing. Mitigate with human verification, source links, 'last verified' dates, and an explicit check-with-the-state prompt. Do not promise penalty avoidance.
- **Competitive response:** incumbents could cut prices or add a self-serve tier. Our edge is focus and cost structure.
- **Willingness to pay:** free trackers cap reminders-only value. Validate that packet prep is worth about $50-100 per state before building everything.
- **Seasonality and churn:** renewals cluster by fiscal year end, and orgs may churn after a bad year. Offer annual plans.
- **Platform dependence:** state portals change. We do not automate portal logins, so we avoid terms-of-service issues.

## 11. Success metrics
- Validation (weeks 1-8): 30 customer interviews, 100 waitlist signups, and at least 5 design partners willing to pay.
- Month 6: 15+ paying orgs, packet acceptance (filed without major edits) above 85%, and zero known incorrect-date incidents reaching customers uncorrected.
- Month 12: 45 paying orgs, monthly churn below 3%, support resolved by agent above 60%, CAC below $150, and NPS above 40.
- Quality: rules freshness (percentage of states verified within 90 days above 95%).

## 12. First-week action list
| Day | Agent | Human |
|---|---|---|
| 1 | Compile list of the 41 states plus DC with registration/renewal pages, forms and fees into a spreadsheet with source URLs. | Decide the entity and name, check the domain, and book a nonprofit-law attorney consult. |
| 2 | Draft interview script and a screener survey; build a list of 100 target nonprofits from public 990 data. | Send 10-15 personal interview requests via own networks and nonprofit communities. |
| 3 | Build a landing page with waitlist and pricing hypotheses, with disclaimers. | Review landing copy for accuracy and claims. |
| 4 | Prototype a 990 parser and one state's packet (e.g., Washington) end to end. | Check the prototype against the state's actual instructions; line up a paralegal or accountant for verification. |
| 5 | Draft 5 state SEO pages and a comparison table of competitors' public pricing. | Run 3-5 interviews and ask whether $49-99/month for 10-25 states is acceptable. |
| 6 | Summarize interview notes and update the pricing and feature priorities. | Set up Stripe, the business bank account and insurance quotes. |
| 7 | Produce a go/no-go memo with evidence for or against willingness to pay. | Decide go/no-go, and commit to the 8-week build only if at least 5 prospects say they would pay. |

## 13. Division of labour summary
Agents do roughly 70-75% of ongoing work: coding, data extraction, monitoring, packet generation, SEO drafting, first-line support, reminders and bookkeeping reconciliation. Humans own legal sign-off, verification of rules, relationships, money and identity setup, escalations, and the final customer-side review and filing. The business never promises income, guarantees compliance outcomes, or gives legal advice.

## Evidence

- Nonprofits registered in many states can have renewals due every month, and lapses carry penalties. (https://www.harborcompliance.com/blog/six-things-to-do-once-your-nonprofit-has-registered-for-fundraising/)
- Guides say most online fundraisers need registration in up to 41 states, with renewals generally needing the latest Form 990. (https://www.wolterskluwer.com/en/expert-insights/charitable-solicitation-registration)
- Labyrinth Nonprofit Essentials is priced at $900 plus $500 per state per year for 1-3 states (page date unknown). (https://labyrinthinc.com/?p=29535)
- A pro bono center publishes a comparison of charitable solicitation compliance companies, showing nonprofits shop for this service; per-state prices of about $175-200 and cheaper or free options appear in snippets. (https://pbpatl.org/wp-content/uploads/2022/08/Comparison-of-Charitable-Solicitation-Compliance-Companies-Aug-2022.pdf)
- CSC lists about $240 per state for registration prep and $185 per state for compliance services (from a search snippet). (https://incspot.cscglobal.com/public/c7-01d.html)
- Washington charts a $40 renewal fee and a $50 late penalty, illustrating the cost of a missed renewal. (https://archives.secstate.wa.gov/charities/CharitiesFeeSchedule.aspx)
- Harbor Compliance is the main full-service incumbent with quote-based pricing. (https://www.harborcompliance.com/charitable-solicitation-license.php)
- Cogency Global offers charitable solicitation registration services aimed at larger organizations. (https://www.cogencyglobal.com/charitable-solicitation-registration-b)
- Free renewal-tracker templates exist, which caps the price of a reminder-only product. (https://www.mangoapps.com/templates/tasks/state-charitable-solicitation-registration-renewal-tracker)
- Nolo sells a DIY digital guide on nonprofit fundraising registration. (https://store.nolo.com/products/nonprofit-fundraising-registration.html)
