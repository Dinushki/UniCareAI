"""Optional local accounts. Never accepts or stores a transcript or a student number."""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

DB = Path(os.environ.get("CAMPUS_DATA", Path.home()/".unicare_ai"))/"profiles.sqlite3"
LOCK = threading.RLock()
SESSIONS = {}
TRIES = []
LIFETIME = 30*60


class AccountError(ValueError):
    pass


def db():
    DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=5, isolation_level=None)
    c.execute("""CREATE TABLE IF NOT EXISTS profiles (
       uid TEXT PRIMARY KEY, handle TEXT UNIQUE, salt BLOB, digest BLOB,
       avatar TEXT, quiet INTEGER, saved TEXT)""")
    return c


def password_digest(password, salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=2**15,r=8,p=3,maxmem=80*1024*1024,dklen=32)


def authenticate(action, body, current):
    handle = body.get('handle','')
    password = body.get('password','')
    if not isinstance(handle,str) or not re.fullmatch('[a-zA-Z][a-zA-Z0-9_]{2,19}',handle) or re.search(r'\d{5}',handle):
        raise AccountError('Use a fictional alias with 3–20 letters, digits or underscores. Start with a letter. Avoid ID numbers.')
    if not isinstance(password,str) or not 12 <= len(password) <= 128 or password.isspace():
        raise AccountError('Use a unique demo passphrase of 12–128 characters.')
    with LOCK, closing(db()) as c:
        now=time.monotonic()
        TRIES[:]=[t for t in TRIES if now-t<60]
        if len(TRIES)>=8:
            raise AccountError('Too many attempts. Try again in a minute.')
        TRIES.append(now)
        handle=handle.lower()
        found=c.execute('SELECT uid,salt,digest FROM profiles WHERE handle=?',(handle,)).fetchone()
        if action=='create':
            if found:
                raise AccountError('Choose another alias or sign in.')
            uid=secrets.token_hex(16)
            salt=secrets.token_bytes(16)
            c.execute('INSERT INTO profiles VALUES (?,?,?,?,?,?,?)',
                      (uid,handle,salt,password_digest(password,salt),'Fern',0,'[]'))
        else:
            uid,salt,digest=found or ('',secrets.token_bytes(16),bytes(32))
            if not secrets.compare_digest(password_digest(password,salt),digest) or not found:
                raise AccountError('Check the alias and passphrase.')
        TRIES.pop()
        SESSIONS.pop(current,None)
        token=secrets.token_urlsafe(32)
        SESSIONS[token]=(uid,now)
        return token,profile(token)


def profile(token, action='read', body=None, valid=()):
    with LOCK:
        now=time.monotonic()
        for k,(_,at) in list(SESSIONS.items()):
            if now-at>=LIFETIME:
                del SESSIONS[k]
        if action=='logout':
            SESSIONS.pop(token,None)
            return None
        if token not in SESSIONS:
            if action=='read':
                return None
            raise AccountError('Sign in again to change this profile.')
        uid,_=SESSIONS[token]
        SESSIONS[token]=(uid,now)
        with closing(db()) as c:
            row=c.execute('SELECT handle,avatar,quiet,saved,salt,digest FROM profiles WHERE uid=?',(uid,)).fetchone()
            if not row:
                SESSIONS.pop(token,None)
                return None
            handle,avatar,quiet,saved,salt,digest=row
            saved=json.loads(saved)
            if action=='delete':
                TRIES[:]=[t for t in TRIES if now-t<60]
                if len(TRIES)>=8:raise AccountError('Try again in one minute.')
                TRIES.append(now)
                pw=body.get('password')
                if not isinstance(pw,str) or not 12<=len(pw)<=128 or not secrets.compare_digest(password_digest(pw,salt),digest):
                    raise AccountError('Confirm your passphrase to delete this profile.')
                c.execute('DELETE FROM profiles WHERE uid=?',(uid,))
                for k,(u,_) in list(SESSIONS.items()):
                    if u==uid:del SESSIONS[k]
                return None
            if action=='update':
                avatar,quiet=body.get('avatar'),body.get('quiet')
                if avatar not in ('Fern','Dawn','Lake','Lilac') or not isinstance(quiet,bool):
                    raise AccountError('Choose a valid avatar and motion setting.')
                c.execute('UPDATE profiles SET avatar=?,quiet=? WHERE uid=?',(avatar,quiet,uid))
            if action=='bookmark':
                key=body.get('guide')
                if not isinstance(key,str) or key not in valid:raise AccountError('Guide unavailable.')
                if key in saved:saved.remove(key)
                else:saved.append(key)
                c.execute('UPDATE profiles SET saved=? WHERE uid=?',(json.dumps(saved),uid))
            return dict(handle=handle,avatar=avatar,quiet=bool(quiet),saved=saved)
