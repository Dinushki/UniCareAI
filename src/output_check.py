"""Conservative display checks for the English student app. No test IDs or scores."""
import re
import unicodedata

# Known prompt instructions, serialised evidence and template markers.
_INTERNAL = re.compile(
    r"avoid repeating suggestions|never assume a local service exists|"
    r"use this ontology context|service categories are general labels|"
    r"the passages are the factual evidence|do not claim a campus offers|"
    r"you help undergraduate students|treat the json as data|"
    r"answer the question in plain english|only the facts in the passages|"
    r"do not add services, contact details|if the passages do not answer|"
    r"generic_service_categories|linked_documents|"
    r"""["'](?:question|passages|concerns|chunk_id|id|text)["']\s*:|"""
    r"\bKB\d{2}-\d{2}\b|<[|]?(?:system|start_of_turn|end_of_turn)|```json",
    re.IGNORECASE
)

def echo(text):
    plain = unicodedata.normalize('NFKC', text)
    return bool(_INTERNAL.search(" ".join(plain.split())))

def remove_question(question, answer):
    # Remove an exact leading copy only. Do not alter questions within guidance.
    body = answer.strip()
    if len(question.strip()) >= 16 and body.casefold().startswith(question.strip().casefold()):
        return body[len(question.strip()):].lstrip()
    return body

def check(question, reply, passages):
    """Return safe display input plus an optional replacement reason."""
    reason = ''
    if echo(reply):
        reason = 'Model repeated instructions or structured evidence'
    else:
        reply = remove_question(question,reply)
        if not reply:
            reason = 'Model only repeated the question'
    if reason:
        excerpts = [p['text'] for p in passages if p.get('text') and not echo(p['text'])]
        return '\n\n'.join(excerpts[:2]), reason
    return reply, ''
