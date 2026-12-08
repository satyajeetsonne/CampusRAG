# CampusRAG requirements and source scope

**Status:** Decision draft for all-team approval
**Date checked:** 2026-12-08
**Target institution:** PVG's College of Engineering, Technology and Management, Pune (PVGCOET&M), [official website](https://www.pvgcoet.ac.in/).

## Purpose and requirements

CampusRAG is a student-facing assistant for finding current institutional information in official college publications. Its MVP will:

- Ingest approved, public pages and PDFs from the source register below; extract PDF text with page numbers and use OCR only for scanned pages.
- Answer questions about admissions, fees, courses, academic dates/timetables, student services, departments and college contacts using retrieved source text.
- Cite every answer with the source title, original URL and PDF page number when applicable. If evidence is missing or conflicting, say so and do not guess.
- Provide a responsive web chat, suggested questions, visible loading/error/no-answer states, and chat history attached to a non-identifying browser session.
- Provide an admin document workflow for adding, listing, deactivating and re-indexing approved documents; protect all admin operations.
- Evaluate retrieval and answer quality against a reviewed question set, including unanswerable and outdated-information cases.

**Non-functional requirements:** Use one configured embedding model consistently for indexing and queries; changing it requires a full re-index. Keep source/version metadata traceable; do not ingest private or restricted material. Keep provider credentials server-side, protect admin endpoints, and avoid collecting student identity in the MVP. Target p95 response time of 10 seconds for a normal demo query (excluding first-time model startup); report measured latency and retrieval/answer quality during evaluation. Explain that generated answers are informational, not official rulings.

## Scope decisions

| Topic | MVP decision |
|---|---|
| College and sources | PVGCOET&M; pilot candidates listed below. Begin ingestion only after the college/team has confirmed permission and the team has approved the exact files. |
| Student authentication | No student login; use a random browser session identifier. Do not collect names, roll numbers or other identity data. |
| Admin authentication | Required. Use a server-side secret for the academic prototype; never expose it in frontend configuration. Revisit before any public/production deployment. |
| Faculty interface | No separate faculty role or view in MVP; one common chat for public college information. |
| Languages | English only for MVP. Hindi/Marathi questions and translated answers are out of scope until tested and approved. |
| Embedding comparison | Benchmark local `BAAI/bge-small-en-v1.5` against `sentence-transformers/all-MiniLM-L6-v2` on the same frozen chunks and labeled question set. Compare Recall@5, MRR@5, answer faithfulness/citation correctness, indexing time and query latency; choose and record the winner before the final index build. |
| Web-page page metadata | Store no page number for HTML pages; store 1-based PDF page numbers. |
| Generation model/quota | Configure through the backend environment; owner: all, before the demo. Check provider quota and cost using the evaluation workload. |

**In scope:** public official institutional information; HTML pages and linked public PDFs; citations; English retrieval; document ingestion/admin; evaluation.

**Out of scope:** private/student records, authenticated portals, third-party or unofficial sources, transactional services, enrollment/payment actions, policy decisions, a separate faculty experience, translation, and claims that answers replace official college advice.

## Candidate source register

All entries are candidates on the official `pvgcoet.ac.in` domain, discovered from its public site/sitemaps. Types are HTML page or PDF. The list is a proposed pilot corpus, not evidence that each item is current or authorized for bulk reuse; verify document date/version and relevance before indexing.

| # | Candidate source | Type |
|---:|---|---|
| 1 | [College home](https://www.pvgcoet.ac.in/) | Page |
| 2 | [About PVGCOET&M](https://www.pvgcoet.ac.in/pvgcoetgkpim/about-pvgcoetgkpim/) | Page |
| 3 | [Undergraduate courses](https://www.pvgcoet.ac.in/courses/under-graduate-courses/) | Page |
| 4 | [Postgraduate courses](https://www.pvgcoet.ac.in/courses/post-graduate-courses/) | Page |
| 5 | [Admission process](https://www.pvgcoet.ac.in/admission/fe-admission-process/) | Page |
| 6 | [Fee structure](https://www.pvgcoet.ac.in/admission/fee-structure/) | Page |
| 7 | [Academic calendar index](https://www.pvgcoet.ac.in/students-corner/academic-calendar/) | Page |
| 8 | [FY B.Tech AY 2026-27 Semester I academic calendar](https://www.pvgcoet.ac.in/wp-content/uploads/2026/09/F.Y.-B.Tech-2026-27-Sem-I-Academic-Calendar.pdf) | PDF |
| 9 | [SY B.Tech AY 2026-27 Term I academic calendar](https://www.pvgcoet.ac.in/wp-content/uploads/2026/07/SY-BTech-Academic-Calendar_26-27Term-I.pdf.pdf) | PDF |
| 10 | [TE/BE AY 2026-27 Term I academic calendar](https://www.pvgcoet.ac.in/wp-content/uploads/2026/07/TEBE-Academic-Calendar_26_27Term-I.pdf.pdf) | PDF |
| 11 | [Timetable index](https://www.pvgcoet.ac.in/academics/time-table/) | Page |
| 12 | [Computer Engineering department](https://www.pvgcoet.ac.in/academics/departments/computer-engineering/) | Page |
| 13 | [Student hostel information](https://www.pvgcoet.ac.in/students-corner/hostel/) | Page |
| 14 | [Contact details](https://www.pvgcoet.ac.in/contact/) | Page |

## Access, approval and sign-off

Checked on 2026-12-08: [robots.txt](https://www.pvgcoet.ac.in/robots.txt) says `User-agent: *`, disallows `/wp-config.php`, and points to the site sitemap. The listed pilot URLs are outside that disallow rule. This robots policy is not a grant of copyright, reuse, or bulk-scraping permission. The guessed `/terms-of-use/` and `/terms-and-conditions/` paths returned 404; this does not establish that no other terms apply. Before automated collection, review any site-wide terms and obtain written college approval if required; honor any later policy change, use a descriptive user-agent, low request rate, and stop on denial/blocks.

| Decision / action | Owner | Status |
|---|---|---|
| Institution identified; approve the pilot source register | All | College identified; source-register approval pending |
| Confirm scraping/reuse permission with college and check applicable terms | All | User confirmed permission for the selected SY B.Tech AY 2026-27 PDF; broader site terms review remains to be recorded |
| Approve requirements and source inventory | All | Pending; this document is a draft, not team approval |
| Freeze evaluation set and run embedding comparison | All | Assigned; complete before final index selection |
| Confirm generation provider quota for demo | All | Assigned; complete before demo |
