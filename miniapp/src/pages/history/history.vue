<template>
	<view class="page">
		<view v-if="!sessions.length" class="empty">
			<text>还没有历史会话</text>
			<text class="hint">去「问答」页问个问题，这里就会出现记录</text>
		</view>

		<view v-else>
			<view class="item" v-for="s in sessions" :key="s.id" @click="open(s)">
				<view class="info">
					<text class="title">{{ s.title || '新对话' }}</text>
					<text class="meta">{{ s.messages.length }} 条消息 · {{ formatTime(s.updatedAt) }}</text>
				</view>
				<text class="del" @click.stop="remove(s.id)">删除</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { deleteSession, loadSessions, setActiveId } from '../../utils/history'

const sessions = ref([])

onShow(() => {
	sessions.value = loadSessions()
})

function open(session) {
	setActiveId(session.id)
	uni.switchTab({ url: '/pages/chat/chat' })
}

function remove(id) {
	uni.showModal({
		title: '删除会话',
		content: '确定删除这条历史会话？',
		success: (res) => {
			if (!res.confirm) return
			deleteSession(id)
			sessions.value = loadSessions()
		}
	})
}

function formatTime(ts) {
	const d = new Date(ts)
	const pad = (n) => String(n).padStart(2, '0')
	return `${d.getMonth() + 1}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>

<style scoped>
.page {
	min-height: 100vh;
	background-color: #f5f6fa;
	padding: 24rpx;
	box-sizing: border-box;
}

.empty {
	margin-top: 200rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	color: #888888;
	font-size: 28rpx;
}

.hint {
	margin-top: 12rpx;
	font-size: 24rpx;
	color: #aaaaaa;
}

.item {
	display: flex;
	align-items: center;
	background-color: #ffffff;
	border-radius: 16rpx;
	padding: 26rpx;
	margin-bottom: 18rpx;
}

.info {
	flex: 1;
	display: flex;
	flex-direction: column;
}

.title {
	font-size: 30rpx;
	color: #333333;
}

.meta {
	margin-top: 10rpx;
	font-size: 24rpx;
	color: #999999;
}

.del {
	font-size: 26rpx;
	color: #e54d42;
	padding: 8rpx 12rpx;
}
</style>
