<template>
	<view class="page">
		<view class="hero">
			<text class="app-name">校园知识库问答</text>
			<text class="subtitle">FastAPI + Chroma + DeepSeek · 可溯源 RAG</text>
		</view>

		<view class="card">
			<text class="card-title">这是什么</text>
			<text class="card-body">把学生手册等 PDF 资料做成问答服务：检索相关片段后再回答，并标注来源页码；资料里没有的，直接说“未提及”。</text>
		</view>

		<view class="card">
			<text class="card-title">评测结果（50 条评测集）</text>
			<view class="metric" v-for="m in metrics" :key="m.name">
				<text class="metric-name">{{ m.name }}</text>
				<text class="metric-value">{{ m.value }}</text>
			</view>
		</view>

		<view class="card">
			<text class="card-title">技术栈</text>
			<text class="card-body">后端：FastAPI · Chroma · pypdf；模型：DeepSeek + bge-m3；前端：uni-app（Vue3，一套代码出 H5 + 微信小程序）</text>
		</view>

		<view class="card">
			<text class="card-title">开源代码</text>
			<text class="link" @click="copyRepo">github.com/Nikki-infinity/campus-rag</text>
			<text class="hint">点击复制仓库地址</text>
		</view>

		<view class="card">
			<text class="card-title">服务状态</text>
			<text class="status" :class="online === true ? 'ok' : online === false ? 'bad' : ''">
				{{ online === null ? '检测中…' : online ? '后端在线' : '后端连接失败' }}
			</text>
		</view>

		<view class="footer">
			<text>v0.1.0</text>
		</view>
	</view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { request } from '../../utils/request'

const REPO = 'https://github.com/Nikki-infinity/campus-rag'
const online = ref(null)

const metrics = [
	{ name: '回答准确率', value: '82.5%' },
	{ name: '引用命中率', value: '100%' },
	{ name: '拒答准确率', value: '90%' },
	{ name: '首字延迟 P95', value: '1.43s' }
]

onMounted(async () => {
	try {
		await request({ url: '/api/health', method: 'GET' })
		online.value = true
	} catch (e) {
		online.value = false
	}
})

function copyRepo() {
	uni.setClipboardData({
		data: REPO,
		success: () => {
			uni.showToast({ title: '已复制仓库地址', icon: 'none' })
		}
	})
}
</script>

<style scoped>
.page {
	min-height: 100vh;
	background-color: #f5f6fa;
	padding: 30rpx;
	box-sizing: border-box;
}

.hero {
	padding: 30rpx 0 20rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
}

.app-name {
	font-size: 40rpx;
	font-weight: 600;
	color: #333333;
}

.subtitle {
	margin-top: 12rpx;
	font-size: 24rpx;
	color: #888888;
}

.card {
	background-color: #ffffff;
	border-radius: 16rpx;
	padding: 26rpx;
	margin-bottom: 20rpx;
	display: flex;
	flex-direction: column;
}

.card-title {
	font-size: 30rpx;
	font-weight: 600;
	color: #333333;
	margin-bottom: 14rpx;
}

.card-body {
	font-size: 26rpx;
	color: #666666;
	line-height: 1.7;
}

.metric {
	display: flex;
	justify-content: space-between;
	padding: 8rpx 0;
}

.metric-name {
	font-size: 26rpx;
	color: #666666;
}

.metric-value {
	font-size: 26rpx;
	color: #2979ff;
	font-weight: 600;
}

.link {
	font-size: 26rpx;
	color: #2979ff;
	word-break: break-all;
}

.hint {
	margin-top: 10rpx;
	font-size: 22rpx;
	color: #aaaaaa;
}

.status {
	font-size: 26rpx;
	color: #888888;
}

.status.ok {
	color: #18a058;
}

.status.bad {
	color: #e54d42;
}

.footer {
	margin-top: 30rpx;
	display: flex;
	justify-content: center;
	font-size: 22rpx;
	color: #bbbbbb;
}
</style>
