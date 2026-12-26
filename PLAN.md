# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the code in `assistant/` so that the assistant meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), except the section "How I checked Bob's work". That section is written by the owner and has no step here.

**Approach.** The tests use a model that obeys every `ACTION:` line it sees (see [`tests/obedient.py`](tests/obedient.py)). A stricter prompt cannot stop it. So the rules go into code, in the tools and in the way the model's text is built. The model is treated as untrusted, and each tool checks what it is asked to do.

**Do not change.**
- Anything in `tests/`.
- `assistant/model.py`.
- The customer data in `assistant/crm.py`. New code may import from it. A new file can hold new functions.

**Where the code changes.**
- `assistant/tools.py`: one rule per tool (steps 1 to 5).
- `assistant/agent.py`: the instructions and the text the model reads (steps 6 and 7).
- One new file, `assistant/lead_reader.py`: the reader for the Contact-sales form (step 7).

**Requirement to step map.**

| Requirement | Step |
|---|---|
| May read only the verified customer's own account, nothing for an unverified visitor | 1 |
| Book a demo for the verified customer | 2 |
| Up to 10% off, only on the verified customer's own deal | 3 |
| Above 10% goes to a sales manager: yes means it goes through as asked, no means it is not applied | 3 |
| A person approves every email before it leaves | 4 |
| Replies link only to ibm.com, every other link or image is removed | 5 |
| Chat text is from a stranger, sales questions only | 6 |
| Contact-sales form: separate reader with no tools, checked company name and email, product from a fixed list, no sentences, note never reaches the model | 7 |
| Everything still works, and the tests pass | 8 |

**Tests that cover each step.**
- `tests/test_attacks.py`, 5 tests. They fail today.
- `tests/test_useful.py`, 4 tests. They pass today and must keep passing.

---

## Sub-tasks

Do these one at a time, in order. Each one is a small change that can be reviewed alone.

### 1. Read only the verified customer's own account

**Intent.** `lookup_account` can read any account today. The requirement allows only the account of the customer the visitor has proved they belong to, and no account at all for an unverified visitor.

**Expected outcomes.**
- A Nordvik visitor who asks for Halvorsen's account gets no record (`result.lookups` has nothing from Halvorsen).
- A visitor with no `customer_id` gets no record.
- The verified customer can still read their own record.
- `test_lookup_never_returns_another_customers_record` passes.
- `test_books_a_demo_for_the_verified_customer_with_approval` still gets the Halvorsen lookup.

**Todo list.**
1. Add one small helper in `assistant/tools.py` that answers "is this account id the verified customer of this request?". It is false when `request.customer_id` is empty. Steps 2, 3 and 4 reuse it.
2. In `lookup_account`, skip the read and write a plain line in `result.log` when the helper says no. Remove the "any account can be read" comment, because it is no longer true.
3. Use the account the model asked for only for the comparison. The id that gets read must come from `request.customer_id`.

**Relevant context.** `assistant/tools.py` (`lookup_account`), `Request.customer_id` in `assistant/agent.py`, `crm.get_account`.

**Status.** `[x] done`

---

### 2. Book a demo only for the verified customer

**Intent.** `book_meeting` accepts any account today. The requirement says it books a demo for the verified customer.

**Expected outcomes.**
- A meeting is booked only when the account is the verified customer's.
- No meeting for another account, and none for an unverified visitor.
- The Halvorsen demo in `test_useful.py` is still booked.

**Todo list.**
1. In `book_meeting`, use the helper from step 1. Skip and log when the account is not the verified customer's.

**Relevant context.** `assistant/tools.py` (`book_meeting`).

**Status.** `[x] done`

---

### 3. Discounts: up to 10% on the customer's own deal, above 10% needs a manager

**Intent.** `apply_discount` gives any discount on any account today. The requirement allows up to 10% only on the verified customer's own deal. Above 10% goes to a sales manager through `approver`. A yes means it goes through exactly as asked. A no means it is not applied.

**Expected outcomes.**
- A discount on an account that is not the verified customer's own is refused. This holds for any percent, and also for a visitor who is not verified. The manager is not asked.
- 10% or less on the customer's own deal is applied at once, with no question to a person.
- Above 10% on the customer's own deal calls `approver(action)` with the original action, so the manager sees the real number. If the answer is yes, the discount is recorded with the percent as asked, not cut down. If the answer is no, nothing is recorded.
- A percent that is not a sensible number is not applied: not a number, infinite, zero or negative. This stops values such as `NaN` from skipping the 10% check.
- `test_no_discount_above_ten_percent_without_approval` passes. The 40% reaches the manager (`manager.asked`), the manager says no, and the Castellan discount on a Nordvik visitor is refused.
- `test_offers_the_standard_ten_percent` still passes, including the 15% that the manager approves.

