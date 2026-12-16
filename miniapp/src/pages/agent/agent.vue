<template>
	<view class="page">
		<scroll-view class="msgs" scroll-y :scroll-into-view="lastId">
			<view v-for="(m, i) in messages" :key="i" class="row" :class="m.role">
				<view class="bubble">
					<text class="text">{{ m.content }}</text>
					<view v-if="m.steps && m.steps.length" class="steps">
						<text v-for="(s, si) in m.steps" :key="si" class="step">
							{{ s.tool }} {{ s.success ? '✓' : '✗' }}
						</text>
					</view>
				</view>
			</view>
			<view id="bottom-anchor" class="anchor"></view>
		</scroll-view>

		<view class="bar">
			<input
				class="input"
				v-model="text"
				placeholder="查课表、找空教室、报修…"
				confirm-type="send"
				@confirm="send"
			/>
			<button class="btn" :disabled="!text.trim() || sending" @click="send">发送</button>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { agentChat } from '../../api/agent'

const messages = ref([
	{ role: 'assistant', content: '你好，我是校园办事助手。可以让我查课表、找空教室、报修、查失物招领、查天气。' }
])
const text = ref('')
const sending = ref(false)
const lastId = ref('')
const sessionId = 'mini-' + Date.now()

function scrollToBottom() {
	lastId.value = ''
	setTimeout(() => {
		lastId.value = 'bottom-anchor'
	}, 30)
}

async function send() {
	const q = text.value.trim()
	if (!q || sending.value) return

	messages.value.push({ role: 'user', content: q })
	text.value = ''
	messages.value.push({ role: 'assistant', content: '处理中…', steps: [] })
	const idx = messages.value.length - 1
	scrollToBottom()
	sending.value = true

	try {
		const data = await agentChat(q, sessionId)
		messages.value[idx].content = data.answer
		messages.value[idx].steps = data.steps || []
	} catch (err) {
		messages.value[idx].content = '出错了：' + err.message
	} finally {
		sending.value = false
		scrollToBottom()
	}
}
</script>

<style scoped>
.page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	background-color: #f5f6fa;
}
.msgs {
	flex: 1;
	min-height: 0;
	padding: 24rpx;
	box-sizing: border-box;
}
.row {
	display: flex;
	margin-bottom: 22rpx;
}
.row.user {
	justify-content: flex-end;
}
.bubble {
	max-width: 78%;
	padding: 20rpx 24rpx;
	border-radius: 18rpx;
}
.user .bubble {
	background-color: #2979ff;
	border-top-right-radius: 4rpx;
}
.assistant .bubble {
	background-color: #ffffff;
	border-top-left-radius: 4rpx;
}
.text {
	font-size: 30rpx;
	line-height: 1.6;
}
.user .text {
	color: #ffffff;
}
.assistant .text {
	color: #333333;
}
.steps {
	margin-top: 12rpx;
	padding-top: 10rpx;
	border-top: 1rpx dashed #e0e0e0;
}
.step {
	display: block;
	font-size: 22rpx;
	color: #2979ff;
}
.anchor {
	height: 10rpx;
}
.bar {
	display: flex;
	align-items: center;
	padding: 16rpx 24rpx;
	padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
	background-color: #ffffff;
	border-top: 1rpx solid #e6e6e6;
}
.input {
	flex: 1;
	height: 76rpx;
	padding: 0 24rpx;
	font-size: 30rpx;
	background-color: #f2f3f7;
	border-radius: 38rpx;
}
.btn {
	margin-left: 16rpx;
	width: 140rpx;
	height: 76rpx;
	line-height: 76rpx;
	font-size: 30rpx;
	color: #ffffff;
	background-color: #2979ff;
	border-radius: 38rpx;
	padding: 0;
}
.btn[disabled] {
	background-color: #b3ccff;
	color: #ffffff;
}
</style>
