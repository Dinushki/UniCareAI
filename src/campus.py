"""Explicit institutional queries use source cards, separate from general RAG."""
from pathlib import Path
import re,json

CARDS=json.loads((Path(__file__).resolve().parents[1]/'data/campus.json').read_text(encoding='utf8'))
INSTITUTION=re.compile(r'\b(?:kdu|kotelawala defence university|kotelawala defense university)\b',re.I)
def card(question):
    if not INSTITUTION.search(question):
        return None
    if re.search(r'\b(?:careers?|graduate job|first job)\b',question,re.I):
        return CARDS[1]
    if re.search(r'\b(?:counsell?ing|counsell?ors?|adjusting|settling in)\b',question,re.I):
        return CARDS[0]
    return None
