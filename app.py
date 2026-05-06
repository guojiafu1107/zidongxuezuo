import os
import logging
import threading
from flask import Flask, render_template, request, jsonify
from config import FLASK_SECRET_KEY, FETCH_INTERVAL_MINUTES
from models import init_db, save_trends, save_article, get_latest_trends, get_articles, get_article_by_id, get_article_count
from fetcher import fetch_top5
from analyzer import analyze_single, generate_article
from formatter import md_to_wechat_html
from scheduler import start_scheduler, set_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY

# 管道全局状态
_pipeline_running = False
_pipeline_done = False
_pipeline_error = None
_pipeline_lock = threading.Lock()


def full_pipeline_inner():
    """完整流水线内部逻辑（在线程中执行）"""
    global _pipeline_running, _pipeline_done, _pipeline_error
    _pipeline_running = True
    _pipeline_done = False
    _pipeline_error = None

    try:
        logger.info("===== 开始执行完整流水线 =====")
        trends = fetch_top5()
        if trends:
            save_trends(trends)
            analyses = []
            trend_ids = []
            for t in trends:
                logger.info(f"正在 AI 分析: {t['title']}")
                analysis = analyze_single(t["title"], t["hot_value"])
                analyses.append(analysis)
                trend_ids.append(t["rank"])
                logger.info(f"已完成分析: {t['title']}")

            logger.info("正在生成完整文章...")
            article = generate_article(analyses)
            content_html = md_to_wechat_html(article["content_md"])
            article_id = save_article(
                trend_ids=trend_ids,
                title=article["title"],
                content_md=article["content_md"],
                content_html=content_html,
            )
            logger.info(f"文章已生成，ID: {article_id}")
        else:
            logger.warning("未获取到热搜数据，跳过本次流水线")

        _pipeline_done = True
        logger.info("===== 流水线执行完成 =====")
    except Exception as e:
        _pipeline_error = str(e)
        logger.exception("流水线执行异常")
    finally:
        _pipeline_running = False


def full_pipeline():
    """全量流水线的调度入口（给 scheduler 使用）"""
    if not _pipeline_lock.acquire(blocking=False):
        logger.warning("流水线已在运行，跳过本次定时触发")
        return
    try:
        full_pipeline_inner()
    finally:
        _pipeline_lock.release()


set_pipeline(full_pipeline)


@app.before_request
def _init_on_startup():
    if not hasattr(app, "_initialized"):
        init_db()
        start_scheduler(FETCH_INTERVAL_MINUTES)
        app._initialized = True


@app.route("/")
def dashboard():
    trends = get_latest_trends(5)
    return render_template("dashboard.html", trends=trends, interval=FETCH_INTERVAL_MINUTES)


@app.route("/articles")
def article_list():
    page = request.args.get("page", 1, type=int)
    articles = get_articles(page=page)
    total = get_article_count()
    return render_template(
        "article_list.html", articles=articles, page=page, total=total, per_page=20,
    )


@app.route("/article/<int:article_id>")
def article_detail(article_id: int):
    article = get_article_by_id(article_id)
    if not article:
        return render_template("404.html"), 404
    return render_template("article.html", article=article)


def _run_pipeline_thread():
    """在后台线程中执行流水线"""
    try:
        full_pipeline_inner()
    finally:
        _pipeline_lock.release()


@app.route("/api/manual-fetch", methods=["POST"])
def manual_fetch():
    """手动触发：启动后台线程并立即返回"""
    if not _pipeline_lock.acquire(blocking=False):
        return jsonify({
            "success": False,
            "message": "已有流水线正在执行，请稍后再试",
        }), 429
    t = threading.Thread(target=_run_pipeline_thread, daemon=True)
    t.start()
    return jsonify({"success": True, "message": "流水线已启动"})


@app.route("/api/pipeline-status", methods=["GET"])
def api_pipeline_status():
    return jsonify({
        "running": _pipeline_running,
        "done": _pipeline_done,
        "error": _pipeline_error,
    })


@app.route("/api/latest-trends", methods=["GET"])
def api_latest_trends():
    trends = get_latest_trends(5)
    return jsonify([dict(t) for t in trends])


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(_):
    return render_template("500.html"), 500


def run_app():
    os.makedirs("data", exist_ok=True)
    init_db()
    start_scheduler(FETCH_INTERVAL_MINUTES)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)


if __name__ == "__main__":
    run_app()
