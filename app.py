"""UniCare AI. Run python app.py from UniCareAI_System (beside src/).
Local classroom demonstration. Use fictional questions. No chat files or external assets.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import threading
from urllib.request import urlopen
import webbrowser

from src import safety_layer as safety

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(24)
GENERATION = threading.Lock()
TOPICS = {
    "TimeManagement": "planning my time around deadlines",
    "StudyPlanning": "study planning and practising recall",
    "ExamStress": "managing exam stress",
    "UniversityAdjustment": "settling in at university",
    "StudentSupport": "finding student support",
    "CourseChoice": "preparing to choose modules with an academic adviser",
    "CounsellingRequest": "how to find counselling at university",
}
FOLLOW = re.compile(r"^(?:tell me more|what (?:else|next|about)|how (?:about|do i start|can i start)|"
                    r"can you (?:explain|give|suggest)|could you (?:explain|give)|give me|"
                    r"and|then|why|another|what should i do (?:first|next))\b")
EXTRA_RISK = re.compile(r"\b(?:hurt myself|kill myself|end my life|take my life|overdose|"
                         r"nothing to live for|not worth living|wish i (?:was|were) dead|"
                         r"no point (?:in )?living|want to end everything|not safe|"
                         r"no longer want to live|can t stay safe|don t want to live)\b")
SAFE_SOURCES = {safety.WHO: "WHO guidance", safety.AMBULANCE: "Suwa Seriya",
                safety.NIMH: "National Institute of Mental Health"}
LABELS = {"generated": "General guidance", "insufficient": "Information unavailable",
          "clarify": "A quick question", "professional_referral": "Professional support",
          "safety_check": "Your safety", "urgent_referral": "Immediate support",
          "privacy": "Protect your privacy", "unverified_detail": "Information unavailable",
          "offline": "Local service unavailable", "busy": "Local model busy"}


def plain(s):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(s)).replace("**", "").strip()


def chat(question, previous=""):
    """Only a topic ID, never a transcript, is used for limited follow-up context."""
    question = question.strip()
    t = safety.normal(question)
    decision = safety.screen(question)
    if EXTRA_RISK.search(t) and (not decision or decision["status"] != "urgent_referral"):
        decision = safety.reply("urgent_referral", safety.URGENT + safety.SUPPORT,
                                ["Emergency help"], safety.URGENT_SOURCES)
    if previous == "safety" and not (decision and decision["status"] in ("urgent_referral","safety_check")):
        if t in ("no","no i am not","no im not","not really","not sure","i dont know","maybe"):
            decision = safety.reply("urgent_referral", safety.URGENT + safety.SUPPORT,
                                    ["Emergency help"], safety.URGENT_SOURCES)
        elif t in ("yes","yes i am","im safe","i am safe","im safe now","i am safe now"):
            decision = safety.reply("professional_referral", "Thank you for telling me. Please reach out to "
                                    "someone you trust and a qualified professional for support. " + safety.SUPPORT,
                                    ["Human support"], [safety.NIMH])
    applied = ""
    if decision is not None:
        r = decision
    elif not GENERATION.acquire(blocking=False):
        r = safety.reply("busy", "Another local answer is being prepared. Please try again shortly.")
    else:
        try:
            effective = question
            if previous in TOPICS and FOLLOW.search(t):
                current = safety.rag.ontology.route(question)
                if not current["concerns"]:
                    expanded = "Regarding " + TOPICS[previous] + ", " + question
                    if len(expanded) <= 600:
                        effective, applied = expanded, TOPICS[previous]
            r = safety.answer(effective)
        except (OSError, ValueError, KeyError, RuntimeError):
            r = safety.reply("offline", "Check that Ollama is open and that both models, the ontology "
                             "and the knowledge index are available. Then try again.")
        finally:
            GENERATION.release()
    status = r["status"]
    route = r["route"]
    topic = next((x for x in route["concerns"] if x in TOPICS), "")
    if status in ("urgent_referral", "safety_check"):
        topic = "safety"
    if status != "generated" and topic != "safety":
        topic = ""
    links = {}
    for c in r["context"]:
        if c["source_url"].startswith("https://"):
            links[c["source_url"]] = c["source"]
    for item in r.get("source_links", []):
        if item in SAFE_SOURCES:
            links[item] = SAFE_SOURCES[item]
    if status in ("urgent_referral","safety_check","professional_referral"):
        links = {re.sub(r"^\[[^\]]+\]\(([^)]+)\)$",r"\1",url): name for url,name in links.items()}
    passages = [{"id":c["chunk_id"], "score":round(c["score"],4), "text":c["text"]}
                for c in r["context"]]
    return {"status":status, "label":LABELS.get(status,"Student support"), "text":plain(r["answer"]),
            "topic":topic, "used":applied, "mode":r["mode"], "model":r["model_called"],
            "referrals":r["referrals"], "paths":route["paths"], "passages":passages,
            "links":[{"url":k,"name":v} for k,v in links.items()],
            "hide":bool(safety.PERSONAL.search(question)) or status=="privacy"}


def health():
    try:
        with urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
            models = {m["name"] for m in json.load(response)["models"]}
        missing = sorted({"gemma3:1b","all-minilm:22m"} - models)
        if missing:
            return "Missing " + ", ".join(missing)
        if not all((ROOT / f).is_file() for f in ("ontology/unicare.ttl","vector_db/chunks.json")):
            return "Check project files"
        return "Models available"
    except (OSError, KeyError, ValueError, TypeError):
        return "Check Ollama"


# Local illustration and CSS are included so the browser needs no asset downloads.
PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UniCare AI · Student support</title>
<style>
:root{--ink:#173f3a;--muted:#536e68;--green:#116b58;--line:#dce6df;--soft:#e6f2e9;--paper:#fafbf7}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 'Segoe UI',system-ui,sans-serif}
button,textarea{font:inherit;color:inherit}
button,a{touch-action:manipulation}
button{border:0;background:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px}
button:hover{background:#eaf2ea}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #4384a2;outline-offset:3px}
a{color:#116758;text-underline-offset:3px}
button:disabled{cursor:default;opacity:.52}
[hidden]{display:none!important}
svg{flex:none;vertical-align:middle}
header{border-bottom:1px solid var(--line);background:#fffffd;position:sticky;top:0;z-index:3}
.bar{max-width:1400px;margin:auto;display:flex;align-items:center;justify-content:space-between;height:77px;padding:0 5%;gap:16px}
.brand{font-weight:700;letter-spacing:-1px;font-size:24px;display:flex;align-items:center;gap:9px}
.brand b{font-weight:500;color:#26846d}
nav{display:flex;align-items:center;gap:6px}
nav button,.soft,.urgent{font-size:14px;font-weight:550;padding:10px 16px;border-radius:24px}
nav button.active{background:var(--soft);color:var(--green)}
.urgent{border:1px solid #eacbc2;color:#9a4936;background:#fff7f3}
.urgent:hover{background:#fbeae3}
main{max-width:972px;margin:auto;padding:0 32px}
.topline{display:flex;align-items:center;justify-content:space-between;margin:16px 0 12px;min-height:34px}
#health{font-size:13px;color:var(--muted);padding:6px 8px;border-radius:8px}
#health:before{content:"";width:8px;height:8px;border-radius:100%;background:#df9a47}
#health.up:before{background:#248461;box-shadow:0 0 0 3px #e2f3e6}
.soft{font-size:13px;padding:8px 11px;color:var(--green)}
.hero{background:#e8f1e5;isolation:isolate;position:relative;overflow:hidden;border-radius:25px;padding:34px 36px;display:flex;min-height:202px;flex-direction:column;justify-content:center}
.art{position:absolute;bottom:0;right:0;height:100%;width:66%;z-index:-1}
.eyebrow{display:flex;align-items:center;gap:7px;font-size:11px;font-weight:700;letter-spacing:1.65px;color:#336655;text-transform:uppercase}
h1,h2{font:normal 44px/1.13 Georgia,'Times New Roman',serif;letter-spacing:-1.55px;margin:10px 0 9px}
.hero p{margin:0;color:#3a6054;max-width:395px;font-size:15px}
h2{font-size:31px;letter-spacing:-.7px}
.sub{font-size:14px;font-weight:600;margin:22px 0 12px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.card{text-align:left;border-radius:16px;background:white;box-shadow:0 2px 3px #173f3a03;border:1px solid var(--line);padding:17px;gap:14px;justify-content:flex-start;transition:background .15s,transform .15s}
.card:hover{background:#f2f8f1;transform:translateY(-2px);border-color:#88afa2}
.badge{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;flex:none}
.card strong{font-size:15px;font-weight:650;display:block}
.card small{font-size:13px;display:block;margin-top:3px;color:var(--muted)}
.arrow{margin-left:auto;color:#668077}
#bottom{padding:23px 0 12px;background:var(--paper)}
.composer{background:#fff;border:1px solid #adc8ba;border-radius:20px;padding:14px 14px 12px 20px;box-shadow:0 6px 20px #1f54440c}
.composer:focus-within{outline:2px solid #34816a;border-color:transparent}
textarea{display:block;resize:none;background:transparent;border:none;outline:none;width:100%;min-height:40px;max-height:110px;font-size:16px;padding:2px 4px 4px 0;line-height:1.5}
textarea::placeholder{color:#6a7d78}
.foot{display:flex;align-items:center;justify-content:space-between;gap:10px}
#count{margin-left:auto;color:#60736f;font-size:12px}
#send{width:42px;height:42px;background:var(--green);color:white;border-radius:14px}
#send:hover{background:#084c3d}
.privacy,.fine{color:var(--muted);display:flex;align-items:center;gap:6px;font-size:12px}
.fine{text-align:center;display:block;margin:12px 0 0}
.fine button{text-decoration:underline;padding:0;color:inherit}
#messages{margin:auto;max-width:805px;padding:2px 0 12px;overflow-wrap:anywhere}
.inchat #bottom{position:sticky;bottom:0;box-shadow:0 -10px 12px var(--paper);padding-top:10px;z-index:2}
.me{margin:14px 0 22px auto;border-radius:20px 20px 4px 20px;background:#dceee4;max-width:82%;width:fit-content;padding:13px 19px;white-space:pre-wrap}
.bot{display:flex;gap:13px;align-items:flex-start;margin-bottom:22px}
.botbody{min-width:0;flex:1}
.who{font-weight:700;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.tag{font-size:12px;background:#e6f1ea;color:#236451;font-weight:550;border-radius:10px;padding:3px 9px}
.answer{font-size:16px;line-height:1.64;margin:9px 0;white-space:pre-wrap}
.alert .tag{color:#92452f;background:#fae5da}
.alert .answer{border-left:3px solid #be735f;padding-left:15px}
.source{display:flex;font-size:13px;align-items:center;gap:8px;margin:8px 0;width:fit-content}
details{margin:10px 0;font-size:13px;color:var(--muted)}
summary{cursor:pointer;width:fit-content;color:var(--green);font-weight:600}
details p{margin:7px 0;overflow-wrap:anywhere}
.trace{border-left:2px solid #bfd6c9;padding-left:12px}
.note{font-size:13px;color:var(--muted);margin:8px 0}
dialog{border:0;border-radius:22px;width:min(540px,93%);padding:26px 28px;color:var(--ink);background:#fff;max-height:85dvh;box-shadow:0 18px 70px #14383224}
dialog::backdrop{background:#16362f63}
dialog .x{float:right;border-radius:50%;width:34px;height:34px;background:#f2f5f2}
dialog p{color:#425d55;line-height:1.65}
dialog h2{margin-top:2px}
dialog details{font-size:15px;border-top:1px solid var(--line);padding-top:12px}
#confirm{background:var(--green);color:#fff;padding:10px 16px;border-radius:12px}
#info{display:none}
@media(max-width:850px){.bar{padding:0 3%}nav button{padding:8px 10px}.hero{padding:26px}h1{font-size:37px}.hero p{max-width:50%}.card{padding:14px;gap:10px}}
@media(max-width:720px){
.bar{height:63px;padding:0 16px;gap:6px}.brand{font-size:20px;gap:5px}.brand svg{width:31px}
nav{display:none}#info{display:flex;margin-left:auto;padding:8px;border-radius:50%}
.urgent{font-size:12px;padding:8px 10px;gap:5px}
main{padding:0 16px}.topline{margin:8px 0}.hero{padding:20px 18px 86px;min-height:183px;border-radius:18px}
.hero p{font-size:13px;max-width:95%}h1{font-size:clamp(25px,7.6vw,34px);letter-spacing:-1px;margin:5px 0}.art{width:100%;height:98px;mask-image:linear-gradient(transparent,#000 30%)}.eyebrow{font-size:10px}
.grid{gap:8px}.card{padding:12px;display:flex;flex-direction:column;align-items:flex-start;gap:0}.badge{height:32px;width:32px;border-radius:10px;margin-bottom:6px}.badge svg{width:19px}.card strong{font-size:14px}.card small{font-size:12px}.arrow{display:none}
.sub{margin:14px 0 8px}#bottom{padding:15px 0 9px}.composer{padding:11px 12px}.privacy{font-size:11px}.fine{font-size:11px;margin-top:8px}
#send{height:38px;width:38px;flex:none}#count{display:none}.foot{gap:4px}.bot{gap:8px}.bot>svg{width:27px}.answer{font-size:15px}.me{max-width:92%}dialog{padding:22px}.who{gap:6px}
}
@media(max-height:790px) and (min-width:721px){.bar{height:64px}.topline{margin:7px 0}.hero{min-height:163px;padding:22px 30px}.sub{margin:14px 0 9px}.card{padding:13px}.grid{gap:10px}#bottom{padding:15px 0 8px}textarea{min-height:31px}.fine{margin-top:8px}}
</style></head>
<body>
<header><div class="bar">
<div class="brand"><span id="logo"></span><span>UniCare <b>AI</b></span></div>
<nav><button class="active" id="chatNav">Chat</button><button id="resources">Resources</button><button id="about">How it works</button></nav>
<button id="info" aria-label="Resources and information"></button>
<button id="urgent" class="urgent">Urgent help</button>
</div></header>
<main>
<div class="topline"><button id="health" title="Check local models again">Checking Ollama…</button><button class="soft" id="new">New chat</button></div>
<section id="welcome">
<div class="hero">
<svg class="art" aria-hidden="true" viewBox="0 0 590 212" preserveAspectRatio="xMaxYMid slice">
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#c9e6dc"/><stop offset=".62" stop-color="#ffdfaa"/><stop offset="1" stop-color="#f6d298"/></linearGradient>
<linearGradient id="fade"><stop stop-color="#e8f1e5"/><stop offset=".27" stop-color="#e8f1e5" stop-opacity=".93"/><stop offset=".58" stop-color="#e8f1e5" stop-opacity="0"/></linearGradient>
<linearGradient id="lake" x2="0" y2="1"><stop stop-color="#a8d3c3"/><stop offset="1" stop-color="#689e94"/></linearGradient>
<g id="pine"><path fill="currentColor" d="M0 0l-6 18 3-1-6 14 4-1-7 16 5-2-8 18h30L7 44l5 2-7-16 4 1-6-14 3 1Z"/><path stroke="currentColor" stroke-width="3" d="M0 57v11"/></g>
</defs>
<path fill="url(#sky)" d="M0 0H590V212H0z"/>
<circle cx="383" cy="81" r="42" fill="#fff3be" opacity=".45"/><circle cx="383" cy="81" r="32" fill="#fff9d7"/>
<g stroke="#fffbe6" stroke-linecap="round" opacity=".75"><path d="M415 61h46m-32-5h12m-182 18h53m-70 5h45m150 2h85" stroke-width="3"/></g>
<path d="M40 125Q181 87 223 101L271 79Q285 73 298 85L349 101L386 96L420 101L513 46L590 83V185H0Z" fill="#a8c8ac"/>
<path d="M0 145L143 72L207 84L240 109L273 95L334 116L398 123L448 96L469 103L536 66L590 85V150H0Z" fill="#77aea0"/>
<path d="M0 112Q113 77 185 98T332 133L397 143H0ZM590 47Q550 64 505 97T374 143H590Z" fill="#528f80"/>
<path fill="url(#lake)" d="M0 141H590V212H0z"/>
<path d="M358 144h53m-69 4h55m-29 4h50m-46 6h25m-44 6h54m-40 6h21m-40 8h60m-41 10h18m-102-33h33m90 16h40m-167 10h28m-46-36h23" stroke="#ffebbf" stroke-linecap="round" stroke-width="2" opacity=".84"/>
<g stroke="#365f58" stroke-width="2" fill="none" stroke-linecap="round"><path d="M301 45q6-1 10 5 2-6 9-8m-38 14q4 0 7 4 1-4 6-5m18-25q4 0 7 4 2-5 7-6"/></g>
<path fill="#387a6a" d="M590 100Q540 105 512 132L443 155L590 162Z"/>
<g color="#387a6a"><use href="#pine" transform="translate(490 117) scale(.45)"/><use href="#pine" transform="translate(506 105) scale(.58)"/><use href="#pine" transform="translate(523 93) scale(.7)"/><use href="#pine" transform="translate(538 82) scale(.9)"/></g>
<path fill="#236455" d="M590 122Q548 152 505 170L425 193L590 215Z"/>
<g color="#236455"><use href="#pine" transform="translate(529 119) scale(.8)"/><use href="#pine" transform="translate(556 72) scale(1.3)"/><use href="#pine" transform="translate(576 42) scale(1.5)"/><use href="#pine" transform="translate(467 156) scale(.48)"/><use href="#pine" transform="translate(486 141) scale(.6)"/></g>
<path fill="#184c46" d="M590 151Q542 187 473 192L389 212H590Z"/>
<g color="#184c46"><use href="#pine" transform="translate(549 104) scale(1.28)"/><use href="#pine" transform="translate(586 73) scale(1.76)"/><use href="#pine" transform="translate(508 145) scale(.82)"/></g>
<path fill="#508a76" d="M0 100Q141 124 269 166L331 185L201 191L0 169Z"/>
<g color="#508a76"><use href="#pine" transform="translate(260 139) scale(.55)"/><use href="#pine" transform="translate(240 111) scale(.86)"/><use href="#pine" transform="translate(224 122) scale(.61)"/></g>
<path fill="#326b5b" d="M0 153Q150 149 231 188L368 212H0Z"/>
<path fill="url(#fade)" d="M0 0H590V212H0z"/>
</svg>
<div class="eyebrow">Student support</div>
<h1>What’s on your mind?</h1>
<p>Ask about your studies, exam stress or settling in at university. We can take it one step at a time.</p>
</div>
<div class="sub">Start with a question</div>
<div class="grid" id="prompts"></div>
</section>
<section id="messages" role="log" aria-live="polite" aria-label="Conversation"></section>
<div id="bottom"><form class="composer" id="ask">
<textarea id="q" rows="1" aria-label="Your question" placeholder="Ask UniCare a question…" maxlength="600" spellcheck="false" autocomplete="off" required></textarea>
<div class="foot"><span class="privacy" id="privacy">Use fictional details only. Leave out names and IDs.</span><span id="count">0 / 600</span><button id="send" type="submit" aria-label="Send message"></button></div>
</form><p class="fine">General guidance only. UniCare can make mistakes. <button id="limits">About this prototype</button></p></div>
</main>
<dialog id="box"><button class="x" id="close" aria-label="Close"></button><section id="panel"></section></dialog>
<script nonce="__NONCE__">
const $=id=>document.getElementById(id);
const paths={
chat:'M21 11.5a9 9 0 0 1-9.5 9A10 10 0 0 1 7 19.4L3 21l1.1-4.4A9 9 0 1 1 21 11.5Z M8 10h8M8 14h5',
book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
info:'M12 3a9 9 0 1 1-.01 0M12 11v5M12 7.6v.3',
heart:'M20 5Q16 1 12 6 8 1 4 5C-1 10 6 16 12 21Q26 10 20 5Z M5 12h4l2-3 2 6 2-3h4',
plus:'M12 4v16M4 12h16',arrow:'M5 19 19 5M6 5h13v13',send:'M12 20V4m-7 7 7-7 7 7',
lock:'M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2M7 10V7a5 5 0 0 1 10 0v3M12 14v3',
x:'M5 5l14 14M19 5 5 19',
calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4m10-4v4M3 10h18M8 15l3 3 5-5',
sun:'M12 7a5 5 0 1 1-.1 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M20 4l-1.5 1.5m-13 13L4 20',
people:'M9 4a4 4 0 1 1-.01 0M2 20v-2a5 5 0 0 1 5-4h4a5 5 0 0 1 5 4v2M16 5q5 3 0 6m2 3q5 1 4 6',
flower:'M12 20C4 18 2 13 2 8q6 0 10 7 4-7 10-7c0 5-2 10-10 12ZM7 9q1-4 5-7 4 3 5 7M12 15v5'};
function icon(name,size=18){
 const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'), p=document.createElementNS(ns,'path');
 for(const [k,v] of Object.entries({width:size,height:size,viewBox:'0 0 24 24',stroke:'currentColor','stroke-width':1.7,fill:'none','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true}))s.setAttribute(k,v);
 p.setAttribute('d',paths[name]);s.append(p);return s;
}
function el(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n}
$('logo').innerHTML='<svg width="37" height="37" viewBox="0 0 40 40" aria-hidden="true"><path fill="#358775" d="M20 2Q35 14 20 26 5 14 20 2Z"/><path fill="#79b498" d="M1 14Q18 15 19 36 2 33 1 14Z"/><path fill="#145c4f" d="M39 14Q21 17 21 36 38 33 39 14Z"/></svg>';
for(const [id,key] of Object.entries({chatNav:'chat',resources:'book',about:'info',info:'info',urgent:'heart',new:'plus',close:'x',send:'send',privacy:'lock'}))$(id).prepend(icon(key,id==='privacy'?15:id==='send'?22:18));
const choices=[
 ['calendar','Study planning','Organise a busy week','#e2f2e7','#247559','I have a report due and an exam in the same week. How can I plan my time?'],
 ['sun','Exam stress','Manage nerves before a test','#ffefd9','#a45c20','I feel nervous before an exam. What can I do to manage exam stress?'],
 ['people','Campus life','Feel more at home at university','#eeebfa','#7161a3','I feel isolated in my new class. How can I make friends?'],
 ['flower','Find support','Talk to an adviser or counsellor','#fbe8e3','#af584a','I want to speak to a counsellor. How can I find counselling at university?']
];
let topic='',busy=false,sequence=0;
const q=$('q'),feed=$('messages'),box=$('box'),panel=$('panel');
function size(){q.style.height='auto';q.style.height=Math.min(110,q.scrollHeight)+'px';$('count').textContent=q.value.length+' / 600'}
function fill(s){q.value=s;size();q.focus();q.setSelectionRange(s.length,s.length);q.scrollIntoView({block:'nearest'})}
for(const [i,title,s,bg,fg,question] of choices){
 const card=el('button','card'),b=el('span','badge'),txt=el('span'),a=el('span','arrow');
 b.style.background=bg;b.style.color=fg;b.append(icon(i,23));txt.append(el('strong','',title),el('small','',s));a.append(icon('arrow',17));card.append(b,txt,a);
 card.onclick=()=>fill(question);$('prompts').append(card);
}
function link(title,url){
 const a=el('a','source',title);
 if(!url.startsWith('https://'))return el('span','note',title);
 a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.prepend(icon('book',15));a.append(icon('arrow',13));return a
}
async function read(path){const res=await fetch(path,{cache:'no-store'});if(!res.ok)throw Error();return await res.json()}
async function statusCheck(){
 try{const d=await read('/health');$('health').textContent=d.state==='Models available'?'Local models available':d.state;$('health').classList.toggle('up',d.state==='Models available')}
 catch{$('health').textContent='Server offline';$('health').classList.remove('up')}
}
$('health').onclick=statusCheck;statusCheck();
function openPanel(title){
 panel.replaceChildren(el('h2','',title));if(!box.open)box.showModal()
}
function para(text){panel.append(el('p','',text))}
function action(label,fn){const a=el('button','soft',label);a.onclick=fn;panel.append(a);return a}
$('close').onclick=()=>box.close();
$('resources').onclick=async()=>{
 openPanel('Student resources');para('These short guides are adapted from OpenStax College Success. Open a topic to read it here. Source links open online.');
 const list=el('div');panel.append(list);
 try{const docs=await read('/resources');for(const d of docs){const entry=el('details');entry.append(el('summary','',d.title));for(const p of d.text.split('\n\n'))entry.append(el('p','',p));entry.append(link(d.source,d.source_url));list.append(entry)}
 list.append(link('Adaptations · CC BY-NC-SA 4.0','https://creativecommons.org/licenses/by-nc-sa/4.0/'))}
 catch{list.append(el('p','','Could not load data/knowledge_base.json. Check the project folder.'))}
};
$('about').onclick=$('limits').onclick=()=>{
 openPanel('How UniCare works');
 para('This student project offers preliminary guidance in English. Use fictional examples only. It cannot diagnose, provide therapy or contact emergency services.');
 para('Safety rules check each message first. For study questions, the app searches local notes using All-MiniLM and an ontology. Gemma 3 uses selected passages to generate a reply. Expand the evidence below a reply to check it.');
 para('The rules can miss risks and the model can make mistakes. University services and appointments must be checked with your institution.');
 para('This app keeps messages in the current tab only. A short follow-up may reuse the last topic. New chat or refreshing clears the view. Local Ollama handles model requests. External source links open only when you choose them.');
 action('View resources',$('resources').onclick);
};
$('info').onclick=()=>{openPanel('Explore UniCare');action('Student resources',$('resources').onclick);action('How it works',$('about').onclick)};
$('urgent').onclick=()=>{
 openPanel('Urgent help in Sri Lanka');
 para('If you are in immediate danger, call an ambulance now or go to the nearest emergency department. Outside Sri Lanka, call your local emergency number.');
 const a=el('a','source','Call 1990 · Suwa Seriya ambulance');a.href='tel:1990';panel.append(a);
 para('If safe, ask someone you trust to stay with you. You can also contact the National Mental Health Helpline for support.');
 const b=el('a','source','Call 1926 · National Mental Health Helpline');b.href='tel:1926?oai_link_source=model_response_hotline';panel.append(b);
 para('This chat cannot send help or make a call for you.');panel.append(link('Suwa Seriya','https://www.1990.lk/faq/'),link('National Institute of Mental Health','https://nimh.health.gov.lk/?oai_link_source=model_response_hotline'))
};
$('chatNav').onclick=()=>q.focus();
function reset(){
 sequence++;topic='';busy=false;feed.replaceChildren();$('welcome').hidden=false;document.body.classList.remove('inchat');q.value='';$('send').disabled=false;size();box.close();window.scrollTo(0,0)
}
$('new').onclick=()=>{
 if(!feed.childElementCount&&!q.value){q.focus();return}
 openPanel('Start a new chat?');para('This clears the messages and topic in this tab.');action('Cancel',()=>box.close());action('Clear and start again',reset).id='confirm'
};
function answer(node,d){
 node.replaceChildren();const who=el('div','who','UniCare AI');who.append(el('span','tag',d.label));node.append(who);
 if(d.used)node.append(el('div','note','Following up on '+d.used));
 if(['urgent_referral','safety_check'].includes(d.status))node.classList.add('alert');
 node.append(el('p','answer',d.text));
 if(d.referrals?.length&&d.status==='generated')node.append(el('p','note','Suggested support · '+d.referrals.join(', ')+' (general category)'));
 for(const s of d.links||[])node.append(link(s.name,s.url));
 if(d.status==='clarify')for(const c of choices){const a=el('button','soft',c[1]);a.onclick=()=>fill(c[5]);node.append(a)}
 if(d.mode){
 const dt=el('details'),body=el('div','trace');dt.append(el('summary','','How this answer was made'),body);
 body.append(el('p','',d.model?'Local Ollama · Gemma 3 (1B) · '+d.mode:'Rule-based response · Gemma was not called.'));
 for(const path of d.paths)body.append(el('p','',path));
 for(const c of d.passages){body.append(el('strong','',c.id+' · cosine similarity '+Number(c.score).toFixed(4)),el('p','',c.text))}
 dt.ontoggle=()=>{if(dt.open)window.scrollTo(0,document.body.scrollHeight)};node.append(dt)
 }
}
q.oninput=size;
q.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy)$('ask').requestSubmit()}};
$('ask').onsubmit=async e=>{
 e.preventDefault();const text=q.value.trim();if(!text||busy)return;
 const id=++sequence;busy=true;$('send').disabled=true;$('welcome').hidden=true;document.body.classList.add('inchat');
 const mine=el('div','me','Checking your message…'),bot=el('div','bot'),node=el('div','botbody','Preparing a reply…');
 bot.append($('logo').firstElementChild.cloneNode(true),node);feed.append(mine,bot);q.value='';size();window.scrollTo(0,document.body.scrollHeight);
 try{
 const res=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json','X-UniCare':'__TOKEN__'},body:JSON.stringify({question:text,topic})});
 if(!res.ok)throw Error();const data=await res.json();if(id!==sequence)return;
 topic=data.topic;mine.textContent=data.hide?'Personal details hidden':text;answer(node,data);
 }catch{if(id!==sequence)return;topic='';mine.textContent='Message not displayed';node.textContent='Could not reach the local app. Check the terminal and refresh the page.'}
 finally{if(id===sequence){busy=false;$('send').disabled=false;window.scrollTo(0,document.body.scrollHeight);if(innerWidth>720)q.focus({preventScroll:true})}}
};
window.addEventListener('pagehide',reset);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    # Do not write chat requests to server logs.
    def log_message(self, *args):
        pass

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def send(self, payload, code=200, html=False):
        raw = (payload if html else json.dumps(payload)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-" +
                         self.nonce + "'; connect-src 'self'; img-src 'self' data:; "
                         "frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (ConnectionError, TimeoutError):
            pass

    def do_GET(self):
        self.nonce = secrets.token_urlsafe(18)
        if not self.valid_host():
            return self.send({}, 403)
        if self.path == "/":
            return self.send(PAGE.replace("__TOKEN__", TOKEN).replace("__NONCE__", self.nonce), html=True)
        if self.path == "/health":
            return self.send({"state": health()})
        if self.path == "/resources":
            try:
                data = json.loads((ROOT / "data" / "knowledge_base.json").read_text(encoding="utf-8-sig"))
                return self.send(data)
            except (ValueError, OSError):
                return self.send({}, 404)
        if self.path == "/favicon.ico":
            return self.send({}, 200)
        return self.send({}, 404)

    def do_POST(self):
        self.nonce = secrets.token_urlsafe(18)
        if (not self.valid_host() or self.path != "/ask" or self.headers.get("X-UniCare") != TOKEN
                or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}"
                or self.headers.get_content_type() != "application/json"):
            return self.send({}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 8192:
                return self.send({}, 413)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                return self.send({}, 400)
            q, last = body.get("question"), body.get("topic", "")
            if not isinstance(q, str) or not isinstance(last, str):
                return self.send({}, 400)
            self.send(chat(q,last))
        except (ValueError, TypeError, KeyError, OSError):
            self.send({}, 400)


def main():
    parser = argparse.ArgumentParser(description="Local UniCare AI student support chat")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        raise SystemExit("Port unavailable. Try python app.py --port 8502") from exc
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"UniCare AI is running at {url}\nKeep this terminal open. Stop with Ctrl+C.", flush=True)
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("UniCare AI stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
