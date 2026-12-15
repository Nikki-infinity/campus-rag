// 会话本地存储（uni.setStorageSync / getStorageSync）
//
// 数据结构：
// chat_sessions = [
//   { id, title, updatedAt, messages: [{id, role, content, refused?, sources?}] }
// ]
// chat_active_id = 当前会话 id

const SESSIONS_KEY = 'chat_sessions'
const ACTIVE_KEY = 'chat_active_id'

export function loadSessions() {
	try {
		const data = uni.getStorageSync(SESSIONS_KEY)
		return Array.isArray(data) ? data : []
	} catch (e) {
		return []
	}
}

export function saveSessions(sessions) {
	try {
		uni.setStorageSync(SESSIONS_KEY, sessions)
	} catch (e) {
		// 存储满了也不影响当前对话
	}
}

export function getActiveId() {
	try {
		return uni.getStorageSync(ACTIVE_KEY) || ''
	} catch (e) {
		return ''
	}
}

export function setActiveId(id) {
	try {
		uni.setStorageSync(ACTIVE_KEY, id)
	} catch (e) {}
}

export function createSession() {
	const session = {
		id: String(Date.now()),
		title: '新对话',
		updatedAt: Date.now(),
		messages: []
	}
	const sessions = loadSessions()
	sessions.unshift(session)
	saveSessions(sessions)
	setActiveId(session.id)
	return session
}

export function saveSessionMessages(id, messages) {
	const sessions = loadSessions()
	const target = sessions.find((s) => s.id === id)
	if (!target) return

	// 深拷贝一份，避免页面继续改时影响已存的数据
	target.messages = JSON.parse(JSON.stringify(messages))
	target.updatedAt = Date.now()

	const firstUser = messages.find((m) => m.role === 'user')
	if (firstUser) {
		target.title = firstUser.content.slice(0, 20)
	}

	sessions.sort((a, b) => b.updatedAt - a.updatedAt)
	saveSessions(sessions)
}

export function deleteSession(id) {
	const sessions = loadSessions().filter((s) => s.id !== id)
	saveSessions(sessions)
	if (getActiveId() === id) {
		setActiveId('')
	}
}
