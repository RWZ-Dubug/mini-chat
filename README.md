# Mini Chat

本地运行的 FastAPI 多轮聊天应用，使用 PostgreSQL 16、SQLAlchemy 2、Redis 7 和 OpenAI 兼容 API。支持多用户选择、对话管理、历史分页、统计缓存及 Redis 故障降级。未实现身份认证，监听 127.0.0.1。

## 启动

要求 Python 3.12、Docker Desktop（Linux 容器）、Git，以及可用的模型 API 凭据。

```powershell
cd <项目目录>
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.lock.txt
Copy-Item .env.example .env # 仅在 .env 不存在时执行
# 编辑 .env：设置 POSTGRES_PASSWORD，并在 DATABASE_URL 中使用相同密码。
# 设置 LLM_API_KEY、LLM_MODEL，按服务商设置 LLM_BASE_URL。
./start.ps1
```

本次交付目录已生成本地数据库密码和 .venv；无需覆盖 .env 或重新创建环境。数据库密码首次初始化后保存在数据卷中，修改 .env 不会自动更改已有数据库密码。

浏览器打开 http://127.0.0.1:8000；Swagger：http://127.0.0.1:8000/docs；健康检查：http://127.0.0.1:8000/health。修改模型配置后重启 FastAPI。无有效模型配置时发送消息明确失败，不生成假回复。

## 验证与维护

```powershell
.venv/Scripts/python -m pytest -q
docker compose ps
docker compose stop redis # 手动测试缓存故障
docker compose start redis
docker compose restart postgres # 保留数据卷，验证持久化
```

测试使用实际 PostgreSQL、Redis；模型在自动测试中使用明确的测试替身，不产生 API 费用。测试创建随机命名用户并在结束后删除。真实模型验收需另行配置凭据并通过网页进行。

停止前台服务：Ctrl+C。后台服务可按进程 PID 停止。停止数据库：`docker compose stop`，保留数据。不要执行 `docker compose down -v`，该命令会删除数据库卷。

代码职责：`app/main.py` 路由与事务，`db.py` 连接，`models.py` 表结构，`schemas.py` 校验，`llm.py` 模型调用，`cache.py` 缓存，`static/index.html` 网页。API 契约见 `docs/openapi.json` 和 `/docs`；数据库、流程、缓存和测试结果见 docs。

官方参考：[OpenAI Chat Completions](https://platform.openai.com/docs/api-reference/chat/create)、[SQLAlchemy Session](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)。
