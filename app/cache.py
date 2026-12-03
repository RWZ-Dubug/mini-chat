import json
from redis import Redis, RedisError
from .config import settings

client = Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=0.3, socket_connect_timeout=0.3)
def key(uid): return f'mini-chat:stats:{uid}'
def invalidate(uid):
    try: client.delete(key(uid))
    except RedisError: pass
def read(uid):
    try:
        raw = client.get(key(uid))
        return json.loads(raw) if raw else None
    except (RedisError, ValueError): return None
def write(uid, data):
    try: client.set(key(uid), json.dumps(data), ex=settings.cache_ttl)
    except RedisError: pass
