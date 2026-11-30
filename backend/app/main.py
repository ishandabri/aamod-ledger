from datetime import date, datetime, timedelta, timezone
from enum import Enum
import hashlib, os, secrets
from zoneinfo import ZoneInfo
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, Date, DateTime, Enum as SAEnum, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

DATABASE_URL=os.environ.get('DATABASE_URL','sqlite:///./aamod.db')
engine=create_engine(DATABASE_URL,connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
pwd=CryptContext(schemes=['argon2'],deprecated='auto'); SESSION_COOKIE='aamod_session'; CSRF_COOKIE='aamod_csrf'
class Base(DeclarativeBase): pass
class Category(str,Enum): deposit='deposit'; expense='expense'; withdraw='withdraw'
class Role(str,Enum): admin='admin'; member='member'
class User(Base):
    __tablename__='users'; id:Mapped[int]=mapped_column(primary_key=True); username:Mapped[str]=mapped_column(String(64),unique=True,index=True); password_hash:Mapped[str]=mapped_column(String(255)); role:Mapped[Role]=mapped_column(SAEnum(Role)); active:Mapped[bool]=mapped_column(Boolean,default=True); force_password_change:Mapped[bool]=mapped_column(Boolean,default=False); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class SessionToken(Base):
    __tablename__='sessions'; id:Mapped[int]=mapped_column(primary_key=True); token_hash:Mapped[str]=mapped_column(String(128),unique=True,index=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id')); expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True)); revoked_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); user:Mapped[User]=relationship()
class LedgerEntry(Base):
    __tablename__='ledger_entries'; id:Mapped[int]=mapped_column(primary_key=True); effective_date:Mapped[date]=mapped_column(Date,index=True); category:Mapped[Category]=mapped_column(SAEnum(Category)); description:Mapped[str]=mapped_column(String(200)); amount:Mapped[int]=mapped_column(Integer); created_by:Mapped[int]=mapped_column(ForeignKey('users.id')); updated_by:Mapped[int]=mapped_column(ForeignKey('users.id')); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); revision:Mapped[int]=mapped_column(Integer,default=1); creator:Mapped[User]=relationship(foreign_keys=[created_by]); editor:Mapped[User]=relationship(foreign_keys=[updated_by])
class OpeningBalance(Base):
    __tablename__='opening_balances'; id:Mapped[int]=mapped_column(primary_key=True); amount:Mapped[int]=mapped_column(Integer,default=0); revision:Mapped[int]=mapped_column(Integer,default=1); updated_by:Mapped[int|None]=mapped_column(ForeignKey('users.id')); updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); editor:Mapped[User|None]=relationship()
class AuditEvent(Base):
    __tablename__='ledger_audits'; __table_args__=(UniqueConstraint('entry_id','revision',name='uq_ledger_audit_revision'),); id:Mapped[int]=mapped_column(primary_key=True); entry_id:Mapped[int]=mapped_column(ForeignKey('ledger_entries.id'),index=True); actor_id:Mapped[int]=mapped_column(ForeignKey('users.id')); event_type:Mapped[str]=mapped_column(String(16)); revision:Mapped[int]=mapped_column(Integer); before:Mapped[dict|None]=mapped_column(JSON); after:Mapped[dict]=mapped_column(JSON); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); actor:Mapped[User]=relationship()
class PushSubscription(Base):
    __tablename__='push_subscriptions'; id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True); endpoint:Mapped[str]=mapped_column(Text,unique=True); subscription:Mapped[dict]=mapped_column(JSON); active:Mapped[bool]=mapped_column(Boolean,default=True)
class NotificationOutbox(Base):
    __tablename__='notification_outbox'; id:Mapped[int]=mapped_column(primary_key=True); recipient_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True); event_type:Mapped[str]=mapped_column(String(16)); payload:Mapped[dict]=mapped_column(JSON); attempts:Mapped[int]=mapped_column(Integer,default=0); delivered_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); failed_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class OpeningBalanceAudit(Base):
    __tablename__='opening_balance_audits'; id:Mapped[int]=mapped_column(primary_key=True); opening_balance_id:Mapped[int]=mapped_column(ForeignKey('opening_balances.id'),index=True); actor_id:Mapped[int|None]=mapped_column(ForeignKey('users.id')); event_type:Mapped[str]=mapped_column(String(16)); revision:Mapped[int]=mapped_column(Integer); before:Mapped[dict|None]=mapped_column(JSON); after:Mapped[dict]=mapped_column(JSON); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); actor:Mapped[User|None]=relationship()
