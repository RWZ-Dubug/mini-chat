from fastapi import HTTPException
from openai import OpenAI, APIError, APITimeoutError
from .config import settings

def context(history, content):
    # 最多最近 5 个完整轮次，每轮输入上限 4000 字符，输出 token 受限。
    return ([{'role': 'system', 'content': settings.system_prompt}]
            + [{'role': m.role, 'content': m.content} for m in history[-10:]]
            + [{'role': 'user', 'content': content}])

def reply(messages):
    if not settings.llm_api_key or not settings.llm_model:
        raise HTTPException(503, '尚未配置 LLM_API_KEY 和 LLM_MODEL，请编辑 .env 并重启服务')
    try:
        with OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url, timeout=45, max_retries=0) as client:
            result = client.chat.completions.create(model=settings.llm_model, messages=messages, max_tokens=1024)
        text = result.choices[0].message.content
        if not text or not text.strip(): raise HTTPException(502, '模型没有返回文本，请重试')
        return text
    except APITimeoutError:
        raise HTTPException(504, '模型响应超时，本轮未保存，请重试')
    except APIError:
        raise HTTPException(502, '模型服务调用失败，请检查密钥、模型名称、余额与网络；本轮未保存')
