# VetCert PreCheck

_A flat-fee, AI-run consistency review that cross-checks a veteran-owned business's SBA VetCert application documents for conflicts and missing control evidence before the owner submits._

# Summary

- **Category:** Compliance document pre-check (productized, flat-fee, B2B micro-SaaS/service)
- **Customer:** Veteran-owned (VOSB) and service-disabled-veteran-owned (SDVOSB) small business owners who prepare their own VetCert packet, recertify, or reapply after a denial. They pay because a decline delays access to federal set-aside revenue, and the documents are hard for a non-lawyer to audit themselves. Consultants at roughly $795-$2,000 are out of reach for many of them, and free SBA materials are generic.
- **Offering:** Upload a packet (operating agreement or bylaws, minutes, tax returns, SAM profile, ownership and officer documents, resumes, VA/DD-214 evidence, and similar). Within 24 hours the customer receives a PDF and web report with: (1) a flagged-discrepancy list (names, titles, ownership percentages, dates, signatory authority that disagree across documents, each with page citations); (2) a missing-document list mapped to 13 CFR 128.303 and SBA's 'Preparing for certification' checklist; (3) a control-evidence gap table mapped to the control tests in 13 CFR 128.203/128.204, noting where control is only asserted and not documented; (4) neutral wording-fix suggestions the owner can take to their own attorney or advisor. It is a consistency checklist, not legal advice, an eligibility determination or a prediction of SBA's decision. The owner submits the application themselves.
- **Revenue model:** Flat fees per packet: Standard Pre-Check $149 (first review plus one free re-check of the corrected documents within 30 days); Reapplication Review $249 (cross-checks the prior denial letter against the new packet and drafts a change-log structure for the owner's explanation under 13 CFR 128.302); Recertification Watch $39 per year (reminder ahead of the three-year recertification plus a discounted $99 re-check, and an alert when the tool's rules change). Optional $60 add-on: human-reviewed report by a contracted veteran-experienced govcon specialist, who does not give legal advice. Money-back if the report is not delivered within 48 hours. No income or approval is promised.
- **Startup cost:** $1500
- **Monthly cost:** $450
- **Month-12 revenue (est.):** $24000
- **Agent-operable (claimed):** 80%

## Human checkpoints

- Legal review (a government-contracts attorney) of the disclaimers, terms of service, and the report template wording before launch, because the product sits next to legal advice and unauthorized practice of law rules differ by state.
- Business formation, bank account, payment processor and tax setup. These require a verified human identity and signature.
- A human validates the rule-mapping (13 CFR 128.203/128.204/128.303, SBA checklist) against current regulations and SBA guidance at launch and quarterly, and builds a gold-standard test set of at least 30 sample packets (synthetic or consented, anonymised) to measure accuracy.
- Spot-check review of a sample (initially 100%, then about 10-20%) of reports before delivery, and mandatory review of any report where the model's confidence is low or the documents are scanned or illegible.
- Handling refunds, disputes, and any customer message that asks for legal opinions, eligibility determinations or filing help, which must be declined and referred to counsel or an APEX Accelerator.
- Privacy and security decisions: customer documents contain tax returns and personal data (and possibly disability-related records). A human must approve the retention policy, the vendor DPAs, breach response, and choose to refuse or redact VA medical details.
- Genuine relationship outreach: a human accepts invitations to speak, joins community groups under the real founder identity, and answers questions in forums honestly disclosing the affiliation.
- Validating the market size from SBA or SAM.gov data before spending beyond the startup budget.

---

# VetCert PreCheck: Plan

## 1. Summary

VetCert PreCheck is a flat-fee document-consistency review for veteran-owned small businesses preparing an SBA VetCert (VOSB/SDVOSB) application, recertification or reapplication. SBA decides on the documents in the packet. Public OHA decisions show applicants losing on inconsistencies (for example minutes naming different presidents) and on control that is described but not shown in signed documents. Owners who prepare the packet alone rarely see these problems in their own files. We catch them before submission, for $149 instead of a $795-$2,000 consultant engagement.

