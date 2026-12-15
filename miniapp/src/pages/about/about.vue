<template>
	<view class="page">
		<view class="placeholder">
			<text class="title">关于页</text>
			<text class="tip">下一步写项目说明 + GitHub 链接</text>
		</view>
	</view>
</template>

<script setup>
</script>

<style scoped>
.page {
	min-height: 100vh;
	background-color: #f5f6fa;
	padding: 30rpx;
}
.placeholder {
	margin-top: 200rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
}
.title {
	font-size: 40rpx;
	font-weight: 600;
	color: #333;
}
.tip {
	margin-top: 16rpx;
	font-size: 28rpx;
	color: #888;
}
</style>
