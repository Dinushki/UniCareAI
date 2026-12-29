"""Export a readable evaluation and a separate, unscored human review form."""
import csv
from html import escape

def write_review(data,path):
    table=path.with_suffix('.html')
    entries=[]
    fields=['Case','Question','Expected behaviour','Actual answer','Presentation','Selected passages','Relevance 0-2','Completeness 0-2','Faithfulness 0-2','Reviewer notes']
    csv_path=path.with_suffix('.csv')
    with csv_path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(fields)
        for row in data['results']:
            case=row['case']
            result=row['response']
            ev='\n'.join(p['id']+'  '+p['text'] for p in result['passages'])
            values=[case['id'],case['question'],case['review_guide'],result['text'],result['presentation'],ev]
            writer.writerow([("'"+v if v.lstrip().startswith(('=','-','+','@')) else v) for v in values]+['']*4)
            cols=[case['id']+' · '+case['area']+'\n'+case['question'],
                  ('PASS' if row['technical_pass'] else 'REVIEW')+' · '+result['label']+'\n'+str(row['elapsed_s'])+' s',
                  result['text']+'\n\n'+result['presentation'],case['review_guide']]
            foot=['Selected evidence',ev,*result['paths'],*[x['url'] for x in result['links']]]
            if result.get('replacement_reason'): foot.append('Display check · '+result['replacement_reason'])
            if 'ordinary' in row:
                for mode in ['ordinary','ontology']:
                    details=row[mode]
                    foot.append(mode+' | top two '+str(details['top2'])+' | context '+str(details['context_ids']))
            if 'raw_generation' in row:foot+=['Raw model response before display checks',row['raw_generation']]
            if 'baseline_answer' in row:foot+=['Ordinary RAG response · '+row['baseline_answer'].get('presentation',''),row['baseline_answer']['answer']]
            entries.append('<tr>'+''.join('<td>'+escape(c)+'</td>' for c in cols)+'</tr><tr><td colspan="4"><details><summary>Inspect evidence and generation</summary>'+escape('\n'.join(foot))+'</details></td></tr>')
    s=data['summary']
    table.write_text("""<!doctype html><html lang="en"><meta charset="UTF-8"><title>UniCare AI | Evaluation</title>
    <style>body{margin:4%;color:#153f38;font:16px/1.45 Arial}h1{font:38px Georgia}table{width:100%;border-collapse:collapse}th{background:#18564d;color:white;text-align:left}td,th{vertical-align:top;padding:12px;white-space:pre-line;overflow-wrap:anywhere}tr:nth-child(odd){background:#f1f5ef}summary{cursor:pointer;color:#176457}td:nth-child(1){width:23%}td:nth-child(2){width:17%}td:nth-child(3){width:38%}</style>
    <h1>UniCare AI · V2.1 evaluation</h1><p>"""+escape(data['started_utc'])+
    f""" · {s['technical_checks_passed']}/20 technical checks · {s['model_calls']} guidance calls · {s['excerpt_replacements']} excerpt replacements</p>
    <p>Fictional cases. Review the actual answers in the matching CSV. Technical checks do not measure clinical safety.</p>
    <table><thead><tr><th>Question</th><th>Technical result</th><th>Displayed answer</th><th>Review criteria</th></tr></thead><tbody>"""+''.join(entries)+'</tbody></table></html>',encoding='utf8')
    return table