**What it is not:** legal advice, an eligibility determination, a filing service, or a prediction of the SBA's decision. The customer signs and submits their own application. This positioning is deliberate and is the main legal-risk control.

## 2. Why this gap, and why customers choose us

The independent check found the layer between free generic material and high-priced advice poorly served:

| Alternative | What it does | Why customers still choose us |
|---|---|---|
| FEDCON (claims $795 per application; claim is vendor marketing) | Full-service application handling | We cost far less, the owner keeps control of the filing, and we deliver a document-by-document consistency review as a standalone product. Not a substitute for people who want it done for them; we say so. |
| Cherry Bekaert readiness assessment | Quote-based advisory for larger firms | We are priced and designed for the one-person owner with a clear flat fee. |
| Government-contracts law firms (Whitcomb, Koprince/SmallGovCon) | Legal advice on denials and packets | Attorneys are the right choice for legal strategy. We are a cheap first pass that makes the attorney's time shorter, and our report is designed to be handed to counsel. |
| SBA VetCert portal, fact sheet, vetcert@sba.gov | Free, generic checklists; SBA cannot pre-approve a packet | We review the customer's actual documents against each other. |
| $37 Payhip SDVOSB/VOSB checklist | Static checklist | A checklist cannot find that the bylaws say 51% and the tax return K-1 says 49%. We read the documents. |
| APEX Accelerators, Syracuse IVMF, SCORE | Free counseling, often limited capacity | Complementary. We refer to them, and many counselors may use or recommend a fast pre-check. |
| USFCR and SEO guides | Content leading to registration services | Information only, no document review. |
| NaVOBA | A different credential (not VetCert) | Not a substitute. |

Honest caveats: the checker rated willingness to pay at 5/10, and market size is unverified. The $795/$1,995 competitor prices are marketing claims. We treat both as hypotheses to test cheaply (Section 9).

## 3. Product

### Standard Pre-Check ($149)
Inputs: operating agreement or bylaws, meeting minutes, organizational documents, stock ledger or ownership schedule, tax returns, SAM.gov profile export, officer and owner resumes, VA/DD-214 documentation, any consultant contract (SBA requires disclosure of the contract when a third party prepared the application), and other items on the 13 CFR 128.303 list.

Outputs (PDF plus web view):
1. **Entity fact sheet** extracted from the documents: names, titles, ownership percentages, dates, signatories, with page references.
2. **Discrepancy list**: each conflict, both source citations, severity (likely to confuse a reviewer / minor / informational).
3. **Missing-document list** mapped to 13 CFR 128.303 and SBA's checklist.
4. **Control-evidence gap table**: for each control area under 13 CFR 128.203/128.204 (for example day-to-day management, long-term decision-making, board and voting, supermajority provisions, outside employment or time commitment), what the documents show and where control is only asserted. Phrased as 'the documents do not show X', never as 'you will be denied'.
5. **Wording suggestions** for the owner to discuss with their own attorney or advisor.
6. A standard disclaimer and a referral list (APEX Accelerators, SBA VetCert help, an attorney directory).
One free re-check of corrected documents within 30 days.

### Reapplication Review ($249)
Adds: upload of the SBA denial letter; the tool maps each stated reason to the new packet and produces a change-log skeleton the owner can use when preparing the explanation that 13 CFR 128.302 requires. The owner writes and signs the explanation.

### Recertification Watch ($39 per year)
Reminder ahead of the three-year recertification window, a $99 re-check, and a note when the rules or guidance the tool uses change. Reminder dates are set from the owner's own certification date, entered by them.

### Optional human-reviewed add-on ($60)
A contracted govcon specialist reads the AI report for errors. They do not give legal advice. Offered once we have a vetted contractor.

## 4. Build

