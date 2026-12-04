# AppealPack for Shopify

_A fixed-price forensic audit and documented appeal packet for Shopify merchants suspended by Google Merchant Center for 'Misrepresentation' who have already had an appeal rejected._

# Summary

- **Category:** Productized diagnostic and documentation service (post-suspension audit, with optional monitoring subscription)
- **Customer:** Small Shopify and dropship merchants whose Google Merchant Center account is suspended for Misrepresentation, usually after one or more rejected appeals. They pay because Shopping and Ads revenue is blocked and a failed final appeal can lead to a permanent suspension, so they want a precise diagnosis and a clean evidence file before using the last appeal.
- **Offering:** A PDF and web report containing: (1) a price, currency, VAT and availability reconciliation across the merchant's feed, visible page prices, JSON-LD structured data and meta tags; (2) a business-identity consistency check (name, address, phone, email, policies) between the site and the GMC account; (3) a ranked fix list with Shopify-specific instructions; (4) a re-crawl after the merchant applies fixes; (5) a checkout evidence walkthrough checklist; (6) a drafted appeal letter and an evidence log. The merchant submits the appeal themselves. No reinstatement is guaranteed and no legal advice is given.
- **Revenue model:** Forensic Audit $99 one-off (audit, fix list, one re-crawl). Appeal Pack $179 one-off (everything in the Audit plus checkout evidence checklist, appeal letter draft, evidence log and one revision after the re-crawl). Drift Monitor $19/month (weekly re-crawl and price/feed drift alerts), offered after the audit. The first 10 pilot customers get the Appeal Pack at $99 in exchange for feedback. A refund is given if we cannot complete the audit with the data supplied.
- **Startup cost:** $700
- **Monthly cost:** $250
- **Month-12 revenue (est.):** $3500
- **Agent-operable (claimed):** 80%

## Human checkpoints

- Have a lawyer review the terms of service, disclaimers (no guarantee, no legal advice, not affiliated with Google), refund policy and privacy policy once before launch, because the agent cannot take legal responsibility.
- Open and verify the business, payment and tax accounts (Stripe, bank, any business registration and sales-tax or VAT obligations). These need a real person's identity and KYC.
- Review every appeal letter and report before delivery for the first 50 orders, then spot-check roughly 1 in 5, because errors in a high-stakes deliverable harm customers and the brand.
- Post in Shopify Community, Reddit and Facebook groups under the founder's real, disclosed identity and follow each venue's promotion rules. Agents only draft. Posting from the founder's one real account avoids astroturfing and multiple-account violations.
- Open and operate a single real Fiverr or Upwork seller account, and check each platform's AI-use and terms rules.
- Handle refunds, chargebacks and angry or distressed customers, because these need judgment and empathy.
- Triage unclear or risky cases (for example products Google prohibits, signs of a genuinely deceptive business, identity documents needed) and decline them, because the service must not help hide real misrepresentation.
- Ask customers for testimonials and outcomes with consent, and publish them honestly, including failures. An agent must never write or invent reviews.
- Update the audit rules when Google changes its misrepresentation policy, since a human must confirm the policy reading.
- The merchant, not us, submits the appeal in their own Merchant Center account and captures real checkout screenshots where needed.

---

# AppealPack for Shopify: full plan

## 1. The opportunity in brief
Shopify merchants suspended by Google Merchant Center for 'Misrepresentation' get a vague reason and a rejected appeal, and often cannot tell which signal triggered it. Evidence: a Shopify Community thread (opened 28 Jul 2026) where the poster fixed VAT-exclusive structured data against a VAT-inclusive feed, still had every appeal rejected, and was told on 31 Jul the suspension was permanent. Other threads give similar advice: fix Diagnostics, then document a full checkout with all prices and fees. Paid demand exists: 8 to 15+ Fiverr, Upwork and Contra gigs sell fixes at roughly $50 to $499, and a dedicated service (GMCSuspension) has Trustpilot reviews. The Shopify scanner apps are mostly new, with few or no reviews, and are pre-suspension checklists. The gap is a standardised, fixed-price, post-rejection forensic audit with a documented evidence pack.

