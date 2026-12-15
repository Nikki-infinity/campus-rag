import { request, baseUrl } from '../utils/request'
import { createSSEParser, decodeUtf8 } from '../utils/sse'

// 问问题（非流式版）
export function ask(question, topK = 3) {
	return request({
		url: '/api/chat',
		method: 'POST',
		data: {
			question,
			top_k: topK
		}
	})
}

// 文档列表
export function listDocuments() {
	return request({
		url: '/api/documents',
		method: 'GET'
	})
}

// 问问题（流式版）
// onEvent 会依次收到：{type:'sources'}、多个 {type:'delta'}、{type:'done'}
export async function askStream(question, onEvent, topK = 3) {
	const payload = { question, top_k: topK }

	// #ifdef H5
	const resp = await fetch('/api/chat/stream', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	})
	if (!resp.ok || !resp.body) {
		throw new Error('请求失败：' + resp.status)
	}
	const reader = resp.body.getReader()
	const decoder = new TextDecoder('utf-8')
	const push = createSSEParser(onEvent)

	while (true) {
		const { done, value } = await reader.read()
		if (done) break
		push(decoder.decode(value, { stream: true }))
	}
	return
	// #endif

	// #ifndef H5
	await new Promise((resolve, reject) => {
		const task = uni.request({
			url: baseUrl() + '/api/chat/stream',
			method: 'POST',
			data: payload,
			header: { 'Content-Type': 'application/json' },
			enableChunked: true,
			success: () => resolve(),
			fail: (err) => reject(new Error(err.errMsg || '网络错误'))
		})
		const push = createSSEParser(onEvent)
		task.onChunkReceived((res) => {
			push(decodeUtf8(res.data))
		})
	})
	// #endif
}
