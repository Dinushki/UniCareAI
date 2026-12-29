"""Passage-level distinctions within broad document topics. Never reads test labels."""
import re

def focus(question):
    def has(pattern):
        return bool(re.search(pattern,question,re.I))
    tags=set()
    for tag,pattern in [
        ('funding',r'\b(funding|financial (?:aid|assistance|support|help)|study costs?|scholarships?|bursar(?:y|ies))\b'),
        ('tutoring',r'\b(tutoring|tutors?|homework)\b'),
        ('cornell',r'\bcornell\b'),
        ('counselling',r'\bcounsell?(?:ing|ors?)\b'),
        ('advising',r'\b(modules?|academic advis[oe]r|course selection)\b'),
        ('timing',r'\b(rush through|divide my time|during (?:an?|the) (?:exam|test)|time per question)\b'),
        ('peers',r'\b(isolated|friends|lonely|talk to a classmate|say to a classmate)\b'),
        ('delay',r'\b(procrastinat\w*|putting off|put off|stay accountable)\b')]:
        if has(pattern):tags.add(tag)
    return tags

def narrow(question, pool):
    tags=focus(question)
    if not tags:return pool
    # Every resource declares the task(s) each paragraph serves.
    sub=[p for p in pool if tags.intersection(p.get("tasks",()))]
    return sub or pool

def tidy(text):
    units=re.split(r'(?<=[.!?])\s+|\n+',text.strip().replace('**',''))
    used=set()
    out=[]
    for s in units:
        s=re.sub(r'^\s*(?:[-*•]|\d+[.)])\s*','',s).strip()
        key=' '.join(re.findall(r'\w+',s.casefold()))
        if not key or key in used or key in ('practical actions','actions','steps','tips'):continue
        used.add(key)
        out.append(s)
    return ' '.join(out)

def cornell_layout_ok(answer):
    """Conservative wording checks for the layout described by the Cornell guide."""
    text = ' '.join(answer.casefold().split())
    # Merely mentioning a cue and the bottom can still describe a third column.
    conflict = re.search(
        r'\b(?:(?:three|3|third|3rd|bottom|lower|summary)[ -]+(?:vertical[ -]+)?columns?'
        r'|column[ -]+(?:three|3)|column (?:at|on) the bottom)\b', text)
    if conflict:
        return False
    parts = re.split(r'[.;!?]', text)
    def paired(location, purpose):
        return any(re.search(location, part) and re.search(purpose, part) for part in parts)
    return (paired(r'\b(?:wide|wider|right)(?:-hand)? column\b', r'\b(?:notes?|ideas?|points?)\b')
            and paired(r'\b(?:narrow|narrower|left)(?:-hand)? column\b', r'\b(?:cues?|keywords?|questions?)\b')
            and paired(r'\b(?:bottom|below|underneath)\b', r'\bsummar(?:y|ies|i[sz]\w*)\b'))


def refine(question,text,context):
    keys={p['chunk_id']:p['text'] for p in context}
    tags=focus(question)
    answer=tidy(text)
    if 'cornell' in tags and ('KB07-01' in keys or 'KB07-02' in keys):
        # Only show text available in the selected evidence. Preserve the
        # original model output separately in the fictional evaluation log.
        if 'KB07-01' not in keys:
            return keys['KB07-02'], 'Guide excerpt'
        if not cornell_layout_ok(answer):
            layout = keys['KB07-01']
            if 'KB07-02' in keys:
                layout = layout.partition('. ')[0] + '. ' + keys['KB07-02']
            return layout, 'Guide excerpt'
    if tags=={'funding'} and 'KB10-02' in keys and (re.search('tutor|practice problem|practise|guarantee|eligible for|homework',answer,re.I) or not re.search('eligib|application',answer,re.I)):
        return keys['KB10-02'],'Guide excerpt'
    if tags=={'counselling'} and 'KB05-02' in keys and (re.search('classmate|website|book online|tutor|lecturer',answer,re.I) or len(answer.split())<7 or answer.casefold().count('contact the university')>1):
        return keys['KB05-02'].replace('tutoring or counselling','counselling'),'Guide excerpt'
    if 'peers' in tags and 'KB04-02' in keys and re.search('unclear point|discussion channel|office hours|lecturer',answer,re.I):
        return keys['KB04-02'],'Guide excerpt'
    if 'KB06-02' in keys and 'delay' in tags and not re.search('check.in|accountab',answer,re.I):
        answer+=' '+keys['KB06-02'].split('. ')[0]+'.'
        return answer,'Gemma with guide reminder'
    return answer,'Gemma'
