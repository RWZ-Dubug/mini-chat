# 统计缓存

Cache Aside；Redis String 存 JSON `{conversations,messages}`。Key 为 `mini-chat:stats:{user_id}`，默认 TTL 60 秒，由 CACHE_TTL 设置。响应 cache=hit/miss 表示命中情况。

读取前校验用户存在；命中返回缓存，未命中对 PostgreSQL 分别 COUNT 对话与消息，避免 JOIN 重复计数，再 SET EX 写缓存。创建/删除对话、成功保存消息、删除用户后，在数据库提交之后 DEL 缓存。仅修改名称或标题不会影响数量。

GET/SET/DEL 连接故障均捕获 RedisError，连接及读写超时 0.3 秒，业务继续使用 PostgreSQL。Redis 恢复后自动重连。故障期间无法删除的旧缓存最多保留一个 TTL；本方案不保证极端并发或 Redis 故障恢复瞬间的强一致性。
