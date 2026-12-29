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

from http.cookies import SimpleCookie
import sqlite3
from src import accounts, campus, offline, prepare_kb, safety_layer as safety

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(24)
GENERATION = threading.Lock()
TOPICS = {
    "FinancialSupport": "finding financial assistance",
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
            try:
                r = offline.browse(effective,CHUNKS)
            except (OSError,ValueError,RuntimeError,KeyError):
                r = safety.reply("offline","Please open Student guides or check the local project files.")
        finally:
            GENERATION.release()
    status = r["status"]
    route = r["route"]
    topic = next((x for x in route["concerns"] if x in TOPICS), "")
    if status in ("urgent_referral", "safety_check"):
        topic = "safety"
    if status not in ("generated","guide") and topic != "safety":
        topic = ""
    links = {}
    for c in r["context"]:
        if c["source_url"].startswith("https://"):
            links[c["source_url"]] = c["source"]
    for item in r.get("source_links", []):
        if item in SAFE_SOURCES:
            links[item] = SAFE_SOURCES[item]
    if links:
        links = {re.sub(r"^\[[^\]]+\]\(([^)]+)\)$",r"\1",url): name for url,name in links.items()}
    passages = [{"id":c["chunk_id"], "score":round(c["score"],4) if "score" in c else None, "text":c["text"]}
                for c in r["context"]]
    return {"status":status, "label":LABELS.get(status,"Student support"), "text":plain(r["answer"]),
            "presentation":r.get("presentation","Gemma" if status=="generated" else r["mode"]),
            "replacement_reason":r.get("replacement_reason",""),"topic":topic, "used":applied, "mode":r["mode"], "model":r["model_called"],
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



WEB = ROOT / "web"
PAGE = (WEB/"index.html").read_text(encoding="utf8")
GUIDES = json.loads(prepare_kb.SOURCE.read_text(encoding="utf-8-sig"))
CHUNKS = prepare_kb.prepare(GUIDES)
ALL = GUIDES + campus.CARDS
SAFE_SOURCES[campus.CARDS[0]['source_url']]=campus.CARDS[0]['source']
LABELS.update(guide="Offline guides",institutional="KDU information",research="Coursework enquiry")



class Handler(BaseHTTPRequestHandler):
    # Do not write chat requests to server logs.
    def log_message(self, *args):
        pass

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def send(self, payload, code=200, html=False, mime=None, cookie=None):
        raw = payload if mime else (payload if html else json.dumps(payload)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime or ("text/html" if html else "application/json") + "; charset=utf-8")
        if cookie is not None:
            self.send_header("Set-Cookie","unicare="+cookie+"; Path=/; SameSite=Strict; HttpOnly"+("" if cookie else "; Max-Age=0"))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'self'; script-src 'nonce-" +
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
        if self.path in ("/app.css","/app.js","/lake.png"):
            mime={"/app.js":"text/javascript","/app.css":"text/css","/lake.png":"image/png"}[self.path]
            return self.send((WEB/self.path[1:]).read_bytes(),mime=mime)
        if self.path == "/urgent":
            return self.send({"text":plain(safety.URGENT+safety.SUPPORT),
                              "links":[{"url":re.sub(r"^\[[^\]]+\]\(([^)]+)\)$",r"\1",u),"name":SAFE_SOURCES[u]} for u in safety.URGENT_SOURCES]})
        if self.path == "/resources":
            return self.send(ALL)
        if self.path == "/favicon.ico":
            return self.send({}, 200)
        return self.send({}, 404)

    def do_POST(self):
        self.nonce = secrets.token_urlsafe(18)
        if (not self.valid_host() or self.path not in ("/ask","/account") or self.headers.get("X-UniCare") != TOKEN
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
            if self.path == "/account":
                cookies=SimpleCookie(self.headers.get("Cookie",""))
                token=cookies["unicare"].value if "unicare" in cookies else ""
                action=body.get("action")
                if action in ("create","login"):
                    token,user=accounts.authenticate(action,body,token)
                    return self.send({"user":user},cookie=token)
                if action not in ("read","logout","delete","update","bookmark"):
                    return self.send({},400)
                if action!="read":
                    user=accounts.profile(token)
                    if not user or user["handle"]!=body.get("owner"):
                        return self.send({"error":"Profile changed or expired. Refresh the page."},409)
                user=accounts.profile(token,action,body,[g['id'] for g in ALL])
                return self.send({"user":user},cookie="" if action in ("delete","logout") else None)
            q, last = body.get("question"), body.get("topic", "")
            if not isinstance(q, str) or not isinstance(last, str):
                return self.send({}, 400)
            self.send(chat(q,last))
        except accounts.AccountError as exc:
            self.send({"error":str(exc)},400)
        except sqlite3.Error:
            self.send({"error":"Local profile storage unavailable."},503)
        except (ValueError, TypeError, KeyError, OSError):
            self.send({}, 400)


def main():
    parser = argparse.ArgumentParser(description="Local UniCare AI student support chat")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not prepare_kb.OUTPUT.is_file() or json.loads(prepare_kb.OUTPUT.read_text(encoding="utf8"))!=CHUNKS:
        prepare_kb.OUTPUT.parent.mkdir(exist_ok=True)
        prepare_kb.OUTPUT.write_text(json.dumps(CHUNKS,ensure_ascii=False),encoding="utf8")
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
