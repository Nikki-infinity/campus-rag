// campus-rag 压测：/api/chat（80%）+ /api/documents（20%）混合
//
// 常用跑法：
//   mock（本地、不花钱）：
//     k6 run -e VUS=50  -e DURATION=2m tests/load/rag_mixed.js
//     k6 run -e VUS=100 -e DURATION=2m tests/load/rag_mixed.js
//   mock（Agent 同款：20 并发 × 5 次）：
//     k6 run -e VUS=20 -e ITERATIONS=5 tests/load/rag_mixed.js
//   真实 LLM 小样本（先确保服务是真实模式，不是 LLM_MOCK）：
//     k6 run -e VUS=20 -e ITERATIONS=5 tests/load/rag_mixed.js
//
// 想启用阈值（不达标就退出码非 0）：加 -e ENFORCE_THRESHOLDS=1

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8000';
const VUS = Number(__ENV.VUS || 50);
const DURATION = __ENV.DURATION || '2m';
const ITERATIONS = Number(__ENV.ITERATIONS || 0);
const THINK_TIME = Number(__ENV.THINK_TIME || 0.1);

const QUESTIONS = [
	'考试作弊怎么处理？',
	'本科生转专业需要什么条件？',
	'图书馆借书逾期会怎么样？',
	'校园卡丢了怎么办？',
	'奖学金怎么申请？'
];

// 自定义指标：429 次数、token 总量、拒答次数、分端点延迟
const http429 = new Counter('http_429');
const tokensTotal = new Counter('tokens_total');
const promptTokens = new Counter('prompt_tokens');
const completionTokens = new Counter('completion_tokens');
const chatRefused = new Counter('chat_refused');
const chatDuration = new Trend('chat_duration_ms', true);
const documentsDuration = new Trend('documents_duration_ms', true);

const scenario = ITERATIONS > 0
	? { executor: 'per-vu-iterations', vus: VUS, iterations: ITERATIONS, maxDuration: '10m' }
	: { executor: 'constant-vus', vus: VUS, duration: DURATION };

export const options = {
	scenarios: { mixed: scenario },
	summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
	thresholds: __ENV.ENFORCE_THRESHOLDS === '1'
		? { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<800', 'p(99)<1500'] }
		: {}
};

export default function () {
	const roll = Math.random();

	if (roll < 0.8) {
		const question = QUESTIONS[Math.floor(Math.random() * QUESTIONS.length)];
		const res = http.post(
			`${BASE_URL}/api/chat`,
			JSON.stringify({ question, top_k: 5 }),
			{
				headers: { 'Content-Type': 'application/json' },
				tags: { endpoint: 'chat' },
				timeout: '120s'
			}
		);

		chatDuration.add(res.timings.duration);
		http429.add(res.status === 429 ? 1 : 0);

		let hasAnswer = false;
		let tokens = 0;
		let promptT = 0;
		let completionT = 0;
		try {
			const data = res.json();
			hasAnswer = !!(data && data.answer);
			if (data && data.usage) {
				tokens = data.usage.total_tokens || 0;
				promptT = data.usage.prompt_tokens || 0;
				completionT = data.usage.completion_tokens || 0;
			}
			if (data && data.refused) chatRefused.add(1);
		} catch (e) {
			hasAnswer = false;
		}
		tokensTotal.add(tokens);
		promptTokens.add(promptT);
		completionTokens.add(completionT);

		check(res, {
			'chat 返回 200': (r) => r.status === 200,
			'chat 有 answer': () => hasAnswer
		});
	} else {
		const res = http.get(`${BASE_URL}/api/documents`, {
			tags: { endpoint: 'documents' },
			timeout: '30s'
		});

		documentsDuration.add(res.timings.duration);
		http429.add(res.status === 429 ? 1 : 0);

		check(res, {
			'documents 返回 200': (r) => r.status === 200
		});
	}

	sleep(THINK_TIME);
}
