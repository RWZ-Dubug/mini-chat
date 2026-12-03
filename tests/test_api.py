import uuid
import time
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from redis import RedisError
from app.main import app
from app import llm, cache

@pytest.fixture
def env(monkeypatch):
    with TestClient(app) as client:
        ids=[]
        def user():
            r=client.post('/api/users',json={'name':'test-'+uuid.uuid4().hex})
            assert r.status_code==201
            ids.append(r.json()['id']); return '/api/users/'+str(ids[-1])
        yield client,user
        for uid in ids: client.delete('/api/users/'+str(uid))

def create(c,u):
    r=c.post(u+'/conversations',json={'title':'测试'})
    assert r.status_code==201
    return u+'/conversations/'+str(r.json()['id'])

def test_user_crud_duplicate(env):
    c,new=env;u=new(); name=c.get(u).json()['name']
    assert c.post('/api/users',json={'name':name}).status_code==409
    assert c.patch(u,json={'name':name+'a'}).status_code==200
    assert c.get(u).json()['name']==name+'a'

def test_isolation_and_crud(env):
    c,new=env;u=new();v=new();a=create(c,u);b=create(c,u);create(c,v)
    assert len(c.get(u+'/conversations').json())==2
    assert len(c.get(v+'/conversations').json())==1
    assert c.get(v+'/conversations/'+a.split('/')[-1]).status_code==404
    assert c.patch(a,json={'title':'改名'}).json()['title']=='改名'
    assert c.delete(a).status_code==204
    assert c.get(a).status_code==404
    assert c.get(b).status_code==200

def test_multiturn_pagination_stats_cascade(env,monkeypatch):
    c,new=env;u=new();a=create(c,u);b=create(c,u);calls=[]
    def fake(messages): calls.append(messages);return '测试替身，非真实模型'
    monkeypatch.setattr(llm,'reply',fake)
    for i in range(7): assert c.post(a+'/messages',json={'content':f'问题{i}'}).status_code==201
    assert len(calls[-1])==12
    assert calls[-1][1]['content']=='问题1'
    assert c.get(a+'/messages?limit=2&offset=2').json()[0]['content']=='问题1'
    assert c.post(b+'/messages',json={'content':'独立'}).status_code==201
    assert len(calls[-1])==2
    assert c.get(u+'/stats').json()['messages']==16
    assert c.delete(a).status_code==204
    assert c.get(u+'/stats').json()['messages']==2
    assert c.delete(u).status_code==204
    assert c.get(b).status_code==404

def test_cache_hit_expiry_invalidation(env):
    c,new=env;u=new();uid=int(u.split('/')[-1]);cache.invalidate(uid)
    assert c.get(u+'/stats').json()['cache']=='miss'
    assert c.get(u+'/stats').json()['cache']=='hit'
    assert 0<cache.client.ttl(cache.key(uid))<=60
    cache.client.pexpire(cache.key(uid),50);time.sleep(.1)
    assert c.get(u+'/stats').json()['cache']=='miss'
    create(c,u)
    assert c.get(u+'/stats').json()['conversations']==1

def test_redis_failure(env,monkeypatch):
    c,new=env;u=new()
    def fail(*args,**kwargs): raise RedisError('controlled outage')
    with monkeypatch.context() as m:
        for name in ['get','set','delete']: m.setattr(cache.client,name,fail)
        m.setattr(llm,'reply',lambda messages:'测试替身')
        a=create(c,u)
        assert c.post(a+'/messages',json={'content':'你好'}).status_code==201
        assert c.get(u+'/stats').json()['messages']==2
    cache.invalidate(int(u.split('/')[-1]))
    assert c.get(u+'/stats').json()['cache']=='miss'
    assert c.get(u+'/stats').json()['cache']=='hit'

@pytest.mark.parametrize('body',[{'content':''},{'content':'  '},{'content':'x'*4001}])
def test_invalid_message(env,body):
    c,new=env;a=create(c,new())
    assert c.post(a+'/messages',json=body).status_code==422

def test_errors_and_failed_llm(env,monkeypatch):
    c,new=env;a=create(c,new())
    assert c.get(a+'/messages?limit=0').status_code==422
    assert c.get(a+'/messages?offset=-1').status_code==422
    assert c.get('/api/users/2147483647').status_code==404
    def fail(messages): raise HTTPException(502,'测试服务故障')
    monkeypatch.setattr(llm,'reply',fail)
    assert c.post(a+'/messages',json={'content':'失败'}).status_code==502
    assert c.get(a+'/messages').json()==[]
    monkeypatch.setattr(llm,'reply',lambda m:'恢复')
    assert c.post(a+'/messages',json={'content':'恢复'}).status_code==201

def test_frontend_and_contract(env):
    c,_=env
    assert 'Mini Chat' in c.get('/').text
    assert c.get('/openapi.json').status_code==200