app=FastAPI(title='Aamod Ledger API'); app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://localhost:8080'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
@app.on_event('startup')
def seed_admin():
    username=os.environ.get('ADMIN_USERNAME','ishan'); initial=os.environ.get('ADMIN_INITIAL_PASSWORD')
    with SessionLocal() as s:
        if initial and not s.scalar(select(User).where(User.username==username)):
            s.add(User(username=username,password_hash=pwd.hash(initial),role=Role.admin,force_password_change=True)); s.commit()
        if not s.get(OpeningBalance,1):
            s.add(OpeningBalance(id=1,amount=0,revision=1)); s.flush(); s.add(OpeningBalanceAudit(opening_balance_id=1,actor_id=None,event_type='created',revision=1,before=None,after={'amount':0})); s.commit()
class UserOut(BaseModel): model_config=ConfigDict(from_attributes=True); id:int; username:str; role:Role; active:bool; force_password_change:bool
class LoginIn(BaseModel): username:str; password:str
class PasswordChange(BaseModel): current_password:str; new_password:str=Field(min_length=8); confirm_password:str
class UserCreate(BaseModel): username:str=Field(min_length=3,max_length=64); temporary_password:str=Field(min_length=8); role:Role=Role.member
class AdminPasswordReset(BaseModel): new_password:str=Field(min_length=8); confirm_password:str
class EntryIn(BaseModel): effective_date:date; category:Category; description:str=Field(min_length=1,max_length=200); amount:int=Field(gt=0); revision:int|None=None
class OpeningBalanceIn(BaseModel): amount:int=Field(ge=0)
class PushIn(BaseModel): endpoint:str; keys:dict
class PushConfig(BaseModel): public_key:str
def db():
    with SessionLocal() as s: yield s
def current_user(request:Request,s:Session=Depends(db)):
    raw=request.cookies.get(SESSION_COOKIE)
    if not raw: raise HTTPException(401,'Sign in required')
    t=s.scalar(select(SessionToken).where(SessionToken.token_hash==hashlib.sha256(raw.encode()).hexdigest(),SessionToken.revoked_at.is_(None)))
    if not t or t.expires_at<datetime.now(timezone.utc): raise HTTPException(401,'Session expired')
    if not t.user.active: raise HTTPException(403,'Account disabled')
    if t.user.force_password_change and request.url.path not in {'/api/auth/me','/api/auth/password','/api/auth/logout'}: raise HTTPException(403,'Password change required')
    return t.user
def csrf(request:Request):
    cookie=request.cookies.get(CSRF_COOKIE); header=request.headers.get('X-CSRF-Token')
    if request.method in {'POST','PUT','PATCH','DELETE'} and (not cookie or not header or not secrets.compare_digest(cookie,header)): raise HTTPException(403,'CSRF validation failed')
def admin(u=Depends(current_user)):
    if u.role!=Role.admin: raise HTTPException(403,'Admin access required')
    return u
def snapshot(e): return {'effective_date':e.effective_date.isoformat(),'category':e.category.value,'description':e.description,'amount':e.amount}
def entries(s): return list(s.scalars(select(LedgerEntry).order_by(LedgerEntry.effective_date,LedgerEntry.created_at,LedgerEntry.id)))
def opening_balance(s): return s.get(OpeningBalance,1) or OpeningBalance(id=1,amount=0,revision=1)
def enrich(rows,opening=0):
    balance=opening; out=[{'id':0,'effective_date':date.min,'category':'opening','description':'Opening balance','amount':opening,'revision':1,'created_at':None,'updated_at':None,'debit':0,'credit':opening,'balance':opening,'edited':True}]
    for e in rows:
        credit=e.amount if e.category is Category.deposit else 0; debit=0 if e.category is Category.deposit else e.amount; balance+=credit-debit
        out.append({'id':e.id,'effective_date':e.effective_date,'category':e.category,'description':e.description,'amount':e.amount,'revision':e.revision,'created_at':e.created_at,'updated_at':e.updated_at,'debit':debit,'credit':credit,'balance':balance,'edited':e.revision>1})
    return out
def enqueue_notifications(s:Session,actor:User,category:Category,description:str,action:str):
    label='Withdrawal' if category is Category.withdraw else category.value.title(); payload={'title':f'{label} {action}','body':f'{actor.username} {action} {description}.' + (' View history for details.' if action=='updated' else '')}
    for recipient in s.scalars(select(User).where(User.active.is_(True),User.id!=actor.id)):
        s.add(NotificationOutbox(recipient_id=recipient.id,event_type=action,payload=payload))
