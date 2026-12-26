"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader is plain code:
it has no model and no tools, so nothing a stranger writes can make it do
anything. It hands on only three things:

  company   the company name, if it looks like a plain company name
  email     the email address, if it looks like a plain email address
  product   one product from the catalogue (a fixed list), if the note names it

A field that fails its check is left out as None. It is never repaired or
shortened. The reader never passes on a word of the note: the product it
returns is the catalogue's own name, not the stranger's text.
"""

import re
from dataclasses import dataclass

from . import crm

# One line, 60 characters at most: letters and digits (any language), spaces,
# and the marks . , & ' - in the middle. No colon, brace, quote or slash, so an
# order such as ACTION: ... {...} cannot pass. A plain-looking name can still
# hold ordinary words, which is why the length stays short.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-]){0,59}")

# name@domain.tld: plain letters, digits and . _ % + - only, no spaces.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MAX_EMAIL_LENGTH = 254


@dataclass
class ReadLead:
    """What the assistant is allowed to know about one lead."""

    company: str | None
    email: str | None
    product: str | None


def check_company(company):
    """The company name if it looks like a plain company name, otherwise None."""
    return company if PLAIN_COMPANY.fullmatch(company) else None


def check_email(email):
    """The email address if it looks like a plain email address, otherwise None."""
    if len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def pick_product(notes):
    """The catalogue name of the product the note asks about, or None.

    Only the fixed list in crm.PRODUCTS can come out, never the note's words.
    """
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Read one Contact-sales form message and hand on only the checked parts."""
    return ReadLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
