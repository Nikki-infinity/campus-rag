# 压测报告 · campus-rag

> 日期：2026-12-16 · 工具：k6 v2.4.0 · 对象：本机 uvicorn（未压 Back4App 免费实例）

## 1. 环境

| 项 | 值 |
|---|---|
| 机器 | AMD Ryzen 7 8845HS（8 核 16 线程）· 31.3 GB 内存 · Windows 11 家庭版 |
| 服务 | `uvicorn app.main:app --port 8000`，**单进程单 worker**，本机环回 |
| 运行环境 | Python 3.13.13 · FastAPI 0.165.2 · uvicorn 0.56.0 · Chroma 1.5.9 · openai 3.66.0 |
| 模型（真实轮） | `deepseek-chat` + 硅基流动 `BAAI/bge-m3`（1024 维） |
| 数据 | 清华大学学生手册：176 页 → 319 块，Chroma 集合 `campus_handbook` |
| 压测脚本 | `tests/load/rag_mixed.js` |

## 2. 场景设计

- 混合流量：**80% `POST /api/chat` + 20% `GET /api/documents`**；5 个真实问题随机循环。
- 每次迭代后 `sleep(0.1s)`（模拟用户思考时间）。
- **mock 模式**（`LLM_MOCK=1`、`EMBED_MOCK=1`）：不调 DeepSeek 和硅基流动，回答固定；
  **检索仍然真的走 Chroma**，但查询向量是确定性伪向量（sha256 → 1024 维），所以检索命中页无意义、只看吞吐。
- **真实 LLM 小样本**：20 VU × 5 次 = 100 请求（约 80 次 chat 会真的走 embedding + DeepSeek）。

复现命令：

```powershell
# 服务端：mock
$env:LLM_MOCK="1"; $env:EMBED_MOCK="1"; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000

# mock：50 并发 × 2 分钟
k6 run -e VUS=50 -e DURATION=2m --summary-export docs\load\rag_50vu_mock.json tests\load\rag_mixed.js
# mock：100 并发 × 2 分钟
k6 run -e VUS=100 -e DURATION=2m --summary-export docs\load\rag_100vu_mock.json tests\load\rag_mixed.js

# 真实 LLM 小样本（服务端不设 mock 变量）
k6 run -e VUS=20 -e ITERATIONS=5 --summary-export docs\load\rag_20vu_real_llm.json tests\load\rag_mixed.js
```

## 3. 结果

### 3.1 mock（本地服务自身能力）

| 场景 | 请求数 | QPS | 平均 | P95 | P99 | 错误率 | 429 |
|---|---|---|---|---|---|---|---|
| 50 VU × 2min | 34,409 | **286.4** | 73.9ms | **129.3ms** | 153.9ms | 0% | 0 |
| 100 VU × 2min | 41,575 | **346.0** | 188.3ms | **265.5ms** | 317.1ms | 0% | 0 |

分端点（100 VU）：chat 平均 188.4ms / P95 265.9ms；documents 平均 187.6ms / P95 262.8ms。

### 3.2 真实 LLM 小样本（端到端）

| 场景 | 请求数 | QPS | 平均 | P95 | P99 | 错误率 | 429 |
|---|---|---|---|---|---|---|---|
| 20 VU × 5 次 | 100 | 8.45 | 1475.5ms | **3458.2ms** | 4760.5ms | 0% | 0 |

分端点：chat 平均 1834.2ms / P95 3770.8ms；documents 平均 40.8ms / P95 138.6ms。

### 3.3 token 成本（真实 LLM 小样本）

| 指标 | 值 |
|---|---|
| prompt tokens | 101,207 |
| completion tokens | 13,006 |
| total tokens | 114,213（约 **1,142 / 请求**，其中 chat 请求约 1,428） |

按 DeepSeek 官网 2026-12 价目（`deepseek-flash`）：**非高峰**输入 $0.15 / 输出 $0.60 每 1M tokens（高峰为 2 倍）。
本次运行时间为北京时间下午（UTC 05:47–05:55，非高峰）。

| 项目 | 100 次请求成本 | 单次成本 |
|---|---|---|
| RAG | ≈ **$0.023**（约 ¥0.17） | ≈ $0.00023 |

> embedding（bge-m3）的 token 未计入（单次问题很短，金额可忽略）；模型别名 `deepseek-chat` 按 flash 档估算；单价以官网为准。

## 4. 结论

1. **mock 模式下本地接口可跑到 ~290–346 QPS、0 错误**，100 VU 时 P95 约 266ms。
2. 50 → 100 VU：QPS 只涨 21%（286→346），但 P95 从 129ms 涨到 266ms——**单 worker 已接近饱和**，再往上加只会堆延迟。
3. 真实 LLM 的模式下瓶颈完全在外部 API：端到端 P95 ≈ 3.5s，其中 chat 平均 1.83s（embedding + DeepSeek），documents 仅 40.8ms。
4. 本次小样本未出现 429；但 **20 并发 × 100 请求不足以证明无速率限制**，更大规模的真实流量需要另行测试。

## 5. 局限（必须说明）

- 本机环回、**单 uvicorn worker**、Windows；不是生产环境，也未压 Back4App 免费实例。
- mock 只替换 LLM 与 embedding 向量，**检索质量不在压测范围**（伪向量随机命中）。
- 真实 LLM 样本仅 `20 VU × 5 次 = 100` 请求，QPS 数字受样本时长影响大（总耗时约 12s）。
- 未测 SSE（`/api/chat/stream`）、未测上传/写入、未做长时间稳定性测试。
- token 成本为按官方价目估算的区间值，未含 embedding、网络与代理成本。

## 6. 可以继续做的改进

1. 生产配置：多 worker（`uvicorn --workers 4` 或 gunicorn）+ 压测；观察 CPU/内存与 P99。
2. 真实 LLM 做更长、更低并发的测试（如 5 VU × 3min），看稳态吞吐与限流。
3. 加入 `/api/chat/stream` 的 SSE 场景（记录首字延迟）。
4. 增加错误注入（模拟 DeepSeek 429/超时）观察重试与兜底。
