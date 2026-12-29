"""Browse matching guidance when the local model server is unavailable."""
import re
from . import student_ontology as ont, focus, safety_layer as safety

def browse(q,chunks):
    route=ont.route(q)
    keys=set(route['document_ids'])
    result=safety.reply('guide','No matching local guide. Try a topic from Student guides or check Ollama.')
    result.update(mode='Offline guide search',presentation='No model answer')
    if not keys:return result
    words=set(re.findall(r'[a-z]{4,}',q.lower()))
    pool=focus.narrow(q,[p for p in chunks if p['document_id'] in keys])
    def relevance(p):
        return len(words.intersection(re.findall(r'[a-z]{4,}',(p['title']+' '+p['text']).lower())))
    if not pool:return result
    first=max(pool,key=relevance)
    selected=[p for p in pool if p['document_id']==first['document_id']]
    result.update(route=route,context=selected,answer='\n\n'.join(p['text'] for p in selected),
                  presentation='Guide excerpt',referrals=[ont.SERVICES[x][1] for x in route['services']])
    return result