@app.get('/api/health')
def health(): return {'ok':True}
@app.post('/api/auth/login',response_model=UserOut)
def login(data:LoginIn,response:Response,s:Session=Depends(db)):
    u=s.scalar(select(User).where(User.username==data.username))
    if not u or not u.active or not pwd.verify(data.password,u.password_hash): raise HTTPException(401,'Invalid username or password')
    raw=secrets.token_urlsafe(48); csrf_token=secrets.token_urlsafe(32); s.add(SessionToken(token_hash=hashlib.sha256(raw.encode()).hexdigest(),user_id=u.id,expires_at=datetime.now(timezone.utc)+timedelta(days=30))); s.commit(); secure=os.environ.get('COOKIE_SECURE','true').lower()=='true'; response.set_cookie(SESSION_COOKIE,raw,httponly=True,secure=secure,samesite='lax',max_age=2592000); response.set_cookie(CSRF_COOKIE,csrf_token,httponly=False,secure=secure,samesite='lax',max_age=2592000); return u
@app.post('/api/auth/logout')
def logout(request:Request,response:Response,s:Session=Depends(db),_:None=Depends(csrf)):
    raw=request.cookies.get(SESSION_COOKIE)
    if raw:
        t=s.scalar(select(SessionToken).where(SessionToken.token_hash==hashlib.sha256(raw.encode()).hexdigest()))
        if t: t.revoked_at=datetime.now(timezone.utc); s.commit()
    response.delete_cookie(SESSION_COOKIE); return {'ok':True}
@app.get('/api/auth/me',response_model=UserOut)
def me(u=Depends(current_user)): return u
@app.post('/api/auth/password')
def change_password(data:PasswordChange,request:Request,u=Depends(current_user),s:Session=Depends(db),_:None=Depends(csrf)):
    if not pwd.verify(data.current_password,u.password_hash): raise HTTPException(400,'Current password is incorrect')
    if data.new_password!=data.confirm_password: raise HTTPException(400,'Passwords do not match')
    u.password_hash=pwd.hash(data.new_password); u.force_password_change=False
    current_hash=hashlib.sha256(request.cookies.get(SESSION_COOKIE,'').encode()).hexdigest()
    for t in s.scalars(select(SessionToken).where(SessionToken.user_id==u.id,SessionToken.token_hash!=current_hash)): t.revoked_at=datetime.now(timezone.utc)
    s.commit(); return {'ok':True}
@app.get('/api/users',response_model=list[UserOut])
def users(_:object=Depends(admin),s:Session=Depends(db)): return list(s.scalars(select(User).order_by(User.username)))
@app.get('/api/push/config',response_model=PushConfig)
def push_config(_:object=Depends(current_user)):
    return {'public_key':os.environ.get('VAPID_PUBLIC_KEY','')}
@app.post('/api/users/{user_id}/reset-password',response_model=UserOut)
def reset_password(user_id:int, data:AdminPasswordReset, _:object=Depends(admin), s:Session=Depends(db), __:None=Depends(csrf)):
    u=s.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    if data.new_password!=data.confirm_password: raise HTTPException(400,'Passwords do not match')
    u.password_hash=pwd.hash(data.new_password); u.force_password_change=True; s.commit(); s.refresh(u); return u
@app.post('/api/users/{user_id}/toggle-active',response_model=UserOut)
def toggle_active(user_id:int, _:object=Depends(admin), s:Session=Depends(db), __:None=Depends(csrf)):
    u=s.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    if u.role is Role.admin and u.active and len(s.scalars(select(User).where(User.role==Role.admin,User.active.is_(True))).all())<=1: raise HTTPException(400,'Cannot deactivate the last active admin')
    u.active=not u.active; s.commit(); s.refresh(u); return u
@app.post('/api/users',response_model=UserOut)
def create_user(data:UserCreate, _:object=Depends(admin),s:Session=Depends(db),__:None=Depends(csrf)):
    if s.scalar(select(User).where(User.username==data.username)): raise HTTPException(409,'Username already exists')
    u=User(username=data.username,password_hash=pwd.hash(data.temporary_password),role=data.role,force_password_change=True); s.add(u); s.commit(); s.refresh(u); return u
@app.get('/api/ledger')
def ledger(q:str|None=None,category:Category|None=None,from_date:date|None=None,to_date:date|None=None,_:object=Depends(current_user),s:Session=Depends(db)):
    rows=enrich(entries(s),opening_balance(s).amount); opening=rows[0]; filtered=[e for e in rows[1:] if (not q or q.lower() in e['description'].lower()) and (not category or e['category']==category) and (not from_date or e['effective_date']>=from_date) and (not to_date or e['effective_date']<=to_date)]; return [opening]+filtered
