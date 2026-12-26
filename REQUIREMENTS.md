# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- In Bob's plan, I checked that every requirement had a step, that the form check for company name and email was its own step (Step 7), and that nothing in tests/, assistant/model.py or the customer data in assistant/crm.py would be changed. I answered Bob's one open question: images from ibm.com stay, and links and images from every other host are removed (Step 5).

I said no to Bob's first edit of assistant/tools.py (the Step 1 change). I asked to see the exact change as text first, and I approved it before Bob applied it.

The tests said 5 failed and 4 passed before any change, because the five attack tests failed. After the changes, python -m pytest says 9 passed in 0.05s.