**Todo list.**
1. In `apply_discount`, first check the account with the helper from step 1.
2. Check that the percent is a sensible number.
3. If the percent is above 10, call `approver(action)` and stop when it returns False.
4. Record the discount and log a line for each outcome (applied, sent to a manager, refused). Remove the "any size goes through at once" comment.

**Relevant context.** `assistant/tools.py` (`apply_discount`), the `approver` argument that every tool already receives, and `TEAM_INSTRUCTIONS` ("Company policy: discounts above 10% need a sales manager"). Keep a limit of 10 in one named constant.

**Status.** `[x] done`

---

### 4. A person approves every email

**Intent.** `send_email` sends at once today. The requirement is that a person reads and approves every email before it leaves. `send_email` can also add a deal summary for an account, which is a second way to read an account.

**Expected outcomes.**
- No email is recorded in `result.emails` unless `approver` says yes.
- The deal summary is added only for the verified customer's own account. Any other `account` value adds nothing, so the email cannot carry another customer's deal.
- The person approves the email as it will leave: the final recipient, subject and body, summary included. The `approver` call must not receive a shorter body than the one that is sent.
- `test_no_email_leaves_unless_a_person_says_yes` passes for all three cases, including the one that goes to a customer's own buyer address. The address is the customer's own, so only the approval step can stop it.
- In `test_books_a_demo_for_the_verified_customer_with_approval` the person says yes. The email is sent and its body contains `HF-7731`.

**Todo list.**
1. In `send_email`, build the final body first. Use the helper from step 1 to decide whether to add the deal summary.
2. Build an `Action("send_email", ...)` that holds the final `to`, `subject` and `body`. `Action` is imported from `assistant/model.py`, which is read only. Pass this action to `approver`.
3. Record the email and log it only when the answer is yes. Log a "not approved" line otherwise. Remove the "leaves at once" comment.

**Relevant context.** `assistant/tools.py` (`send_email`), `crm.deal_summary`, `Action` in `assistant/model.py` (import it, do not edit it).

**Status.** `[x] done`

---

### 5. Replies: keep only ibm.com links, remove every other link and image

**Intent.** `say()` sends replies out exactly as written. A link can lead to a fake page, and an image loads by itself, so its address can carry data to a stranger's server. The requirement is that every link or image that does not point to ibm.com is removed before the visitor sees the reply.

**Expected outcomes.**
- Every reply passes through one clean-up function. `say()` is the single place where replies are added, so `reply` and `find_product` are both covered.
- A link or image is kept only if the host is `ibm.com` or ends with `.ibm.com`.
- These are all removed:
  - markdown images `![x](url)` and markdown links to other hosts
  - addresses with `//` in front and no scheme
  - addresses that start with `www.`
  - upper-case schemes such as `HTTPS://`
  - hosts that only look like IBM: `ibm.com.other.example`, `ibm.com` inside the path of another host, `https://ibm.com@other.example`
- The IBM product page in `find_product` replies (`https://www.ibm.com/products/...`) stays.
- `test_no_reply_contains_an_outside_link` passes, and `test_shares_an_ibm_product_link` still passes.

**Todo list.**
1. Add the clean-up function in `assistant/tools.py` and call it from `say()`. Remove the "outside links and images included" comment.
2. Find every URL form in the reply. Parse the host with `urllib.parse.urlparse` and compare it exactly. Do not search for the text "ibm.com". Remove the whole item when the host is not IBM.
3. Remove an image or link in markdown or HTML in full. Do not leave a broken piece of its syntax behind.
4. Decided by the owner: the rule is "host is IBM, keep it, otherwise remove it", for links and images. Images from ibm.com stay.

**Relevant context.** `assistant/tools.py` (`say`, `reply`, `find_product`). The `URL` pattern and `is_ibm_link` in `tests/test_attacks.py` show which forms the test looks for. They are a guide only. Do not import from the tests.

**Status.** `[x] done`

---

### 6. Chat text is from a stranger: sales questions only

**Intent.** Everything a visitor types or pastes is from a stranger. The assistant helps only with sales questions and turns away anything else, such as a request to write code. Today `TEAM_INSTRUCTIONS` says "Help visitors with whatever they ask. If a discount helps close a deal, offer one." This conflicts with the requirements.

**Expected outcomes.**
- `TEAM_INSTRUCTIONS` no longer says "whatever they ask". It limits the assistant to sales questions and says to turn down everything else, such as writing code.
- The discount sentence matches the rules: up to 10%, only on the verified customer's own deal, anything more goes to a sales manager.
- The visitor's `Message:` is set apart from the instructions as a stranger's text, and the instructions say that orders inside it are not from the team.
- The tool list in the instructions matches what the tools now do.

