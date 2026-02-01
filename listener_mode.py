"""
硅基军团 - 任务队列监听器
改造后：接收消息 -> 入队 -> 后台 Worker 循环消费任务
"""
import os
import sys
import time
import threading
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "src" / "infrastructure"))

from core.feishu_client import FeishuClient
from agents.agent_02_writer import Agent02Writer
from task_queue import JobQueue, Priority

# 配置
POLL_INTERVAL = 10  # 每 10 秒检查一次飞书
WORKER_INTERVAL = 1  # Worker 每 1 秒检查队列
LOG_DIR = os.path.expanduser("~/SiliconLegion/logs")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "listener.log"), encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("Listener")


class TaskExecutor:
    """任务执行器"""
    
    def __init__(self):
        self.feishu = FeishuClient()
        self.agent_02 = Agent02Writer()
    
    def execute(self, task_type, payload):
        """执行任务"""
        logger.info(f"🔧 执行任务: {task_type}")
        
        if task_type == 'feishu_task':
            # 飞书任务
            task_id = payload.get('record_id')
            task = payload.get('task_data', {})
            
            if self.agent_02.run(task):
                logger.info(f"✅ 飞书任务完成: {task_id}")
                return True
            else:
                logger.warning(f"⚠️ 飞书任务失败: {task_id}")
                return False
        
        elif task_type == 'daily_review':
            # 每日复盘
            logger.info("📊 执行每日复盘...")
            # 调用复盘脚本
            return True
        
        elif task_type == 'daily_self_check':
            # 每日自检
            logger.info("🛡️ 执行每日自检...")
            # 调用自检脚本
            return True
        
        else:
            logger.warning(f"⚠️ 未知任务类型: {task_type}")
            return False


class ListenerWithQueue:
    """带队列的监听器（消费者模式）"""
    
    def __init__(self):
        self.queue = JobQueue()
        self.executor = TaskExecutor()
        self.running = False
        self.worker_thread = None
    
    def start_worker(self):
        """启动后台 Worker 循环"""
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        logger.info("👷 Worker 线程已启动")
    
    def stop_worker(self):
        """停止 Worker"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        logger.info("👷 Worker 线程已停止")
    
    def _worker_loop(self):
        """Worker 主循环（消费者）"""
        logger.info("🔄 Worker 循环启动")
        
        while self.running:
            try:
                # 检查队列
                job = self.queue.dequeue()
                
                if job:
                    logger.info(f"📦 取到任务: {job['task_type']}")
                    
                    # 执行任务
                    success = self.executor.execute(job['task_type'], job['payload'])
                    
                    # 标记完成
                    self.queue.complete(job['id'], 'completed' if success else 'failed')
                    
                else:
                    # 队列空，休眠
                    time.sleep(WORKER_INTERVAL)
                    
            except Exception as e:
                logger.error(f"💥 Worker 异常: {e}")
                time.sleep(5)  # 异常时延长休眠
    
    def enqueue_feishu_task(self, task):
        """将飞书任务入队（高优先级）"""
        job_id = self.queue.enqueue(
            task_type='feishu_task',
            payload={
                'record_id': task.get('record_id'),
                'task_data': task
            },
            priority=Priority.HIGH
        )
        logger.info(f"📥 飞书任务已入队: {job_id}")
        return job_id
    
    def enqueue_cron_task(self, task_type, payload):
        """将 Cron 任务入队（低优先级）"""
        job_id = self.queue.enqueue(
            task_type=task_type,
            payload=payload,
            priority=Priority.LOW
        )
        logger.info(f"📥 Cron 任务已入队: {job_id}")
        return job_id
    
    def run(self):
        """主循环：监听飞书状态，入队"""
        self.start_worker()
        
        logger.info("🎧 带队列的监听器启动")
        logger.info("📡 等待飞书状态变更...")
        
        processed_ids = set()
        
        try:
            while True:
                try:
                    # 获取待写稿任务
                    tasks = self.feishu.get_pending_tasks()
                    
                    for task in tasks:
                        task_id = task.get("record_id")
                        
                        # 只处理新任务
                        if task_id not in processed_ids:
                            logger.info(f"🚀 检测到新任务: {task_id}")
                            self.enqueue_feishu_task(task)
                            processed_ids.add(task_id)
                        
                        time.sleep(1)
                    
                    if not tasks:
                        logger.debug("💤 检查中... 无新任务")
                    
                except Exception as e:
                    logger.error(f"💥 检查异常: {e}")
                
                time.sleep(POLL_INTERVAL)
                
        except KeyboardInterrupt:
            logger.info("👋 监听器已停止")
        finally:
            self.stop_worker()


def main():
    listener = ListenerWithQueue()
    listener.run()


if __name__ == "__main__":
    main()