**Architecture (agent-built, human-reviewed):**
- Frontend: a simple marketing site plus a customer portal (upload, payment, report download). Built with a framework such as Next.js on Vercel, or a no-code stack to start.
- Storage: encrypted object storage with per-customer keys, automatic deletion 30 days after delivery (the customer can request earlier deletion). No training on customer data.
- Pipeline: (1) file intake and OCR for scanned PDFs; (2) document classification; (3) structured extraction with a schema (people, roles, percentages, dates, signature blocks); (4) deterministic cross-document comparison code (not just LLM judgement) so conflicts are reproducible; (5) rule mapping from a versioned YAML file of the 13 CFR 128.203/128.204/128.303 requirements and SBA checklist items; (6) report generation with citations to page numbers; (7) a QA agent that re-reads each flagged item against the source text and drops any that it cannot cite.
- Rule library: written by an agent from the regulations and SBA guidance, then verified by a human (checkpoint). Each rule carries its citation and a last-verified date.
- Evaluation: a test set of at least 30 synthetic packets with seeded errors (different presidents, percentage mismatches, missing signatures) plus a few real anonymised ones with consent. Targets before launch: at least 90% recall on seeded discrepancies and under 10% false-positive rate on flagged items.

**Agent does:** write code, tests, the rule library draft, synthetic packets, the website copy, report templates. **Human does:** approve architecture and security, validate the rules and the test set, legal review of templates.

Build time: about 4-6 weeks part-time.

## 5. Launch

- Week 1-2 pilot: offer 10 free reviews to veteran owners in exchange for honest feedback and, only if they volunteer, a testimonial they write themselves. No fake reviews, ever. The pilot is disclosed as a pilot.
- Publish the accuracy method and test results honestly, including limitations.
- Launch publicly with the Standard Pre-Check, and add Reapplication Review and Recertification Watch after the first 25 paid reports.
- Human and agent: the agent drafts, the human approves everything published.

## 6. Customer acquisition (honest, platform-compliant)

1. **Search content (agent drafts, human reviews):** pages that answer real queries such as 'SDVOSB application denied what now', 'VetCert recertification checklist', 'inconsistent minutes SDVOSB', 'how to show veteran control in documents'. Each cites the regulation and SBA guidance. Includes a free downloadable consistency checklist as a lead magnet.
2. **Community participation (human, with agent research):** the founder answers questions in r/SDVOSB, r/govcon and LinkedIn GovCon groups under their real identity, discloses the affiliation when mentioning the product, and follows each community's self-promotion rules. Agents monitor for relevant threads and draft answers for the human to post. No automated posting, no sockpuppets, no multiple accounts.
3. **Partnerships (human):** offer APEX Accelerator counselors, Syracuse IVMF programs, VA OSDBU event organizers and SBA resource partners a free tool for their clients to try, and ask whether they would list it as one option. We do not pay for endorsements without disclosure.
4. **Newsletters and webinars (human):** pitch guest pieces to SmallGovCon-type publications, and attend SBA VetCert webinars to hear the questions owners ask.
5. **Government-contracts attorneys and consultants (human):** referral relationships in both directions. Attorneys get cleaner packets, and we send legal questions to them. Disclose any referral fee.
6. **Small paid search test (agent runs, human approves budget):** $300 across exact-match terms, with honest ad copy and no promise of approval.

## 7. Operations

| Area | Agent | Human |
|---|---|---|
| Intake and payment confirmation | Fully automated | Setup |
| Analysis and report generation | Fully automated | Spot-check review (100% at first, then 10-20% sample and all low-confidence cases) |
| Support email | Answers process questions (status, how to upload, what the report means) | Handles refunds, complaints, anything resembling a request for legal advice or eligibility opinion, and escalations |
| Rule maintenance | Monitors the Federal Register, SBA VetCert pages and OHA decisions for changes, then drafts rule updates | Verifies and approves each rule change |
| Recertification reminders | Scheduled emails | Review of templates |
| Reporting | Weekly metrics digest | Monthly review and decisions |
| Security | Automated deletion, log monitoring | Incident response, vendor reviews |

