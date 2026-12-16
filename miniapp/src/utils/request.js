// 请求封装：统一后端地址 + 统一错误处理
//
// H5 开发时：BASE_URL 留空，请求发到 http://localhost:5173/api/...
//            由 vite 代理转发到后端 8000（见 vite.config.js）
// 小程序端：没有代理，必须用完整地址

let BASE_URL = ''

// #ifndef H5
// 小程序端没有 Vite 代理，直接连后端公网地址
BASE_URL = 'https://campusrag2-y9pt0g78.back4.app'
// #endif

export function baseUrl() {
	return BASE_URL
}

export function request({ url, method = 'GET', data = {} }) {
	const fullUrl = /^https?:\/\//.test(url) ? url : BASE_URL + url
	return new Promise((resolve, reject) => {
		uni.request({
			url: fullUrl,
			method,
			data,
			timeout: 60000,
			success: (res) => {
				if (res.statusCode >= 200 && res.statusCode < 300) {
					resolve(res.data)
				} else {
					reject(new Error('请求失败：' + res.statusCode))
				}
			},
			fail: (err) => {
				reject(new Error(err.errMsg || '网络错误'))
			}
		})
	})
}
