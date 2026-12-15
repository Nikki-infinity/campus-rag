<template>
	<view class="page">
		<view v-if="loading" class="state">
			<text>加载中…</text>
		</view>

		<view v-else-if="error" class="state">
			<text class="err">{{ error }}</text>
			<button class="retry" size="mini" @click="load">重试</button>
		</view>

		<view v-else-if="!docs.length" class="state">
			<text>还没有文档</text>
		</view>

		<view v-else>
			<view class="card" v-for="d in docs" :key="d.doc">
				<text class="name">{{ d.doc }}</text>
				<text class="meta">{{ d.pages }} 页 · {{ d.chunks }} 块 · {{ d.chars }} 字</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { listDocuments } from '../../api/rag'

const docs = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
	loading.value = true
	error.value = ''
	try {
		const data = await listDocuments()
		docs.value = data.items || []
	} catch (e) {
		error.value = '加载失败：' + (e.message || '未知错误')
	} finally {
		loading.value = false
	}
}

onMounted(load)
</script>

<style scoped>
.page {
	min-height: 100vh;
	background-color: #f5f6fa;
	padding: 24rpx;
	box-sizing: border-box;
}

.state {
	margin-top: 200rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	color: #888;
	font-size: 28rpx;
}

.err {
	color: #e54d42;
}

.retry {
	margin-top: 24rpx;
}

.card {
	background-color: #ffffff;
	border-radius: 16rpx;
	padding: 28rpx;
	margin-bottom: 20rpx;
	display: flex;
	flex-direction: column;
}

.name {
	font-size: 32rpx;
	font-weight: 600;
	color: #333333;
}

.meta {
	margin-top: 12rpx;
	font-size: 26rpx;
	color: #888888;
}
</style>
