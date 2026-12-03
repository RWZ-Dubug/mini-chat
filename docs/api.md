# API 契约

完整机器可读契约见同目录 openapi.json，包括所有路由、路径参数、请求体、响应模型、字段约束。运行时 /docs 提供可交互契约。

|Method|Path|请求与响应|
|---|---|---|
|POST|/api/users|{name} → User，201|
|GET|/api/users|User[]|
|GET / PATCH / DELETE|/api/users/{uid}|查询 User / {name} → User / 204|
|POST|/api/users/{uid}/conversations|{title} → Conversation，201|
|GET|/api/users/{uid}/conversations|Conversation[]，活动时间倒序|
|GET / PATCH / DELETE|/api/users/{uid}/conversations/{cid}|查询 Conversation / {title} → Conversation / 204|
|GET|/api/users/{uid}/conversations/{cid}/messages|limit 默认50，1至100；offset 默认0，非负；Message[] 按 id 升序|
|POST|/api/users/{uid}/conversations/{cid}/messages|{content} → {messages:[用户消息,AI消息]}，201|
|GET|/api/users/{uid}/stats|{conversations:int,messages:int,cache:hit或miss}|
|GET|/health|{database,redis,llm_configured}|

User：id,name,created_at。Conversation：id,user_id,title,created_at,updated_at。Message：id,conversation_id,role,content,created_at。时间为 ISO 8601。所有 ID 为 integer。name 1至80字符，title 1至120字符，content 1至4000字符；均拒绝纯空白。

错误统一为 HTTP 错误响应 `{detail:说明}`（422 detail 为 FastAPI 校验错误数组）。404 用户或所属对话不存在；409 重复用户名；422 非法输入或分页；502 模型调用失败或无文本；503 模型未配置或数据库不可用；504 模型超时。LLM 错误不保存本轮消息。Redis 故障不阻止业务。
