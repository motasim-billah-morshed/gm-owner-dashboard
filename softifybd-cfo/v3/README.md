# SoftifyBD Limited · Chairman & CFO Office V3

[ড্যাশবোর্ড খুলুন](https://motasim-billah-morshed.github.io/gm-owner-dashboard/softifybd-cfo/v3/) · [আগের সংস্করণ](https://motasim-billah-morshed.github.io/gm-owner-dashboard/softifybd-cfo/v2/)

## ব্যবহারের সংক্ষিপ্ত নির্দেশনা

১. শুরুতে **আমার দিন** খুলে আজ, আগামীকাল, পরশু এবং মেয়াদ পেরোনো কাজ দেখুন। নাম লিখে বাঁ পাশের ৪২টি মডিউল খুঁজুন। ফোনে ☰ চাপুন।

২. **মাসিক বাজেট** থেকে চলতি বরাদ্দ ও নির্দিষ্ট খরচ যাচাই করুন। **নতুন মাস** থেকে নির্দিষ্ট খাত, আগের পরিবর্তনশীল খরচ বা তিন মাসের গড় ব্যবহার করুন। নতুন মাসের আয়, বেতন ও পরিবর্তনশীল ব্যয় যাচাই না করে পূর্বাভাস ব্যবহার করবেন না।

৩. **রিকুইজিশন** থেকে একটি বাজেট খাত বেছে আবেদন করুন। অনুশীলনের জন্য প্রথমে CTO বেছে নিন। ইনবক্সে Department Head, Finance Manager ও CFO ভূমিকা দিয়ে পর্যালোচনা করুন। ১ লাখ টাকার বেশি হলে বোর্ডের ধাপও রয়েছে। আবেদনকারীর নিজের ধাপ বাদ যায়। অনুমোদিত অঙ্ক সংরক্ষিত থাকবে। পুরোনো V2 আবেদনে নতুন বাজেট লিংক নেই।

৪. **ক্রয় ও বিল যাচাই** থেকে কোটেশন, ক্রয়াদেশ, গ্রহণ, ইনভয়েস, পৃথক পেমেন্ট অনুমোদন ও পরিশোধ রেকর্ড করুন। উদাহরণ হিসেবে Finance Manager বিল মেলাবেন, CFO অনুমোদন দেবেন ও Accounts Officer পেমেন্ট রেকর্ড করবেন। ডেমোর ভূমিকা বদল বাস্তব অনুমতির বিকল্প নয়। কোনো ব্যাংকে টাকা পাঠানো হয় না।

৫. **বিল ও পেমেন্ট** থেকে একটি সাধারণ বিল দিলে ডেবিটের ধরন বাছুন। নগদ ক্রেডিট স্বয়ংক্রিয়। বাতিলে বিপরীত জার্নাল থাকে। এই সরাসরি এন্ট্রি পথটি পরীক্ষার জন্য। সব বাস্তব ব্যয় প্রতিষ্ঠানের অনুমোদন নিয়মের অধীন রাখতে হবে।

৬. **আয় স্বীকৃতি** সমান মাসিক সেবা ধরে অগ্রিম ও চুক্তির দায় হিসাব করে। প্রতিটি মাসে সেবা নিশ্চিত করে পোস্ট করুন। **মাস বন্ধ ও যাচাই** ব্যালেন্স মেলানোর প্রমাণ চায়। বাজেট, ক্রয়, পেমেন্ট ও জার্নালের স্থানীয় লক অন্য রেজিস্টার বন্ধ করে না।

৭. **ব্যাকআপ ও পুনরুদ্ধার** থেকে স্থানীয় তিন কপির একটিতে ফিরতে পারবেন। JSON ডাউনলোড একটি আর্কাইভ। বাইরের JSON ফাইল সরাসরি খুলে ওভাররাইট করা যায় না। ব্রাউজারের তথ্য মুছলে সেখানকার সব কপি মুছে যাবে। V3 প্রথমবার একই ব্রাউজার প্রোফাইল ও GitHub Pages ঠিকানা থেকে V2, তা না থাকলে V1 ডেমো কপি করে। আলাদা ডিভাইসে নিজে থেকে যাবে না।

৮. ডেমোতে সব হিসাব কাল্পনিক। ফিল্টার টেবিলের দৃশ্যমান সারিতে প্রযোজ্য। তারিখ ফিল্টারের জন্য YYYY-MM-DD কলাম ব্যবহার করুন। জার্নাল কেবল নতুন পোস্টের হিসাব। আসল ওপেনিং ব্যালেন্স, পুরোনো ব্যয়, ঐতিহাসিক লেজার ও আলাদা রেজিস্টারের তথ্য একসঙ্গে ধরে চূড়ান্ত আর্থিক বিবরণী তৈরি হয় না। খোলা ট্যাবের রিমাইন্ডার ও ক্যালেন্ডার ফাইল আলাদা। CFO সহকারী স্থানীয় নিয়মে উত্তর দেয়।

## CTO handoff

The public app is static. The Python source is an optional internal pilot. Run only with synthetic records pending signoff. Never commit production records, tokens or database files. Keep V1 and V2 intact. Copy the v3 directory to an isolated host with Python 3.12. Serve only through the application, behind corporate MFA, HTTPS, network controls and rate limits on a dedicated origin. Do not expose the directory through a static server. Use separate managed browser profiles. HTTP Basic in this pilot is for testing only.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install fastapi==0.141.1 uvicorn httpx==0.28.1
python test_team.py
python team.py add officer1 staff
python team.py add manager1 head
python team.py add accounts1 finance
python team.py add chairman1 cfo
python team.py add reviewer1 board
uvicorn team:app --host 127.0.0.1 --port 8000
```

Use a fresh private CFO_HOME outside the repository, default ~/.softify-cfo-v3. Do not point this at a V2 database. Passwords are prompted locally. No users or credentials are included.

- Open / in separate profiles for staff workflow. The CFO opens /desk. In the 119-task module use সার্ভারে কাজ দিন for actual pilot assignment. Local demo assignments stay local. The server panel displays open shared work and imported rows. Refresh to see new rows. GET /api/work, /api/feed, /api/audit, /api/snapshot have distinct role scopes. Writes use JSON and the X-CFO header with value internal. See test_team.py.
- Shared tasks allow submission and independent verification. Shared requisitions run through head, finance, CFO and, above BDT 100,000 or for CFO-originated requests, board. Exclude the originating role. A returned request needs a new submission. Shared requests and local procurement simulations are separate. The server does not release any money.
- /desk offers manual CFO-only snapshot save and recovery across browsers. Server snapshots retain up to 30 versions per CFO and reject stale revisions. The latest is available through the UI. This does not make all demo registers multi-user books. The local simulation remains browser-specific, including its simulated roles.
- Run python team.py backup on a private scheduler. SQLite integrity is checked. Copy encrypted backups off-host under an approved retention policy. For a restore drill stop the test service and place a verified copy as team.sqlite3 in a new isolated CFO_HOME. Start a test instance, verify users, balances, audit and assignments and only then plan a controlled switchover.
- Adapt the internal ERP and CRM exports to the JSON array below. Run python team.py import /private/path/export.json. Money is in integer paisa. Unique key is source and ref. Exact duplicates are ignored. Any conflicting amount rejects the batch. This is read-only staging. It never changes historical budgets. Accepted categories are invoice, receipt, budget, expense and renewal.

```json
[{"source":"ERP","ref":"DEMO-01","day":"2026-12-13","category":"budget","paisa":100000}]
```

- python team.py outbox prints a routing queue through the day after tomorrow with escalation and idempotency keys. Assign an approved delivery adapter and directory, resolve role recipients and deduplicate per send window. No outbound service is enabled. python team.py digest previews open work. For approved internal delivery configure CFO_SMTP, CFO_FROM, CFO_TO and CFO_MAIL_PASSWORD privately using SMTP over TLS on port 465. Set the schedule in Asia/Dhaka. The pilot digest covers server work only.

## Production acceptance gates

1. Map stable IDs for tenant, account, budget line, employee, vendor, invoice and project. Sign off on the chart of accounts, opening balances, exchange rates, revenue policies, VAT and tax treatment. Match the user's original private records separately on a private host.
2. Replace simulated role switches with server policy for every write. Unify shared requisitions, PO lines, invoice matching, commitment release, independent payment and ledger posting in atomic transactions. Require explicit approvals for amendments, partial receipts, cancellation, reopening and exceptions. The sample thresholds need company approval.
3. Add department scopes, enterprise SSO/MFA, secure attachment vault, encrypted backup rotation, off-host tamper-resistant audit, alerting, restore drills and penetration testing. Keep the public demo synthetic. Do not enable financial write-back on Pages.
4. Confirm API credentials, pagination, retry and reconciliation in staging before enabling production integrations. Select approved AI and notification providers, test delivery and data access separately. No external generative AI, bank, SMS, WhatsApp, HRM or live ERP credentials are embedded.
5. Repeat reconciliation and user acceptance with Finance before cutover. The demo checks cover 36 months, 504 synthetic rows, 119 activities, payment posting, monthly date anchoring, approvals, procurement, revenue schedule, close and local recovery. No production certification is implied.
