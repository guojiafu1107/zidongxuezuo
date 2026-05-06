import os
from dotenv import load_dotenv

load_dotenv()

# --- AI 提供商选择 ---
# 可选值: "zhipu" 或 "qianfan"
AI_PROVIDER = os.getenv("AI_PROVIDER", "zhipu")

# --- 智谱 AI (默认) ---
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "your-key-here")
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4.7-flash")

# --- 百度千帆 ---
# API Key 和 Secret Key（在千帆控制台 -> 应用接入 中获取）
QIANFAN_API_KEY = os.getenv("QIANFAN_API_KEY", "your-qianfan-api-key")
QIANFAN_SECRET_KEY = os.getenv("QIANFAN_SECRET_KEY", "your-qianfan-secret-key")
# 模型名称：ernie-3.5-8k 有免费额度
QIANFAN_MODEL = os.getenv("QIANFAN_MODEL", "ernie-3.5-8k")

# --- 通用 ---
DATABASE_URI = os.getenv("DATABASE_URI", "sqlite:///data/app.db")
FETCH_INTERVAL_MINUTES = int(os.getenv("FETCH_INTERVAL", "30"))
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-prod")
AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "90"))