**Honest caveats.** The checker scored willingness to pay at only 5/10, and the price points here are inferred, not verified. Google's decisions are opaque, and some permanent suspensions cannot be reversed. We sell diagnosis and documentation, not an outcome.

## 2. Why customers choose us
- **Versus Fiverr, Upwork and Contra gigs:** fixed price, a standard deliverable with a sample report shown up front, a 48-hour target turnaround, a re-crawl that verifies fixes, and plain statements about what we do not promise. Gig quality is unvetted and guarantees are unverified.
- **Versus Shopify scanner apps (ShieldKit, Merchant Guard, ClearCheck and others):** they check a site against a generic checklist before suspension. We reconcile feed vs page vs JSON-LD prices and VAT, check business identity, and produce the appeal documents.
- **Versus GMCSuspension-style services:** lower price, a transparent method, and a self-serve intake. We do not claim to be better at persuading Google. We claim a more systematic evidence file.
- **Versus Google's help pages and peer advice:** those are generic and do not say which signal applies to a given store.

## 3. The product
**Inputs from the customer** (intake form, 10 minutes): store URL, the suspension email text, appeal history with dates and Google's responses, a Google Merchant Center product export or feed file, the Shopify product CSV export, target countries and currencies, tax and VAT settings, and the business name, address and phone shown in GMC. Storefront password if the store is protected. We do not ask for Shopify admin or GMC logins.

**Audit checks:**
1. Price: feed price vs visible page price vs JSON-LD Offer price vs meta tags, per product and variant. Flags sale, compare-at and reduced-price display issues.
2. VAT: inclusive vs exclusive across feed, page, structured data and checkout, per target country.
3. Currency and market: Shopify Markets pricing, currency switchers, price shown to different countries. We state clearly that we cannot reproduce exactly what Google's crawler saw.
4. Availability and shipping: feed vs page vs checkout, shipping cost and delivery time consistency.
5. Business identity: name, address, phone and email consistency across footer, contact page, policies and GMC.
6. Policies: presence and clarity of refund, shipping, terms and privacy pages, and checkout transparency.
7. Each finding gets a severity, a confidence level and a Shopify-specific fix instruction, including theme snippet suggestions for structured data.

**Appeal Pack extras:** a checkout walkthrough checklist (cart to final payment screen, with every price, tax and fee captured), a factual appeal letter draft (what was wrong, what changed, when, with evidence references, no pleading or exaggeration), and an evidence log table. The report ends with a readiness checklist, not a prediction of success.

## 4. Build (agents do most of it)
**Stack:** Next.js landing page and intake form; Postgres (Supabase); object storage with 30-day auto-deletion of customer files; Stripe Checkout; a small VPS running Playwright for crawling; Claude agents orchestrated through a job queue; PDF generation via HTML-to-PDF; Resend for email; Plausible for analytics.

**Pipeline:**
1. Intake agent validates the form, checks for missing data and asks the customer for it by email.
2. Crawl agent fetches the customer's own storefront with their permission, at a polite rate, rendering pages with Playwright and extracting visible prices, JSON-LD, meta tags and public Shopify product JSON. It does not scrape Google and does not evade bot detection.
3. Reconciliation script (deterministic code, not LLM) compares crawled data with the feed and CSV and outputs mismatches. Deterministic comparison avoids LLM arithmetic errors.
4. Analysis agent interprets mismatches against Google's published misrepresentation policy, ranks them and writes fix instructions.
5. Report agent builds the PDF and web report, the checkout checklist, the appeal draft and the evidence log.
6. QA agent checks the report against a rubric (every claim traceable to a crawled value, no guarantees, no legal advice wording). A human reviews per section 8.
7. Re-crawl agent runs after the customer says fixes are applied and updates the evidence log with before/after values.

**Human steps in the build:** a developer or the founder reviews the first versions of the crawler and rubric on a seeded test store (our own dev store with deliberate mismatches, labelled as a sample), and a lawyer reviews the legal pages.

## 5. Launch
- **Agents:** produce the landing page copy, a sample report built from the seeded dev store (clearly labelled as a sample), a free downloadable VAT and price mismatch checklist, and a free single-URL price check as a lead magnet.
- **Human:** approves copy for accuracy, sets pricing, runs the pilot.
- **Pilot:** 10 Appeal Packs at $99 in exchange for honest feedback. Outcomes are reported as the customers tell us, including failures, and any public testimonial needs explicit consent.

