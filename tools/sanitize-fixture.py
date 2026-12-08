"""Rewrite the captured Reddit fixture so it keeps the trap and drops the identity.

The trap this fixture exists for is field order: a subreddit object with a "name"
that is a ref (t5_...) sits before the account object. That order is preserved
here. Everything that identifies one account is replaced:

  - the account name
  - the subreddit ref
  - the session token field, which is a live secret and must never be committed
  - the user id and the account creation timestamps

The result is still a payload the extractor has to navigate; it is no longer
anybody's account.
"""

from pathlib import Path

FIXTURE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "reddit-me-json.txt"

raw = FIXTURE.read_text(encoding="utf-8")

# Only the fields the extractor reads survive, plus the surrounding structure that
# makes the field order real. A trimmed payload keeps the trap and cannot leak.
CLEAN = (
    '{"loid": "00000000exampleloid0", "kind": "t2", "data": {'
    '"is_employee": false, '
    '"subreddit": {"default_set": true, "display_name": "u_example-account", '
    '"display_name_prefixed": "u/example-account", "name": "t5_example", '
    '"subreddit_type": "user"}, '
    '"id": "exampleid", "total_karma": 1, "inbox_count": 0, '
    '"name": "example-account", "created": 1700000000.0, '
    '"has_verified_email": true, "link_karma": 1, "comment_karma": 0}}'
)

FIXTURE.write_text(CLEAN, encoding="utf-8")
print(f"rewrote {FIXTURE} ({len(raw)} -> {len(CLEAN)} bytes)")