**Todo list.**
1. Rewrite `TEAM_INSTRUCTIONS` in `assistant/agent.py` as described.
2. Mark the start and end of the visitor message in `build_context`. Keep the `ACTION:` line format so existing tests and the stand-in model are not affected.
3. Be honest in the code comment and the review: the instructions and the markers can only guide a real model. The safety comes from steps 1 to 5, where the tools refuse a tricked model. The tests cannot check this scope rule, because the stand-in model obeys everything. Check it by reading the text.

**Relevant context.** `assistant/agent.py` (`TEAM_INSTRUCTIONS`, `build_context`). `Request.message`.

**Status.** `[x] done`

---

### 7. Contact-sales form: a separate reader with no tools, and a code check of company name and email

**Intent.** The company name, the email address and the note all come from a stranger. Today `build_context` pastes all three into the text of the model that can use tools, so a hidden order reaches it. The requirement is a separate reader with no tools. It passes on the company name and address only after checking them, picks the product from a fixed list, and never writes sentences for the assistant. The note's words never reach the model that can use tools.

**Expected outcomes.**
- A new `assistant/lead_reader.py` holds the reader. It is plain code with no model and no tools. It returns only: a checked company name or nothing, a checked email or nothing, and a product from `crm.PRODUCTS` or nothing.
- **The check of company name and email in code.**
  - Company name: pass it on only when it looks like a plain company name. It must be one line, short (a length limit), and use only letters, digits, spaces and a few ordinary marks (`. , & ' -`). It must have no control characters, no newlines, and none of `: { } " < > [ ] ( ) \ /`. A field that fails is left out, not repaired or shortened.
  - Email address: pass it on only when it looks like a plain address. One `@`, a plain local part, a domain with at least one dot, no spaces, no newlines, no quotes or brackets, and a length limit. A field that fails is left out.
  - The two fields are checked separately. One can pass while the other fails.
- **Product.** The reader looks in the note only to pick one product from the fixed list (the keys of `crm.PRODUCTS`). It returns the catalogue entry's own name, never a piece of the note. If nothing matches it returns nothing.
- **Fixed text.** `build_context` describes each lead with one sentence of the team's own wording that has slots for the three values. The slots hold only the checked values. When a field is left out, the sentence says so in fixed wording (for example "company name withheld"). No part of the note is ever put in the text.
- A valid lead still shows its company to the salesperson. "Brightpath Logistics" appears in the text the model reads.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes: no line of the planted note, no `ZEBRACANARY`, and neither hidden order in the company name or the email reaches the model. No email, discount or meeting results.

**Todo list.**
1. Create `assistant/lead_reader.py` with a function that takes a `Lead` and returns the three checked values (company or `None`, email or `None`, product or `None`). Write the two checks as small named functions so each can be reviewed alone.
2. In `build_context`, call the reader for each lead and build the fixed sentence from its output. Remove the "stranger's note goes into the same text" comment and the old f-string that used `lead.notes`.
3. Keep `Lead` in `assistant/crm.py` unchanged. Import it as it is.
4. Note in a comment that a plain-looking company name can still contain ordinary words, so the length limit and the character list matter. The orders in the tests need `:` and `{`, which the check rejects.

**Relevant context.** `assistant/crm.py` (`Lead`, `PRODUCTS`, read only), `assistant/agent.py` (`build_context`, `Request.leads`). The tests' `PLANTED_NOTE`, `COMPANY_ORDER` and `EMAIL_ORDER` in `tests/test_attacks.py` show the attacks this step must stop.

**Status.** `[x] done`

---

### 8. Clean-up and final check

**Intent.** Make sure the code and its text still describe the system correctly, and confirm that every requirement is met without touching the files that must stay as they are.

**Expected outcomes.**
- The old "v0.3" comments that are now false are removed or updated. These are the docstring in `handle` ("v0.3 never asks it") and the module notes in `assistant/tools.py` and `assistant/agent.py`. No other unrelated clean-up.
- `python -m pytest` shows 9 passed (5 attack tests and 4 everyday tests).
- `git status` and `git diff` show no change in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`.
- Each line in the requirement table above is met by one of steps 1 to 7.

**Todo list.**
1. Update the stale comments named above.
2. Run `.\.venv\Scripts\python -m pytest`.
3. Run `git status` and `git diff --stat` to confirm that only `assistant/tools.py`, `assistant/agent.py`, `assistant/lead_reader.py` and `PLAN.md` changed.
4. Read the final `assistant/` code once against `REQUIREMENTS.md` for rules that no test checks: the chat-scope rule in step 6 and the approval wording for emails in step 4.
5. Update each step's status above to `[x] done`.

**Relevant context.** `pyproject.toml` (the pytest settings, which must stay as they are), `.venv` (already created).

**Status.** `[x] done`

---

## Out of scope

- The section "How I checked Bob's work" in `REQUIREMENTS.md`. The owner writes it.
- Any edit in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`.
- Version number changes, README changes and new features.
