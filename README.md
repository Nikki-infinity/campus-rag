# campus-rag

**校园知识库问答系统（RAG）**：把学生手册 / 培养方案 / 办事指南等 PDF 做成可溯源的问答服务。
用户提问 → 检索最相关的片段 → 依据片段回答，并标注来源**文档与页码**；资料中没有答案时明确拒答。

支持 **命令行、HTTP API（SSE 流式）、H5、微信小程序** 四种入口，一套后端。

---

## 在线体验

部署在 Back4App Containers（免费套餐，Docker）：

- 网页版（H5 聊天界面）：<https://campusrag2-y9pt0g78.back4.app/>
- 接口文档：<https://campusrag2-y9pt0g78.back4.app/docs>
- 健康检查：<https://campusrag2-y9pt0g78.back4.app/api/health>
- 问答接口：`POST https://campusrag2-y9pt0g78.back4.app/api/chat`

> 免费套餐会在闲置后休眠，首次访问可能需要等 20~60 秒冷启动。

### 微信小程序体验版

![体验版二维码](docs/screenshots/experience-qr.png)

- 体验版二维码有效期至 2026-12-22
- 五个页面：问答（SSE 流式 + 引用卡片）/ 助手（调用 campus-agent 的 /api/agent/chat，8001 端口）/ 历史（本地存储 + 恢复）/ 文档 / 关于
- 真机请求后端需要把 `https://campusrag2-y9pt0g78.back4.app` 加入小程序后台的 request 合法域名（或体验版打开调试模式）
- 免费套餐闲置会休眠，首次访问有冷启动

---

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI · uvicorn · Pydantic |
| 向量检索 | Chroma（cosine）· `BAAI/bge-m3`（1024 维，硅基流动 API） |
| 生成模型 | DeepSeek `deepseek-chat` |
| PDF 处理 | pypdf |
| 前端 | uni-app（Vue3 + Vite），一套代码出 H5 + 微信小程序 |

## 架构

```
PDF(176页)
   │ parse_pdf.py        逐页提取文字，保留页码
   ▼
chunks.jsonl(319块)    ── 去页眉页脚 · 500字窗口 · 80字重叠 · 丢弃 <60 字块
   │ ingest.py          调 bge-m3 → 1024 维向量
   ▼
Chroma(319条)
   │ retrieve()         问题向量化 → 取 top-5
   ▼
DeepSeek + SYSTEM_PROMPT（只依据资料回答，没有就说"资料中未提及"）
   │
   ▼
带页码引用的回答（SSE 逐字输出）
```

## 评测结果

自建 **50 条评测集**（30 事实型 / 10 多跳 / 10 无答案），详见 [eval/eval_report.md](eval/eval_report.md)。

| 指标 | 基线 top_k=3 | 优化后 top_k=5 | 目标 |
|---|---|---|---|
| 回答准确率 | 77.5% | **82.5%** | ≥ 80% |
| 引用命中率 | 100% | **100%** | ≥ 85% |
| 拒答准确率 | 90% | **90%** | ≥ 80% |
| 首字延迟 P95 | 1.32s | **1.43s** | ≤ 2s |

- 把 `top_k` 从 3 提到 5：准确率 **+5pp**，代价是首字延迟 +0.11s
- 8 条 badcase 逐条分析见 [eval/badcase_analysis.md](eval/badcase_analysis.md)（其中 2 条是评测集本身的标注问题）

## 压测（k6）

脚本：`tests/load/rag_mixed.js`（80% `/api/chat` + 20% `/api/documents`，每次迭代 sleep 0.1s）。
完整报告与原始 JSON：**[docs/load/REPORT.md](docs/load/REPORT.md)**、`docs/load/*.json`。

| 场景 | 请求数 | QPS | P95 | P99 | 失败 | 429 |
|---|---|---|---|---|---|---|
| mock 50 VU × 2min | 34,409 | 286.4 | 129.3ms | 153.9ms | 0 | 0 |
| mock 100 VU × 2min | 41,575 | 346.0 | 265.5ms | 317.1ms | 0 | 0 |
| 真实 LLM 20 VU × 5 次 | 100 | 8.45 | 3458ms | 4761ms | 0 | 0 |

