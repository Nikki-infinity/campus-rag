"""最小连通性测试：确认 DeepSeek 的 key 能用。跑通就删掉也不用留。"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

key = os.getenv("DEEPSEEK_API_KEY", "").strip()
if not key or "替换" in key:
    raise SystemExit("还没填 key：打开 .env，把 DEEPSEEK_API_KEY 改成你的 sk- 开头的那串")

client = OpenAI(api_key=key, base_url="https://api.deepseek.com")

resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": "用一句话解释什么是 RAG"}],
)

print(resp.choices[0].message.content)
print("----")
print("tokens:", resp.usage.total_tokens)
