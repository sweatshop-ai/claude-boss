"""A question that has the owner type a command must name a Paste: one rule, for the guard and boss-ask."""
import re

# a command for the owner's hand, after `$ ` at a word start (a price like "5$ " does not match)
OWNER_COMMAND = re.compile(r"(?:^|[\s`'\"(\[])\$ +[A-Za-z./~_'\"-]")
PASTE_NAMED = re.compile(r"\bpastes?\b", re.I)


def needs_paste(text):
    return bool(OWNER_COMMAND.search(text)) and not PASTE_NAMED.search(text)