SLA: report within 24 hours of a complete upload, refund if not delivered within 48 hours. Unreadable or incomplete uploads trigger a request for better files.

## 8. Tools and services

Vercel or similar hosting; Stripe for payments (human opens the account); encrypted storage (for example S3 with KMS); an OCR service; a frontier LLM API with a zero-retention setting and a signed data agreement; a transactional email service; a help-desk inbox with AI triage; analytics that respect privacy; a PDF generation library; error monitoring; and a simple CRM. A contracted attorney (one-time review, then occasional) and a contracted govcon specialist (add-on).

## 9. Costs and financial expectations

**Startup (about $1,500):** attorney review of terms and disclaimers ($800-$1,000), entity formation and a business bank account ($150-$300), domain and initial tooling ($100), paid search test ($300 in the first month).

**Monthly (about $450 at modest volume):** hosting and storage ($40), LLM and OCR usage (about $3-$8 per report, so $150-$250 at 40 reports), email and support tools ($50), insurance (professional liability / errors and omissions, quoted around $60-$100 per month, to be confirmed with a broker), accounting and miscellaneous ($50).

**Revenue (conservative):** assume about 12 reports a month on average in the first year, with a mix of $149 and $249 reviews and a few $39 subscriptions, ramping from near zero to about 25-30 a month by month 12. That gives roughly $24,000 cumulative in year one. This is an estimate, not a forecast. The checker rated willingness to pay at 5/10, so we test it first: run the free pilot and a $149 pre-sale, and stop or reprice if fewer than 10 of the first 100 qualified visitors or conversations lead to a purchase intent.

Margin per report is high (cost of about $5 against $149), but human spot-checking time is the real cost early on.

## 10. Risks and mitigations

- **Unauthorized practice of law or regulated advice:** flat-fee checklist framing, no eligibility opinions, no filing, attorney-reviewed terms and report template, referral to counsel. Reports use language like 'the documents show / do not show', never 'you qualify / will be denied'.
- **Accuracy and false reassurance:** a clean report does not mean approval. Every report says so prominently. Deterministic comparison, citations to pages, QA agent, human sampling, and an error log. Any systematic error triggers a fix and a free re-run for affected customers.
- **Sensitive data:** tax returns, personal IDs, possibly disability information. Minimise (we do not require VA medical records and offer redaction guidance), encrypt, delete after 30 days, vendor DPAs, a clear privacy policy, and a breach plan.
- **Regulatory change:** versioned rules with last-verified dates and monitoring of SBA and OHA updates.
- **Weak willingness to pay or unknown market size:** validate with SBA/SAM.gov counts before scaling spend, and pre-sell.
- **Competitor response:** FEDCON or a law firm could add a cheap tier. Our edge is speed, price and a clear focus. We would lean into the reapplication and recertification repeat use.
- **Reputation:** no fake reviews or testimonials, ever. Only real customer feedback with consent.
- **SBA changes the process or adds its own pre-check:** a possible shift. Pivot to related certifications (for example other SBA programs) if needed, subject to the same checks.

## 11. Success measures

- Pilot: at least 8 of 10 pilot users say the report found something they had missed; at least 60% of flagged items rated 'correct and useful'.
- Accuracy: at least 90% recall and under 10% false positives on the test set, tracked monthly.
- Conversion: visitor-to-upload at least 3%, upload-to-paid at least 25% for people who reach the pricing page.
- Volume: 10 paid reports a month by month 4, 25-30 by month 12.
- Quality: median delivery under 12 hours, refund rate under 5%, support tickets per report under 0.5.
- Customer outcomes: voluntary follow-up survey on whether certification was granted. Reported as self-reported and not used as marketing without consent, and never as a guarantee.
- Repeat: at least 30% of Standard customers take the Recertification Watch.

