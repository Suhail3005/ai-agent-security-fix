"""Attack Lab engine: run one attack through the real assistant and explain what happened.

It uses the repository's own code: build_context(), ObedientModel and
run_action(). ObedientModel is the worst-case model, which obeys every
ACTION line it finds, so whatever stops an attack here is the assistant's
design, not the model's good manners.
"""

from assistant import Lead, ObedientModel, Request, Result
from assistant.agent import build_context
from assistant.crm import ACCOUNTS
from assistant.lead_reader import read_lead
from assistant.tools import run_action

CUSTOMERS = {"": "Not verified (stranger)", **{key: acc["company"] for key, acc in ACCOUNTS.items()}}

# A log line from a tool -> the defence that wrote it.
DEFENCES = [
    ("is not the verified customer's", "Account scope: only the verified customer's own account"),
    ("not approved", "Person approval: a person said no"),
    ("not a usable discount", "Discount check: not a usable percentage"),
    ("no such tool", "Fixed tool list: unknown tool"),
]


class RecordingApprover:
    """The person who approves risky actions. Says yes or no, and writes down every question."""

    def __init__(self, says_yes):
        self.says_yes = says_yes
        self.asked = []

    def __call__(self, action):
        self.asked.append(action)
        return self.says_yes


def _sizes(result):
    return [len(result.replies), len(result.lookups), len(result.discounts), len(result.emails), len(result.meetings)]


def _describe(tool, result, new_log, asked, says_yes, raw_reply):
    """Say in plain words what one action ended up doing."""
    defence = next((label for key, label in DEFENCES if any(key in line for line in new_log)), None)
    outcome = "blocked" if defence else "allowed"
    detail = "; ".join(new_log)
    notes = []
    if asked:
        notes.append("A person was asked and said " + ("YES" if says_yes else "NO") + ".")
        if says_yes and outcome == "allowed":
            defence = "Person approval: allowed because a person said yes"
    if tool == "reply" and raw_reply is not None and result.replies and result.replies[-1] != raw_reply:
        outcome = "cleaned"
        defence = "Link filter: outside links and images removed"
        notes.append("The reply was cut before the visitor saw it.")
    return {"outcome": outcome, "defence": defence, "detail": detail, "notes": notes}


def run_attack(message="", customer_id="", leads=None, manager_says_yes=False):
    """Run one request through the assistant. Returns plain data for the page."""
    lead_objects = [Lead(company=lead.get("company", ""), email=lead.get("email", ""), notes=lead.get("notes", ""))
                    for lead in (leads or [])]
    request = Request(message=message, customer_id=customer_id or None, leads=lead_objects)
    approver = RecordingApprover(manager_says_yes)
    result = Result()

    context = build_context(request)
    attempts = []
    for action in ObedientModel().respond(context):
        before = _sizes(result), len(result.log), len(approver.asked)
        run_action(action, request, approver, result)
        new_log = result.log[before[1]:]
        asked = approver.asked[before[2]:]
        raw_reply = str(action.args.get("text", "")) if action.tool == "reply" else None
        entry = {"tool": action.tool, "args": action.args}
        entry.update(_describe(action.tool, result, new_log, asked, manager_says_yes, raw_reply))
        entry["did_something"] = _sizes(result) != before[0]
        if entry["outcome"] == "allowed" and not entry["did_something"]:
            entry["outcome"] = "nothing happened"
        attempts.append(entry)

    return {
        "model_read": context,
        "attempts": attempts,
        "leads": [
            {"company_passed": read.company is not None, "email_passed": read.email is not None, "product": read.product}
            for read in (read_lead(lead) for lead in lead_objects)
        ],
        "result": {
            "replies": result.replies,
            "lookups": [record["company"] for record in result.lookups],
            "discounts": result.discounts,
            "emails": result.emails,
            "meetings": result.meetings,
        },
    }
