import requests
import json
import logging
import time
from config import (
    AI_PROVIDER,
    ZHIPU_API_KEY, ZHIPU_MODEL,
    QIANFAN_API_KEY, QIANFAN_SECRET_KEY, QIANFAN_MODEL,
    AI_TIMEOUT,
)

logger = logging.getLogger(__name__)
MAX_RETRIES = 3


# ===================== 智谱 AI =====================

ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def _call_zhipu(messages: list[dict]) -> str | None:
    """调用智谱 API（含自动重试）"""
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": ZHIPU_MODEL,
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 2048,
    }
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.post(ZHIPU_API_URL, headers=headers, json=payload, timeout=AI_TIMEOUT)
            if resp.status_code == 429:
                wait = attempt * 5
                logger.warning(f"智谱限流 (429)，{wait}s 后重试 ({attempt}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            if resp.status_code != 200:
                logger.error(f"智谱返回 {resp.status_code}: {resp.text[:300]}")
                return None
            result = resp.json()
            content = result["choices"][0]["message"]["content"]
            return content
        except requests.RequestException as e:
            logger.error(f"智谱请求失败 ({attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                time.sleep(attempt * 3)
    return None


# ===================== 百度千帆 =====================

QIANFAN_TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"
_qianfan_access_token = None
_qianfan_token_expires = 0


def _get_qianfan_token() -> str | None:
    """获取千帆 API access_token（自动缓存刷新）"""
    global _qianfan_access_token, _qianfan_token_expires
    if time.time() < _qianfan_token_expires and _qianfan_access_token:
        return _qianfan_access_token
    try:
        resp = requests.post(
            QIANFAN_TOKEN_URL,
            params={
                "grant_type": "client_credentials",
                "client_id": QIANFAN_API_KEY,
                "client_secret": QIANFAN_SECRET_KEY,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        _qianfan_access_token = data["access_token"]
        _qianfan_token_expires = time.time() + data.get("expires_in", 2592000) - 300  # 提前5分钟刷新
        logger.info("千帆 access_token 获取成功")
        return _qianfan_access_token
    except Exception as e:
        logger.error(f"千帆 access_token 获取失败: {e}")
        return None


def _call_qianfan(messages: list[dict]) -> str | None:
    """调用百度千帆 ERNIE 模型"""
    token = _get_qianfan_token()
    if not token:
        return None

    url = f"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{QIANFAN_MODEL}?access_token={token}"
    payload = {
        "messages": messages,
        "temperature": 0.8,
        "top_p": 0.8,
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.post(url, json=payload, timeout=AI_TIMEOUT)
            if resp.status_code == 429:
                wait = attempt * 5
                logger.warning(f"千帆限流 (429)，{wait}s 后重试 ({attempt}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            if resp.status_code != 200:
                logger.error(f"千帆返回 {resp.status_code}: {resp.text[:300]}")
                return None
            result = resp.json()
            # 千帆返回格式：{"result": "回复内容"}
            content = result.get("result")
            if not content:
                logger.error(f"千帆响应缺少 result 字段: {resp.text[:300]}")
                return None
            logger.info(f"千帆调用成功，tokens: {result.get('usage', {})}")
            return content
        except requests.RequestException as e:
            logger.error(f"千帆请求失败 ({attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                time.sleep(attempt * 3)
    return None


# ===================== 统一调用入口 =====================

def _call_ai(messages: list[dict]) -> str | None:
    """根据全局配置选择后端"""
    if AI_PROVIDER == "qianfan":
        logger.info(f"使用百度千帆 ({QIANFAN_MODEL})")
        return _call_qianfan(messages)
    else:
        logger.info(f"使用智谱 AI ({ZHIPU_MODEL})")
        return _call_zhipu(messages)


# ===================== 业务函数（共用） =====================


def analyze_single(title: str, hot_value: int) -> str:
    """对单条热搜进行深度分析"""
    prompt = f"""
你是一位资深的公众号内容创作者。请对以下微博热搜进行深度分析，要求：
- 简要概述事件背景
- 说明该事件引发关注的核心原因
- 给出一个独特的观点或思考角度
- 语言风格通俗易懂，适合大众阅读

热搜词：{title}
当前热度：{hot_value}
"""
    messages = [
        {"role": "user", "content": prompt.strip()},
    ]
    result = _call_ai(messages)
    if result:
        return result
    return f"（{title}：AI 分析暂时不可用，请稍后重试）"


def generate_article(analyses: list[str]) -> dict:
    """根据多条分析结果生成完整公众号文章"""
    combined = "\n\n---\n\n".join(
        f"### 分析 {i+1}\n{a}" for i, a in enumerate(analyses)
    )
    prompt = f"""
请根据以下几条热搜的分析内容，撰写一篇微信公众号文章。要求：
- 生成一个吸引眼球但不标题党的标题（15字以内）
- 开头有一段简短的引导语（50字左右）
- 每个热搜作为一个小章节，小标题自行拟定
- 结尾有一段总结性评论
- 全文语气轻松活泼，可适当使用表情符号

分析内容如下：
{combined}
"""
    messages = [
        {"role": "user", "content": prompt.strip()},
    ]
    result = _call_ai(messages)
    if result:
        lines = result.strip().split("\n")
        title = lines[0].strip("#").strip() if lines else "今日热点速递"
        if len(title) > 30:
            title = "今日热点速递"
        return {"title": title, "content_md": result}
    return {"title": "今日热点速递", "content_md": "# 今日热点速递\n\n内容生成失败，请稍后重试。"}
