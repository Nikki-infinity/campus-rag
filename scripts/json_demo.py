"""让模型输出 JSON：把一句自然语言解析成结构化查询。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\json_demo.py "第三周周一有什么课"
    .\\.venv\\Scripts\\python.exe scripts\\json_demo.py "今天天气怎么样"
"""

import json
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ValidationError

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

SYSTEM_PROMPT = """你是校园助手，负责把用户的话解析成 json。

只输出 json，不要解释，不要 markdown 代码块。
字段固定为：
- intent: 只能是 query_schedule / get_weather / unknown 之一
- week: 教学周，整数；没提到就 null
- weekday: 星期几，字符串如 "周一"；没提到就 null

示例：
输入：帮我查一下第 5 周周三的课
输出：{"intent": "query_schedule", "week": 5, "weekday": "周三"}
"""


class Intent(BaseModel):
    intent: str
    week: int | None = None
    weekday: str | None = None


def parse_question(question: str) -> str:
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return resp.choices[0].message.content


def clean(raw: str) -> str:
    """模型有时会套一层 ```json ```，这里剥掉。"""
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    return text.strip()


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]).strip() or "第三周周一有什么课"
    print("输入：", q)

    raw = parse_question(q)
    print("模型原始返回：", raw)

    try:
        data = json.loads(clean(raw))
    except json.JSONDecodeError as e:
        print(f"\n解析失败：{e}\n模型没给出合法 JSON，这就是要兜底的原因")
        raise SystemExit(1)

    try:
        obj = Intent(**data)
    except ValidationError as e:
        print(f"\n字段校验失败：{e}")
        raise SystemExit(1)

    print(f"\n解析成功：intent={obj.intent!r} week={obj.week!r} weekday={obj.weekday!r}")
    print(f"类型检查：week 的实际类型 = {type(obj.week).__name__}")