## 6. Customer acquisition (no spam, no astroturfing)
1. **Search content:** agents draft, a human approves, and we publish honest guides such as 'Misrepresentation: when your feed price includes VAT and your structured data does not', and 'What to document before your last appeal'. Merchants search these exact problems.
2. **Community help:** agents find open suspension threads and draft genuinely useful answers. The founder posts them under their real name, discloses affiliation, and links the free checklist only where the venue permits it. Shopify Community was the one channel verified. Reddit (r/shopify, r/ecommerce, r/PPC, r/GoogleShopping) and Facebook groups are unverified and must be checked for rules first.
3. **Marketplace:** one honest Fiverr or Upwork listing, run by the founder, which is where buyers already look.
4. **Referrals:** a plain email asking happy customers to refer others, with no incentives that distort reviews.
5. **Later (month 4+):** a lightweight Shopify App Store listing. This needs Shopify's app review and a human to handle it.

We never buy or write fake reviews, run multiple accounts, or use deceptive urgency.

## 7. Operations
- **Fulfilment (agent, about 90%):** the pipeline above, with a 48-hour target turnaround.
- **Support (agent first line):** an agent answers FAQs and status queries from a knowledge base and escalates anything involving refunds, anger, policy interpretation or legal questions to the human.
- **Upkeep:** a monthly agent job re-reads Google's misrepresentation and Merchant Center policy pages, diffs them against the stored versions and flags changes. A human then decides whether the audit rules change.
- **Drift Monitor:** weekly automated re-crawl, alerts by email when prices, currency, structured data or business details change.
- **Data handling:** minimal data, no store credentials, files deleted after 30 days, a short privacy policy, and a data processing note for EU customers.
- **Declined cases:** if a store appears to sell prohibited items or is genuinely deceptive, the human declines and refunds.

## 8. Human involvement, by area
| Area | Agent | Human |
|---|---|---|
| Build | Code, crawler, reports, copy | Legal review, accounts and KYC, test-store review |
| Delivery | Crawl, analysis, drafting, QA | Review of reports (all for the first 50, then spot checks) |
| Acquisition | Research, drafts, SEO content | Posting under a real identity, marketplace account, rule checks |
| Support | First line and FAQs | Refunds, disputes, distressed customers |
| Policy | Change detection | Confirm interpretation, update rules |
| Appeal | Draft letter, evidence log | The merchant submits the appeal in their own account |

## 9. Tools and costs
**Startup, about $700:** domain $15, lawyer review of legal pages about $400, tooling and credits about $150, contingency about $135.

**Monthly, about $250:** LLM API about $150 (scales with orders), VPS and crawler $20 to $30, Supabase and hosting $25, email and analytics $20, Stripe fees and miscellaneous the rest. Stripe fees are about 3% per sale.

**Month-12 revenue estimate (conservative, about $3,500):** roughly 14 Appeal Packs at $179, 6 Audits at $99 and 45 Drift Monitor subscribers at $19. This is an estimate, not a promise. At that volume margin is positive but modest, and the business may be a good side business rather than a large one.

## 10. Risks
- **Weak willingness to pay** (checker 5/10) and price pressure from $50 gigs. Mitigation: pilot first, and compete on a standard evidence pack, not on price.
- **Outcomes outside our control.** Google may reject a perfect appeal. Mitigation: no guarantee, a clear refund policy for incomplete audits, and honest outcome reporting.
- **Crawl blind spots:** Google's crawler may see different prices by region. We state limits in every report.
- **Reputation risk** from failed appeals. We set expectations at intake and decline poor fits.
- **Policy drift,** Google changing its rules. Monthly diff and human review.
- **Legal or regulatory,** if copy reads as legal advice or a guarantee. Lawyer review, and the rubric blocks these phrases.
- **Competition:** scanner apps could add post-suspension features, and Google could improve Diagnostics. Mitigation: the evidence-pack format and the monitoring subscription.
- **Small market** and lumpy demand.

