import sqlite3, time, re, uuid
from pathlib import Path
from contextlib import contextmanager
from coach import respond
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
ROOT=Path(__file__).resolve().parent
app=FastAPI(title='Procrastination Breaker AI')
@contextmanager
def db():
    c=sqlite3.connect(ROOT/'chat.db'); c.row_factory=sqlite3.Row
    try:
        with c: yield c
    finally: c.close()
with db() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS sessions(session_id TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS messages(message_id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, latency_ms INTEGER, tokens_used INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS feedback(message_id INTEGER PRIMARY KEY,rating INTEGER); CREATE TABLE IF NOT EXISTS test_results(test_id INTEGER PRIMARY KEY,query TEXT,expected TEXT,actual TEXT,correct INTEGER,latency_ms INTEGER);''')
class Chat(BaseModel):
    session_id: uuid.UUID
    message: str=Field(max_length=2000)
class Feedback(BaseModel):
    session_id: uuid.UUID
    message_id: int
    rating: int
@app.get('/api/health')
def health(): return {'status':'ok'}
@app.post('/api/chat')
def chat(body:Chat):
    msg=body.message.strip(); sid=str(body.session_id)
    if not msg: raise HTTPException(400,'Enter a message.')
    if re.search(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|\b(?:\+?91[- ]?)?[6-9]\d{9}\b|\b\d[A-Za-z]{2}\d{2}[A-Za-z]{2}\d{3}\b|\bsk-[\w-]+',msg): raise HTTPException(400,'Remove personal information or secrets before sending.')
    with db() as c:
        history=[dict(r) for r in c.execute('SELECT role,content FROM messages WHERE session_id=? ORDER BY message_id DESC LIMIT 12',(sid,))][::-1]
    start=time.perf_counter()
    reply = respond(msg, history)
    latency = round((time.perf_counter() - start) * 1000)
    tokens = 0
    with db() as c:
        c.execute('INSERT OR IGNORE INTO sessions(session_id) VALUES(?)',(sid,))
        c.execute('INSERT INTO messages(session_id,role,content) VALUES(?,?,?)',(sid,'user',msg))
        mid=c.execute('INSERT INTO messages(session_id,role,content,latency_ms,tokens_used) VALUES(?,?,?,?,?)',(sid,'assistant',reply,latency,tokens)).lastrowid
    return dict(reply=reply,latency_ms=latency,tokens_used=tokens,message_id=mid)
@app.get('/api/history/{session_id}')
def history(session_id:uuid.UUID):
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM messages WHERE session_id=? ORDER BY message_id',(str(session_id),))]
@app.post('/api/reset/{session_id}')
def reset(session_id:uuid.UUID):
    with db() as c:
        c.execute('DELETE FROM feedback WHERE message_id IN (SELECT message_id FROM messages WHERE session_id=?)',(str(session_id),)); c.execute('DELETE FROM messages WHERE session_id=?',(str(session_id),)); c.execute('DELETE FROM sessions WHERE session_id=?',(str(session_id),))
    return {'status':'reset'}
@app.post('/api/feedback')
def feedback(body:Feedback):
    if body.rating not in (-1,1): raise HTTPException(400,'Invalid rating')
    with db() as c:
        if not c.execute('SELECT 1 FROM messages WHERE message_id=? AND session_id=? AND role=\'assistant\'',(body.message_id,str(body.session_id))).fetchone(): raise HTTPException(404,'Message not found')
        c.execute('INSERT OR REPLACE INTO feedback VALUES(?,?)',(body.message_id,body.rating))
    return {'status':'saved'}
if (ROOT.parent/'frontend/dist').exists(): app.mount('/',StaticFiles(directory=ROOT.parent/'frontend/dist',html=True),name='frontend')