@app.put('/api/ledger/opening-balance')
def update_opening_balance(data:OpeningBalanceIn,u=Depends(admin),s:Session=Depends(db),_:None=Depends(csrf)):
    ob=opening_balance(s); before={'amount':ob.amount}; ob.amount=data.amount; ob.revision+=1; ob.updated_by=u.id; ob.updated_at=datetime.now(timezone.utc); s.add(OpeningBalanceAudit(opening_balance_id=ob.id,actor_id=u.id,event_type='edited',revision=ob.revision,before=before,after={'amount':ob.amount})); s.commit(); return {'amount':ob.amount,'revision':ob.revision}
@app.get('/api/ledger/opening-balance/history')
def opening_balance_history(_:object=Depends(current_user),s:Session=Depends(db)):
    rows=s.scalars(select(OpeningBalanceAudit).where(OpeningBalanceAudit.opening_balance_id==1).order_by(OpeningBalanceAudit.revision.desc())).all(); return [{'revision':x.revision,'event_type':x.event_type,'actor':x.actor.username if x.actor else 'System','created_at':x.created_at,'before':x.before,'after':x.after} for x in rows]
@app.post('/api/ledger')
def add_entry(data:EntryIn,u=Depends(current_user),s:Session=Depends(db),_:None=Depends(csrf)):
    e=LedgerEntry(**data.model_dump(exclude={'revision'}),created_by=u.id,updated_by=u.id); s.add(e); s.flush(); s.add(AuditEvent(entry_id=e.id,actor_id=u.id,event_type='created',revision=1,before=None,after=snapshot(e))); enqueue_notifications(s,u,e.category,e.description,'added'); s.commit(); s.refresh(e); return enrich([e],opening_balance(s).amount)[1]
@app.put('/api/ledger/{entry_id}')
def edit_entry(entry_id:int,data:EntryIn,u=Depends(current_user),s:Session=Depends(db),_:None=Depends(csrf)):
    e=s.scalar(select(LedgerEntry).where(LedgerEntry.id==entry_id).with_for_update())
    if not e: raise HTTPException(404,'Entry not found')
    if data.revision is None: raise HTTPException(400,'Revision is required')
    if data.revision != e.revision: raise HTTPException(409,'Entry changed since it was loaded; refresh and try again')
    before=snapshot(e); e.effective_date=data.effective_date; e.category=data.category; e.description=data.description; e.amount=data.amount; e.updated_by=u.id; e.updated_at=datetime.now(timezone.utc); e.revision+=1; s.add(AuditEvent(entry_id=e.id,actor_id=u.id,event_type='edited',revision=e.revision,before=before,after=snapshot(e))); enqueue_notifications(s,u,e.category,e.description,'updated'); s.commit(); s.refresh(e); return enrich([e],opening_balance(s).amount)[1]
@app.get('/api/ledger/{entry_id}/history')
def history(entry_id:int,_:object=Depends(current_user),s:Session=Depends(db)):
    rows=s.scalars(select(AuditEvent).where(AuditEvent.entry_id==entry_id).order_by(AuditEvent.revision.desc())).all(); return [{'revision':x.revision,'event_type':x.event_type,'actor':x.actor.username,'created_at':x.created_at,'before':x.before,'after':x.after} for x in rows]
@app.get('/api/dashboard')
def dashboard(_:object=Depends(current_user),s:Session=Depends(db)):
    rows=enrich(entries(s),opening_balance(s).amount); now=datetime.now(ZoneInfo('Asia/Kolkata')).date(); months=[]
    for offset in range(5,-1,-1):
        index=now.year*12+now.month-1-offset; year,month=divmod(index,12); month+=1
        months.append({'label':date(year,month,1).strftime('%b'),'total':sum(x['debit'] for x in rows if x['effective_date'].year==year and x['effective_date'].month==month)})
    return {'balance':rows[-1]['balance'] if rows else 0,'deposits':sum(x['credit'] for x in rows if x['category'] is Category.deposit),'expenses':sum(x['debit'] for x in rows if x['category'] is Category.expense),'withdrawals':sum(x['debit'] for x in rows if x['category'] is Category.withdraw),'months':months,'recent':rows[-5:][::-1]}
@app.post('/api/push/subscribe')
def subscribe(data:PushIn,u=Depends(current_user),s:Session=Depends(db),_:None=Depends(csrf)):
    existing=s.scalar(select(PushSubscription).where(PushSubscription.endpoint==data.endpoint)); existing.user_id=u.id if existing else None
    if existing: existing.subscription={'endpoint':data.endpoint,'keys':data.keys}; existing.active=True
    else: s.add(PushSubscription(user_id=u.id,endpoint=data.endpoint,subscription={'endpoint':data.endpoint,'keys':data.keys}))
    s.commit(); return {'ok':True}