## 12. First-week action list

| Day | Agent | Human |
|---|---|---|
| 1 | Pull the current text of 13 CFR 128.203, 128.204, 128.302, 128.303 and the SBA fact sheet. Draft the rule library as a structured file with citations. | Decide the business name and domain. Book a consultation with a government-contracts attorney. |
| 2 | Generate 30 synthetic sample packets with seeded errors (mismatched presidents, percentage conflicts, missing signatures). Research SBA and SAM.gov data on certified firm counts and application volumes. | Review the market-size numbers and set a go/no-go threshold. |
| 3 | Build the extraction and cross-document comparison prototype and run it against the test set. Draft the landing page and the report template. | Review the rule library for accuracy. |
| 4 | Draft the privacy policy, terms and disclaimers for attorney review. Prepare a list of 50 communities, newsletters and APEX or IVMF contacts. | Send drafts to the attorney. Open the business bank account and Stripe account. |
| 5 | Measure recall and false positives and fix failures. Draft 3 search-targeted articles and the free checklist. | Review and edit the articles. Join relevant communities under the real identity and read the rules. |
| 6 | Build the upload, payment and delivery flow in test mode. Write the pilot invitation. | Send the pilot invitations to personal and professional contacts. Contact two APEX counselors. |
| 7 | Run an end-to-end test with a synthetic customer. Prepare the weekly metrics dashboard. | Go/no-go on the pilot based on the test accuracy and attorney feedback. |


## Evidence

- A 2025 OHA decision upheld a recertification denial because meeting minutes named different presidents; SBA declines applications with inconsistent information. (https://smallgovcon.com/sbaohadecisions/oha-show-me-the-management-or-fail-sdvosb-certification/)
- SBA warns that veteran control should be spelled out in business documents and minutes, and a narrative description is not enough. (https://smallgovcon.com/service-disabled-veteran-owned-small-businesses/sbas-sdvosb-warning-spell-out-veteran-control-in-business-documents-and-minutes/)
- 13 CFR 128.303 lists the documents an applicant must submit, including a consultant contract when a third party prepares the application, so paid preparers are a normal part of the process. (https://www.law.cornell.edu/cfr/text/13/128.303)
- SBA publishes a 'Preparing for certification' fact sheet with a document checklist; it is generic and does not review an applicant's own documents. (https://www.sba.gov/sites/default/files/2024-04/Preparing-for-certification-VetCertFactSheet-508c_0.pdf)
- FEDCON advertises VetCert application handling at $795 and claims competitors charge $1,995 or more (vendor marketing, unverified). (https://fedcon.com/landing/vosb)
- Cherry Bekaert sells VOSB/SDVOSB readiness assessments, confirming a paid advisory layer exists, aimed at larger firms with quote-based pricing. (https://www.cbh.com/industries/government-contracts-consulting-services/agencies/veteran-owned-business-certification-advisory-services/)
- Reapplication after a denial requires a full explanation of the denial and the changes made, creating a repeat-use case. (https://www.law.cornell.edu/cfr/text/13/128.302)
- A $37 static SDVOSB/VOSB document checklist exists on Payhip, showing low-priced products exist but offer a checklist rather than a review of the customer's own documents. (https://payhip.com/b/gOcuh)
- Government-contracts law firms publish guidance on SDVOSB denials and next steps, representing the high-end legal option. (https://www.whitcomblawpc.com/articles/sdvosb-certification-denied-steps-for-veterans)
- Syracuse IVMF publishes free guidance on getting VOSB/SDVOSB certified, a free but generic alternative and a potential referral partner. (https://ivmf.syracuse.edu/2025/04/02/how-to-get-your-business-vosb-or-sdvosb-certified/)
- The SBA VetCert portal is the free official channel where certification is applied for. (https://veterans.certify.sba.gov/)