## 11. Success measures
- Free checklist downloads and intake starts per week.
- Visitor-to-paid conversion (target 2 to 4%).
- Delivery time (target under 48 hours) and rework rate.
- Share of audits that find at least one actionable mismatch.
- Customer-reported appeal outcomes, shown with sample size and never as a promise.
- Refund rate (target under 8%) and support tickets per order.
- Monitor subscribers, MRR and churn.
- Cost per order (LLM and hosting) against the price.
- Kill or pivot test: if fewer than 5 of the first 10 pilot customers would pay full price, rethink the pricing or format before spending more.

## 12. First-week action list
**Day 1:** Human: decide the name and domain, open Stripe and business accounts. Agent: set up the repository, the intake form schema and the database.
**Day 2:** Agent: build the Playwright crawler and the reconciliation script, and set up the seeded dev store with deliberate mismatches. Human: review the audit rules against Google's policy pages.
**Day 3:** Agent: build the report generator, appeal draft template and QA rubric. Human: read the first outputs and correct them.
**Day 4:** Agent: draft the landing page, the sample report, the free checklist and two guide articles. Human: send the legal pages to the lawyer.
**Day 5:** Human: approve copy and publish. Agent: set up analytics, email flows and the support knowledge base.
**Day 6:** Agent: list open suspension threads and draft helpful replies. Human: check venue rules, then post three replies under their real identity with disclosure.
**Day 7:** Human: onboard the first pilot customers and review their reports. Agent: run the pipeline, then compile a feedback and metrics summary and propose changes for week 2.

## Evidence

- A Shopify merchant fixed VAT-exclusive metadata and structured data against a VAT-inclusive feed, every appeal was still rejected, and Google called the suspension permanent. This shows the pain and the risk of a failed final appeal. (https://community.shopify.com/t/merchant-center-misrepresentation-likely-cause-identified-fixed-all-appeals-still-rejected-any-real-recovery-stories/658263)
- Peer advice is to fix Diagnostics and then document a full checkout with every price and fee as evidence for the final appeal. A merchant also reported a flag after changing price display. (https://community.shopify.com/t/google-merchant-center-misrepresentation-suspension-help/639859)
- Multiple Shopify Community threads from 2024 to 2026 describe the same Misrepresentation suspension problem. (https://community.shopify.com/t/merchant-center-misrepresentation-ads-suspension-i-am-completely-stuck-and-have-no-options/571044)
- Paid demand: Fiverr gigs sell Google Merchant Center misrepresentation fixes, with search-summary prices of about $50 to $499 (not individually verified). (https://fiverr.com/dsign_dev/fix-google-merchant-center-suspension-misrepresentation)
- More freelance competitors sell the same fix, which confirms demand and also shows the service layer is partly filled. (https://fiverr.com/stephirish/fix-google-merchant-center-suspension-and-misrepresentation-errors)
- Upwork has productized GMC misrepresentation fix services, so a standardised offer is an accepted format. (https://www.upwork.com/services/product/marketing-gmc-misrepresentation-fix-suspension-recovery-policy-compliance-2043440385290293910)
- A dedicated suspension-recovery service with Trustpilot reviews exists, so there is paying demand and a direct competitor. (https://www.trustpilot.com/review/gmcsuspension.com)
- ShieldKit is a site scanner (10-point scan, free plan) with a low rating on few reviews. It does not cover feed vs page vs structured-data price reconciliation or appeal writing. (https://apps.shopify.com/shieldkit)
- Merchant Guard is a $29/month pre-suspension risk scanner with no appeal pack and no reviews. (https://apps.shopify.com/merchant-guard)
- Other Shopify GMC compliance scanner apps are free-tier, new, and have few or no reviews. They are pre-suspension checklists. (https://apps.shopify.com/gmc-compliance-tool)
- Search Engine Land says reinstatement almost always requires several issues to be fixed before appeal, supporting a fix-then-verify-then-appeal sequence. (https://searchengineland.com/fix-suspended-google-merchant-center-account-474404)
- Google's own Merchant Center help and misrepresentation policy are generic and do not say which signal triggered a given suspension. (https://support.google.com/merchants/answer/13585221?hl=en)
- Shopify Community peer advice on what works and what does not is generic and unstandardised. (https://community.shopify.com/t/gmc-misrepresentation-suspensions-what-actually-works-vs-what-doesn-t/608494)
