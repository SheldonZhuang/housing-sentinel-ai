"""DeepSeek / 通义千问 Qwen / 豆包 等国内大模型 + 房哨兵 REST API（函数调用）
Chinese LLMs (OpenAI-compatible function calling) + Housing Sentinel REST API

    pip install openai requests
    export HOUSING_SENTINEL_API_KEY=hs_live_...     # 小程序/网页「我的 → 接入AI Agent」生成
    export LLM_API_KEY=sk-...                        # 你自己的大模型平台密钥
    export LLM_PROVIDER=deepseek                     # deepseek | qwen | siliconflow | doubao
    python cn-llm-function-calling.py "深圳和厦门现在分别是什么市场阶段？"

国内网络请保持默认 HS_BASE（国内代理），海外可改 https://api.housingsentinel.cn
"""
import datetime
import json
import os
import sys

import requests
from openai import OpenAI

HS_BASE = os.environ.get("HS_BASE", "https://housingpi-proxy-anirmyfaea.cn-shanghai.fcapp.run")
HS_KEY = os.environ["HOUSING_SENTINEL_API_KEY"]

PROVIDERS = {  # base_url, 默认模型（可用 LLM_MODEL 覆盖）
    "deepseek": ("https://api.deepseek.com", "deepseek-chat"),
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-plus"),
    "siliconflow": ("https://api.siliconflow.cn/v1", "deepseek-ai/DeepSeek-V3"),
    "doubao": ("https://ark.cn-beijing.volces.com/api/v3", os.environ.get("LLM_MODEL", "")),
}
base_url, default_model = PROVIDERS[os.environ.get("LLM_PROVIDER", "deepseek")]
MODEL = os.environ.get("LLM_MODEL", default_model)
llm = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=base_url)


def hs_get(path, params=None):
    r = requests.get(f"{HS_BASE}/api/v1{path}", params=params, timeout=20,
                     headers={"Authorization": f"Bearer {HS_KEY}"})
    return r.json()  # 403/429 也返回 JSON（含原因与订阅入口），原样交给模型解释


def fn(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or []}}}


CITY = {"city": {"type": "string", "description": "城市代码，如 shenzhen、xiamen（先调 list_cities 获取）"}}
TOOLS = [
    fn("list_cities", "列出可访问的城市代码与名称"),
    fn("get_all_signals", "一次获取全部可访问城市的当前市场阶段与去化周期"),
    fn("get_market_signal", "获取某城市当前市场阶段（防守/观察/进攻/快速进攻）、去化周期、月均成交", CITY, ["city"]),
    fn("get_history", "获取某城市一段时间的原始日度成交数据（不传日期默认最近30天）",
       {**CITY, "from": {"type": "string", "description": "开始日期 YYYY-MM-DD"},
        "to": {"type": "string", "description": "结束日期 YYYY-MM-DD"}}, ["city"]),
]


def call_tool(name, args):
    if name == "list_cities":
        return hs_get("/cities")
    if name == "get_all_signals":
        return hs_get("/signals")
    if name == "get_market_signal":
        return hs_get(f"/cities/{args['city']}/signal")
    if name == "get_history":
        return hs_get(f"/cities/{args['city']}/history",
                      {k: args[k] for k in ("from", "to") if args.get(k)})
    return {"error": f"unknown tool {name}"}


TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))  # 北京时间
SYSTEM = (f"今天是 {TODAY:%Y-%m-%d}（北京时间）。你是房产市场分析助手，只能用房哨兵工具获取数据，不要编造数字。"
          "回答必须注明数据日期，并提示数据仅供参考、不构成投资建议。")


def ask(question):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for _ in range(6):  # 最多 6 轮工具调用
        msg = llm.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
        if not msg.tool_calls:
            return msg.content
        messages.append(msg)
        for tc in msg.tool_calls:
            result = call_tool(tc.function.name, json.loads(tc.function.arguments or "{}"))
            print(f"  → {tc.function.name}({tc.function.arguments})", file=sys.stderr)
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, ensure_ascii=False)[:12000]})
    return "工具调用轮数超限"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows 中文控制台默认 GBK，遇到 ⚠ 等字符会报错
    print(ask(sys.argv[1] if len(sys.argv) > 1 else "深圳现在是什么市场阶段？"))