- mock：`LLM_MOCK=1`、`EMBED_MOCK=1`（不调 DeepSeek / 硅基流动，检索仍走 Chroma）
- 真实 LLM 小样本：prompt 101,207 + completion 13,006 tokens，按官网价估算 ≈ $0.023
- 环境：本机单 worker uvicorn（Ryzen 7 8845HS / 31GB / Win11），**未压 Back4App 免费实例**
- **局限**：单机单 worker、mock 查询向量随机（检索质量不在范围）、真实样本仅 100 请求

## 快速开始

```powershell
# 1. 创建环境
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 配置密钥（复制 .env.example 为 .env 后填写）
#    DEEPSEEK_API_KEY=sk-xxx      对话模型
#    SILICONFLOW_API_KEY=sk-xxx   embedding（DeepSeek 不提供 embedding）

# 3. 语料与向量库：仓库已带一份演示数据（data/）。
#    要换资料时，把新 PDF 放进 data\pdfs\ 后重跑这三步：
.\.venv\Scripts\python.exe scripts\parse_pdf.py      # 解析
.\.venv\Scripts\python.exe scripts\chunk_pdf.py      # 切分 → data\chunks.jsonl
.\.venv\Scripts\python.exe scripts\ingest.py         # 向量入库 → data\chroma\

# 4. 启动（同时开前后端）
.\start-dev.bat
```

- 后端：<http://127.0.0.1:8000/docs>
- H5：<http://localhost:5173>

## 接口约定

| 方法 | 路径 | 入参 | 返回 | 说明 |
|---|---|---|---|---|
| GET | `/api/health` | — | `{status, service, version}` | 健康检查 |
| GET | `/api/documents` | — | `{count, items:[{doc, pages, chunks, chars}]}` | 已入库文档列表 |
| POST | `/api/chat` | `{question, top_k?}` | `{answer, sources, refused, top_score}` | 一次性回答 |
| POST | `/api/chat/stream` | `{question, top_k?}` | SSE 流 | 流式回答 |

**`sources` 结构**：`[{page, doc, score}]`。拒答时为空数组。

**SSE 事件**：

```
data: {"type":"sources","sources":[...],"top_score":0.737}
data: {"type":"delta","text":"学生"}
data: {"type":"done","refused":false}
```

前端在 `miniapp\src\api\rag.js` 里对接：H5 用 `fetch` 读流，小程序用 `uni.request` 的 `enableChunked`。

## 目录结构

```
campus-rag/
├── app/                  FastAPI 服务
│   ├── main.py           接口层（路由、日志、异常）
│   ├── rag.py            RAG 核心（检索 → 拼资料 → 回答）
│   └── documents.py      文档列表统计
├── scripts/              工具脚本
│   ├── parse_pdf.py / chunk_pdf.py / ingest.py   入库管道
│   ├── eval.py           评测脚本（--top-k / --tag）
│   ├── search.py / ask.py / chat.py              命令行入口
│   ├── gen_eval.py / fix_multi.py                评测集生成
│   └── sse_client.py     SSE 客户端（验证流式）
├── eval/                 评测集、结果、报告、badcase 分析
├── miniapp/              uni-app 前端（H5 + 微信小程序）
├── data/                 演示数据（PDF、切分结果、向量库；已随仓库提供）
├── start-dev.bat         一键启动前后端
└── requirements.txt
```

## 已知限制

- 表格类 PDF 解析弱（`pypdf` 丢行列关系），部分表格题会答不出
- 向量检索没有重排；多跳问题的第二处证据可能召回不到
- 拒答判定用 `"未提及" in answer` 字符串匹配（计划改成模型结构化字段）
- 语料目前是**清华大学学生手册**（公开资料，用于验证方案），后续可替换为任意学校文档
- 已部署到 Back4App 免费套餐（闲置会休眠，首次访问可能等 20~60 秒）；服务无鉴权，演示期间可随时下线

## 进度

- [x] W1 环境搭建（venv / requirements / Git / 健康检查）
- [x] W2 接入 DeepSeek API（流式、JSON 输出、Prompt 约束）
- [x] W3 文档解析与入库（176 页 → 319 块 → Chroma）
- [x] W4 检索与引用（带页码回答、拒答）
- [x] W5 接口化 + SSE + 评测集（4 项指标达标）
- [x] 长期部署（Back4App Containers，Docker）
- [x] 小程序：聊天页、文档页（流式 + 引用卡片）
- [x] 小程序：历史页、关于页、助手页（Agent）、体验版
- [ ] 小程序：真机联调（需公网域名）
