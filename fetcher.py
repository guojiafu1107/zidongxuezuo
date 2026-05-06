import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

WEIBO_HOT_SEARCH_URL = "https://weibo.com/ajax/side/hotSearch"
REQUEST_TIMEOUT = 10


def fetch_top5() -> list[dict]:
    """
    抓取微博热搜前5条
    返回格式：[{'rank':1, 'title':'...', 'hot_value':123456, 'timestamp':datetime}, ...]
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; SM-S9080) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.6099.230 Mobile Safari/537.36"
        ),
        "Referer": "https://weibo.com/",
    }
    try:
        resp = requests.get(
            WEIBO_HOT_SEARCH_URL,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        realtime = data.get("data", {}).get("realtime", [])
        top5 = realtime[:5]
        now = datetime.now()
        result = []
        for i, item in enumerate(top5):
            raw_hot = item.get("raw_hot") or item.get("num") or 0
            result.append({
                "rank": i + 1,
                "title": item.get("word", ""),
                "hot_value": raw_hot,
                "timestamp": now,
            })
        logger.info(f"成功抓取 {len(result)} 条热搜")
        return result
    except requests.RequestException as e:
        logger.error(f"抓取热搜失败 - 网络错误: {e}")
    except (ValueError, KeyError, TypeError) as e:
        logger.error(f"抓取热搜失败 - 解析错误: {e}")
    return []
