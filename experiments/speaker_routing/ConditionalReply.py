"""A45. Route between A44's two fixed original-pool shortlists without labels."""
import re
from experiments.speaker_routing.SpeakerFollowup import followup

MODES = ("user", "mixed", "wording", "score", "conditional")
RECALL = re.compile(r"\b(?:remind|recall|remember|again|earlier|previously|last time|"
                    r"previous (?:chat|conversation|discussion)|our (?:chat|conversation|discussion))\b")
OUTPUT = re.compile(r"\b(?:you|your|assistant|recommendations?|suggestions?|advice|"
                    r"responses?|replies|answers?|examples?|instructions?|tips?)\b")


def route(question, ranked):
    """Only question text and cached individual relevance are available here."""
    text = " ".join(question.casefold().replace("’", "'").split())
    old, reason = followup(text)
    explicit = old == "pair_keyword"
    recall = bool(RECALL.search(text))
    output = bool(OUTPUT.search(text))
    users = sorted((v for _, role, v in ranked if role == "user"), reverse=True)
    reply = max((v for _, role, v in ranked if role == "assistant"), default=None)
    competitive = reply is not None and (len(users) < 3 or reply > users[2])
    leading = reply is not None and (not users or reply > users[0])
    # Direct references are sufficient. Ambiguous recall needs stronger evidence.
    conditional = explicit or (output and competitive) or (recall and leading)
    decisions = dict(user=False, mixed=True, wording=explicit, score=competitive, conditional=conditional)
    return decisions, dict(reason=reason, recall=int(recall), output=int(output),
                           leading=int(leading), competitive=int(competitive),
                           reply=reply, first_user=users[0] if users else None,
                           third_user=users[2] if len(users) >= 3 else None)
