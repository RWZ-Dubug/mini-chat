# 数据库设计

```mermaid
erDiagram
  users ||--o{ conversations : owns
  conversations ||--o{ messages : contains
```

|表|字段|类型与约束|
|---|---|---|
|users|id|integer，主键|
|users|name|varchar(80)，唯一、非空|
|users|created_at|timestamptz，非空|
|conversations|id|integer，主键|
|conversations|user_id|integer，非空外键 users.id，级联删除，索引|
|conversations|title|varchar(120)，非空|
|conversations|created_at / updated_at|timestamptz，非空|
|messages|id|integer，主键|
|messages|conversation_id|integer，非空外键 conversations.id，级联删除|
|messages|role|varchar(10)，非空，CHECK 限制 user / assistant|
|messages|content|text，非空|
|messages|created_at|timestamptz，非空|

messages(conversation_id,id) 联合索引用于按对话有序检索。全部时间由应用使用 UTC 写入，网页按浏览器本地时间显示。消息以递增主键排序。用户名大小写敏感。API 对名称、标题、消息去除首尾空白并校验长度。初始版本启动时 create_all 建表；后续变更表结构需要明确迁移，create_all 不会修改已有列。
