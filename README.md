# campus-rag

校园知识库问答系统：把培养方案、课程资料、办事指南等 PDF 做成**可溯源**的问答服务。
用户提问 → 检索相关片段 → 依据片段回答，并标注来源文档与页码。

## 技术栈

- 后端：FastAPI + uvicorn
- 检索：Chroma（向量库）
- 模型：DeepSeek API
- 前端（后续）：uni-app（微信小程序 + H5）

## 启动方式

```powershell
# 1. 创建虚拟环境
py -3.13 -m venv .venv

# 2. 安装依赖
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. 启动服务
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

打开 http://127.0.0.1:8000/docs 查看接口文档。

## 接口

| 接口 | 方法 | 说明 |
|---|---|---|
| `/api/health` | GET | 健康检查 |

## 进度

- [x] W1 环境搭建：虚拟环境、依赖、健康检查接口
- [ ] W2 接入 DeepSeek API（流式）
- [ ] W3 文档解析与入库
- [ ] W4 检索与引用
- [ ] W5 部署与评测
