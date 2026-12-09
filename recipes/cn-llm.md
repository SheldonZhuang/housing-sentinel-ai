# 国内大模型接入教程：DeepSeek / 通义千问 / 元宝 / 豆包

> **先说结论**：DeepSeek、元宝、通义、豆包的 **App 和网页聊天框不能接入第三方数据**，在聊天框里填密钥是用不了的。
> 要让这些模型读到房哨兵数据，走下面四条路线之一：模型还是这些模型，只是入口换成"智能体平台 / 桌面客户端 / 代码"。

## 准备

1. 在房哨兵小程序或网页「我的 → 接入AI Agent」生成 API Key（`hs_live_...`）。新用户 3 天全 12 城免费试用；之后可买 **¥39 / 1000 次 / 30 天** 点数包（全部城市，历史 90 天）或订阅。
2. **国内网络一律用国内地址**（直连 `api.housingsentinel.cn` 在国内经常超时）：

| 用途 | 地址 |
|---|---|
| MCP（智能体平台、桌面客户端） | `https://housingpi-proxy-anirmyfaea.cn-shanghai.fcapp.run/mcp` |
| REST（写代码） | `https://housingpi-proxy-anirmyfaea.cn-shanghai.fcapp.run/api/v1/...` |
| 鉴权请求头 | `Authorization: Bearer hs_live_xxx` |
| 平台不支持请求头时 | `https://housingpi-proxy-anirmyfaea.cn-shanghai.fcapp.run/mcp?apiKey=hs_live_xxx`（含密钥，勿外传） |

## 路线 A：扣子 Coze（零代码，推荐）

可选模型：DeepSeek、豆包、通义千问等。

1. 扣子 → 工作空间 → 资源库 → **+ 资源 → 插件**，创建方式选 **MCP**。
2. 服务地址填国内 MCP 地址，传输方式选 **Streamable HTTP**。
3. 鉴权：请求头 `Authorization`，值 `Bearer hs_live_xxx`（不支持自定义请求头就用带 `apiKey` 的地址）。
4. 保存后自动发现 4 个工具：`list_cities`、`get_market_signal`、`get_metrics`、`get_history`。
5. 新建智能体，模型选 DeepSeek / 豆包 / 通义千问，添加该插件，直接问"深圳现在是什么市场阶段？"。

定时简报工作流见 [coze-workflow.md](coze-workflow.md)。插件商店的「房哨兵」是共享演示密钥，只能查深圳当前信号；要全部城市请按上面用自己的密钥建插件。

## 路线 B：腾讯元器 / 阿里云百炼（零代码）

- **腾讯元器**（混元、DeepSeek）：插件广场 → 自定义插件 → 新建 → **基于 MCP**，填国内 MCP 地址和 `Authorization` 请求头；智能体模型选混元或 DeepSeek。
- **阿里云百炼**（通义千问）：应用 → 智能体 → MCP 服务 → 自定义，填同样的地址和请求头；模型选通义千问。
- 两个平台把智能体发布到公众号、小程序等渠道时，需要按平台要求完成实名或企业认证；只在平台内调试不需要。
- 菜单名称以平台当前界面为准，平台改版后可能略有不同。

## 路线 C：桌面客户端 Cherry Studio（个人日常用）

适合想在电脑上像聊天一样用、但又要接自己数据的人。需要你自己的大模型 API Key（DeepSeek 开放平台或阿里云百炼）。

1. 设置 → 模型服务：添加 DeepSeek（或阿里云百炼），填你的大模型 API Key。
2. 设置 → MCP 服务器 → 添加：
   - 类型：**可流式传输的 HTTP（streamableHttp）**
   - URL：国内 MCP 地址
   - 请求头：`Authorization=Bearer hs_live_xxx`
3. 对话时在输入框下方打开「房哨兵」MCP，模型选 `deepseek-chat` 或 `qwen-plus`，提问即可。

注意：用 Ollama 本地部署的 DeepSeek 不一定支持工具调用，请用官方 API。

## 路线 D：写代码（OpenAI 兼容函数调用）

DeepSeek、通义千问（百炼兼容模式）、豆包（火山方舟）、SiliconFlow 都兼容 OpenAI 的 function calling。示例脚本 [cn-llm-function-calling.py](cn-llm-function-calling.py)（国内镜像：`https://www.housingsentinel.cn/recipes/cn-llm-function-calling.py`）：

```bash
pip install openai requests
export HOUSING_SENTINEL_API_KEY=hs_live_...
export LLM_API_KEY=sk-...           # 你的大模型密钥
export LLM_PROVIDER=deepseek        # deepseek | qwen | siliconflow | doubao（豆包需另设 LLM_MODEL=接入点ID）
python cn-llm-function-calling.py "深圳和厦门现在分别是什么市场阶段？"
```

已用 DeepSeek-V3 与 Qwen3-32B 实测：模型自动调用 `get_market_signal` / `get_history` 并按数据日期作答。脚本要点：
- 系统提示里写入今天的日期，否则模型会按训练年份查历史数据。
- 要求"城市名单以 list_cities 为准"，否则部分模型会编造未覆盖的城市。

## 常见问题

- **401 INVALID_API_KEY**：请求头缺 `Bearer ` 前缀，或密钥已重置。
- **403 FREE_TIER_LIMIT**：试用已结束，免费层只能查深圳当前信号；买点数包或订阅后立即生效。
- **429**：超出频率。数据每天只更新一次，定时任务间隔 ≥1 小时即可。
- **点数怎么扣**：每次工具调用扣 1 次，一次提问通常调用 1~3 次。
- 对外展示 AI 生成的内容时，请保留"AI 生成"标识与"非投资建议"声明。
