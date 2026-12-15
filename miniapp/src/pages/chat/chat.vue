<template>
	<view class="page">
		<view class="top-bar">
			<text class="top-title">校园问答</text>
			<text class="new-btn" @click="newChat">＋ 新对话</text>
		</view>
		<scroll-view class="msg-list" scroll-y :scroll-into-view="lastId">
			<view
				v-for="m in messages"
				:key="m.id"
				:id="'msg-' + m.id"
				class="msg-row"
				:class="m.role"
			>
				<view class="msg-col">
					<view class="bubble">
						<text class="msg-text">{{ m.content || (m.role === 'assistant' ? '检索中…' : '') }}</text>
					</view>
					<view v-if="!m.refused && m.sources && m.sources.length" class="citations">
						<text
							v-for="(s, i) in m.sources"
							:key="i"
							class="cite-chip"
							@click="showSource(s)"
						>第 {{ s.page }} 页 · {{ s.score }}</text>
					</view>
				</view>
			</view>
			<view class="bottom-anchor" id="bottom-anchor"></view>
		</scroll-view>

		<view class="input-bar">
			<input
				class="input"
				v-model="question"
				placeholder="问点什么…"
				confirm-type="send"
				@confirm="send"
			/>
			<button class="send-btn" :disabled="!question.trim() || sending" @click="send">发送</button>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { askStream } from '../../api/rag'
import {
	createSession,
	getActiveId,
	loadSessions,
	saveSessionMessages
} from '../../utils/history'

const GREETING = '你好，我是校园问答助手。可以问我培养方案、选课、学籍相关规定。'

const messages = ref([])
const question = ref('')
const sending = ref(false)
const lastId = ref('')
const sessionId = ref('')

let nextId = Date.now()

function greetingMsg() {
	return { id: nextId++, role: 'assistant', content: GREETING }
}

function loadActive() {
	const sessions = loadSessions()
	let session = sessions.find((s) => s.id === getActiveId())

	if (!session) {
		session = createSession()
		session.messages = [greetingMsg()]
		saveSessionMessages(session.id, session.messages)
	}

	sessionId.value = session.id
	messages.value = session.messages.length ? session.messages : [greetingMsg()]
	scrollToBottom()
}

onShow(loadActive)

function persist() {
	if (!sessionId.value) return
	saveSessionMessages(sessionId.value, messages.value)
}

function newChat() {
	const session = createSession()
	sessionId.value = session.id
	messages.value = [greetingMsg()]
	persist()
	scrollToBottom()
}

function scrollToBottom() {
	lastId.value = ''
	setTimeout(() => {
		lastId.value = 'bottom-anchor'
	}, 30)
}

async function send() {
	const text = question.value.trim()
	if (!text || sending.value) return

	messages.value.push({ id: nextId++, role: 'user', content: text })
	question.value = ''

	// 先放一条空的助手消息，流式过程中不断往里追加
	messages.value.push({
		id: nextId++,
		role: 'assistant',
		content: '',
		refused: false,
		sources: []
	})
	const idx = messages.value.length - 1
	persist()
	scrollToBottom()

	sending.value = true
	try {
		await askStream(text, (event) => {
			const m = messages.value[idx]
			if (event.type === 'sources') {
				m.sources = event.sources || []
			} else if (event.type === 'delta') {
				m.content += event.text
				scrollToBottom()
			} else if (event.type === 'error') {
				m.content += '\n[错误] ' + event.message
			} else if (event.type === 'done') {
				m.refused = !!event.refused
				if (m.refused) m.sources = []
			}
		})
	} catch (err) {
		messages.value[idx].content = '请求失败了：' + err.message
	} finally {
		sending.value = false
		persist()
		scrollToBottom()
	}
}

function showSource(source) {
	uni.showModal({
		title: '引用来源',
		content: `${source.doc}\n第 ${source.page} 页\n相似度 ${source.score}`,
		showCancel: false
	})
}
</script>

<style scoped>
.page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	background-color: #f5f6fa;
}

.top-bar {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 16rpx 24rpx;
	background-color: #ffffff;
	border-bottom: 1rpx solid #e6e6e6;
}

.top-title {
	font-size: 28rpx;
	color: #888888;
}

.new-btn {
	font-size: 26rpx;
	color: #2979ff;
}

.msg-list {
	flex: 1;
	min-height: 0;
	padding: 24rpx;
	box-sizing: border-box;
}

.msg-row {
	display: flex;
	margin-bottom: 24rpx;
}

.msg-row.user {
	justify-content: flex-end;
}

.msg-row.assistant {
	justify-content: flex-start;
}

.msg-col {
	max-width: 76%;
	display: flex;
	flex-direction: column;
}

.user .msg-col {
	align-items: flex-end;
}

.bubble {
	padding: 20rpx 26rpx;
	border-radius: 20rpx;
}

.user .bubble {
	background-color: #2979ff;
	border-top-right-radius: 6rpx;
}

.assistant .bubble {
	background-color: #ffffff;
	border-top-left-radius: 6rpx;
}

.msg-text {
	font-size: 30rpx;
	line-height: 1.6;
}

.user .msg-text {
	color: #ffffff;
}

.assistant .msg-text {
	color: #333333;
}

.citations {
	display: flex;
	flex-wrap: wrap;
	margin-top: 10rpx;
}

.cite-chip {
	font-size: 22rpx;
	color: #2979ff;
	background-color: #e8f0ff;
	padding: 6rpx 16rpx;
	border-radius: 20rpx;
	margin-right: 10rpx;
	margin-bottom: 6rpx;
}

.bottom-anchor {
	height: 10rpx;
}

.input-bar {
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

.send-btn {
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

.send-btn[disabled] {
	background-color: #b3ccff;
	color: #ffffff;
}
</style>
