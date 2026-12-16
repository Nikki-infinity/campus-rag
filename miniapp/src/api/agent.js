import { request } from '../utils/request'

// Agent 服务在 8001 端口（项目一是 8000）
// H5 开发：走 vite 代理 /agent-api → 8001（rewrite 成 /api）
// H5 线上：直接调 Back4App 的 Agent 公网地址
// 小程序：直接调 Back4App 的 Agent 公网地址

const AGENT_PROD_URL = 'https://campusagent-6x38hvs8.back4.app/api/agent/chat'

let AGENT_CHAT_URL = AGENT_PROD_URL

// #ifdef H5
AGENT_CHAT_URL = import.meta.env.DEV ? '/agent-api/agent/chat' : AGENT_PROD_URL
// #endif

export function agentChat(message, sessionId) {
	return request({
		url: AGENT_CHAT_URL,
		method: 'POST',
		data: {
			message,
			session_id: sessionId
		}
	})
}
