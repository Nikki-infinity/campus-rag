// SSE 解析器：把网络分片拼成完整事件
//
// 服务端格式：每条事件是 "data: {...}\n\n"
// 难点：网络分片不会按事件边界切，可能半个 JSON 过来了，要自己缓冲

export function createSSEParser(onEvent) {
	let buffer = ''

	return function push(chunkText) {
		buffer += chunkText

		// 事件以空行分隔
		const blocks = buffer.split(/\r?\n\r?\n/)
		buffer = blocks.pop() || '' // 最后一段可能不完整，留着下次

		for (const block of blocks) {
			for (const line of block.split(/\r?\n/)) {
				if (!line.startsWith('data:')) continue
				const payload = line.slice(5).trim()
				if (!payload) continue
				try {
					onEvent(JSON.parse(payload))
				} catch (e) {
					// 单个事件解析失败不应该中断整个流
				}
			}
		}
	}
}

export function decodeUtf8(buf) {
	if (typeof TextDecoder !== 'undefined') {
		return new TextDecoder('utf-8').decode(new Uint8Array(buf))
	}
	// 兜底：没有 TextDecoder 的环境（部分小程序基础库）
	const bytes = new Uint8Array(buf)
	let str = ''
	for (let i = 0; i < bytes.length; i++) str += String.fromCharCode(bytes[i])
	try {
		return decodeURIComponent(escape(str))
	} catch (e) {
		return str
	}
}
