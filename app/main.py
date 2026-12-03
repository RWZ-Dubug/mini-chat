from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from redis import RedisError
from .db import Base, engine, get_db
from .models import User, Conversation, Message, now
from .schemas import NameInput, TitleInput, SendInput, UserOut, ConversationOut, MessageOut, StatsOut, ChatOut, HealthOut
from .config import settings
from . import cache, llm

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(title='Mini Chat', version='1.0.0', lifespan=lifespan)

@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={'detail': '数据库暂不可用，请重试'})

def user(db, uid):
    obj = db.get(User, uid)
    if obj is None: raise HTTPException(404, '用户不存在')
    return obj

def conversation(db, uid, cid, lock=False):
    user(db, uid)
    stmt = select(Conversation).where(Conversation.id == cid, Conversation.user_id == uid)
    if lock: stmt = stmt.with_for_update()
    obj = db.scalar(stmt)
    if obj is None: raise HTTPException(404, '对话不存在')
    return obj

def save_user(db):
    try: db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, '用户名已存在')

@app.get('/', include_in_schema=False)
def home(): return FileResponse(Path(__file__).parent / 'static/index.html')

@app.get('/health', response_model=HealthOut)
def health(db: Session = Depends(get_db)):
    db.execute(text('SELECT 1'))
    try: cache.client.ping(); redis_status = 'ok'
    except RedisError: redis_status = 'unavailable'
    return dict(database='ok', redis=redis_status, llm_configured=bool(settings.llm_api_key and settings.llm_model))

@app.post('/api/users', response_model=UserOut, status_code=201)
def create_user(body: NameInput, db: Session = Depends(get_db)):
    obj = User(name=body.name); db.add(obj); save_user(db); return obj

@app.get('/api/users', response_model=list[UserOut])
def users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()

@app.get('/api/users/{uid}', response_model=UserOut)
def get_user(uid: int, db: Session = Depends(get_db)): return user(db, uid)

@app.patch('/api/users/{uid}', response_model=UserOut)
def edit_user(uid: int, body: NameInput, db: Session = Depends(get_db)):
    obj = user(db, uid); obj.name = body.name; save_user(db); return obj

@app.delete('/api/users/{uid}', status_code=204)
def delete_user(uid: int, db: Session = Depends(get_db)):
    db.delete(user(db, uid)); db.commit(); cache.invalidate(uid)

@app.post('/api/users/{uid}/conversations', response_model=ConversationOut, status_code=201)
def create_conversation(uid: int, body: TitleInput, db: Session = Depends(get_db)):
    user(db, uid)
    obj = Conversation(user_id=uid, title=body.title); db.add(obj); db.commit(); cache.invalidate(uid); return obj

@app.get('/api/users/{uid}/conversations', response_model=list[ConversationOut])
def conversations(uid: int, db: Session = Depends(get_db)):
    user(db, uid)
    return db.scalars(select(Conversation).where(Conversation.user_id == uid).order_by(Conversation.updated_at.desc(), Conversation.id.desc())).all()

@app.get('/api/users/{uid}/conversations/{cid}', response_model=ConversationOut)
def get_conversation(uid: int, cid: int, db: Session = Depends(get_db)): return conversation(db, uid, cid)

@app.patch('/api/users/{uid}/conversations/{cid}', response_model=ConversationOut)
def edit_conversation(uid: int, cid: int, body: TitleInput, db: Session = Depends(get_db)):
    obj = conversation(db, uid, cid, True); obj.title = body.title; obj.updated_at = now(); db.commit(); return obj

@app.delete('/api/users/{uid}/conversations/{cid}', status_code=204)
def delete_conversation(uid: int, cid: int, db: Session = Depends(get_db)):
    db.delete(conversation(db, uid, cid, True)); db.commit(); cache.invalidate(uid)

@app.get('/api/users/{uid}/conversations/{cid}/messages', response_model=list[MessageOut])
def messages(uid: int, cid: int, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    conversation(db, uid, cid)
    return db.scalars(select(Message).where(Message.conversation_id == cid).order_by(Message.id).offset(offset).limit(limit)).all()

@app.post('/api/users/{uid}/conversations/{cid}/messages', response_model=ChatOut, status_code=201)
def send(uid: int, cid: int, body: SendInput, db: Session = Depends(get_db)):
    # 同一对话串行：持有行锁直到 LLM 成功并提交完整一轮，失败自动回滚。
    obj = conversation(db, uid, cid, True)
    history = list(reversed(db.scalars(select(Message).where(Message.conversation_id == cid).order_by(Message.id.desc()).limit(10)).all()))
    answer = llm.reply(llm.context(history, body.content))
    first = Message(conversation_id=cid, role='user', content=body.content)
    second = Message(conversation_id=cid, role='assistant', content=answer)
    db.add(first); db.flush(); db.add(second); obj.updated_at = now()
    db.commit(); cache.invalidate(uid)
    return {'messages': [first, second]}

@app.get('/api/users/{uid}/stats', response_model=StatsOut)
def stats(uid: int, db: Session = Depends(get_db)):
    user(db, uid)
    hit = cache.read(uid)
    if hit is not None: return dict(**hit, cache='hit')
    result = dict(conversations=db.scalar(select(func.count()).select_from(Conversation).where(Conversation.user_id == uid)),
                  messages=db.scalar(select(func.count()).select_from(Message).join(Conversation).where(Conversation.user_id == uid)))
    cache.write(uid, result)
    return dict(**result, cache='miss')
