import { request } from '../utils/request'

// Agent 服务在 8001 端口（项目一是 8000）
// H5：走 vite 代理 /agent-api → 8001（rewrite 成 /api）
// 小程序：直接写绝对地址

let AGENT_CHAT_URL = ''

// #ifdef H5
AGENT_CHAT_URL = '/agent-api/agent/chat'
// #endif

// #ifndef H5
AGENT_CHAT_URL = 'http://127.0.0.1:8001/api/agent/chat'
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
