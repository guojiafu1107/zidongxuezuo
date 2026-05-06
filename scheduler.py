import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()
_pipeline_func = None


def set_pipeline(func):
    """设置完整的流水线函数引用"""
    global _pipeline_func
    _pipeline_func = func


def _run_pipeline():
    """定时执行完整流水线"""
    if _pipeline_func:
        try:
            _pipeline_func()
            logger.info("定时流水线执行完成")
        except Exception as e:
            logger.error(f"定时流水线执行失败: {e}")
    else:
        logger.warning("流水线函数未设置")


def start_scheduler(interval_minutes: int = 30):
    """启动定时任务"""
    if scheduler.running:
        logger.info("调度器已在运行，跳过启动")
        return
    scheduler.add_job(
        func=_run_pipeline,
        trigger="interval",
        minutes=interval_minutes,
        id="hot_job",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"定时任务已启动，间隔 {interval_minutes} 分钟")


def stop_scheduler():
    """停止定时任务"""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("定时任务已停止")
