#!/usr/bin/env python3
# worker.py - 消费者守护进程
# 死循环：从队列取任务 -> 路由分发 -> 执行

import sys
import time
import threading
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from infrastructure.task_queue import JobQueue, Priority

# 配置
WORKER_INTERVAL = 1  # 每 1 秒检查队列
LOG_DIR = Path.home() / "SiliconLegion" / "logs"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] Worker: %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "worker.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("Worker")


class TaskRouter:
    """任务路由分发器"""
    
    # 任务类型 -> 处理函数映射
    HANDLERS = {}
    
    @classmethod
    def register(cls, task_type):
        """装饰器：注册任务处理器"""
        def decorator(func):
            cls.HANDLERS[task_type] = func
            return func
        return decorator
    
    @classmethod
    def dispatch(cls, task_type, payload):
        """分发任务"""
        handler = cls.HANDLERS.get(task_type)
        if handler:
            return handler(payload)
        else:
            logger.warning(f"⚠️ 无处理器: {task_type}")
            return False


# === 任务处理器注册 ===

@TaskRouter.register('daily_review')
def handle_daily_review(payload):
    """每日复盘"""
    logger.info("📊 执行每日复盘...")
    try:
        scripts_dir = str(Path.home() / "SiliconLegion" / "scripts")
        sys.path.insert(0, scripts_dir)
        
        # 动态导入并执行
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "daily_reflection", 
            str(Path.home() / "SiliconLegion" / "scripts" / "daily-reflection.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # 调用主函数
        module.init_report()
        return True
    except Exception as e:
        logger.error(f"❌ 复盘失败: {e}")
        return False


@TaskRouter.register('daily_self_check')
def handle_daily_self_check(payload):
    """每日自检"""
    logger.info("🛡️ 执行每日自检...")
    try:
        scripts_dir = str(Path.home() / "SiliconLegion" / "scripts")
        sys.path.insert(0, scripts_dir)
        
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "daily_self_check",
            str(Path.home() / "SiliconLegion" / "scripts" / "daily-self-check.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        module.main()  # 函数名是 main
        return True
    except Exception as e:
        logger.error(f"❌ 自检失败: {e}")
        return False


@TaskRouter.register('daily_recommend')
def handle_daily_recommend(payload):
    """每日推荐"""
    logger.info("📦 执行每日推荐...")
    try:
        sys.path.insert(0, str(Path.home() / "SiliconLegion" / "scripts"))
        from daily_recommend import main
        main()
        return True
    except Exception as e:
        logger.error(f"❌ 推荐失败: {e}")
        return False


@TaskRouter.register('context_monitor')
def handle_context_monitor(payload):
    """上下文监控"""
    try:
        sys.path.insert(0, str(Path.home() / "SiliconLegion" / "scripts"))
        from context_monitor import main
        main()
        return True
    except Exception as e:
        logger.error(f"❌ 监控失败: {e}")
        return False


@TaskRouter.register('workspace_backup')
def handle_workspace_backup(payload):
    """工作目录备份"""
    logger.info("💾 执行工作目录备份...")
    try:
        import subprocess
        result = subprocess.run(
            ["bash", str(Path.home() / "SiliconLegion" / "scripts" / "workspace-backup.sh")],
            capture_output=True,
            timeout=300
        )
        return result.returncode == 0
    except Exception as e:
        logger.error(f"❌ 备份失败: {e}")
        return False


@TaskRouter.register('encrypted_backup')
def handle_encrypted_backup(payload):
    """加密备份"""
    logger.info("🔐 执行加密备份...")
    try:
        import subprocess
        result = subprocess.run(
            ["bash", str(Path.home() / "SiliconLegion" / "scripts" / "encrypted-backup.sh")],
            capture_output=True,
            timeout=300
        )
        return result.returncode == 0
    except Exception as e:
        logger.error(f"❌ 加密备份失败: {e}")
        return False


@TaskRouter.register('feishu_task')
def handle_feishu_task(payload):
    """飞书任务"""
    logger.info(f"📨 执行飞书任务: {payload.get('record_id')}")
    try:
        sys.path.insert(0, str(Path.home() / "SiliconLegion"))
        from agents.agent_02_writer import Agent02Writer
        agent = Agent02Writer()
        task_data = payload.get('task_data', {})
        return agent.run(task_data)
    except Exception as e:
        logger.error(f"❌ 飞书任务失败: {e}")
        return False


class Worker:
    """Worker 守护进程"""
    
    def __init__(self):
        self.queue = JobQueue()
        self.running = False
        self.thread = None
    
    def start(self):
        """启动 Worker"""
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        logger.info("👷 Worker 守护进程已启动")
    
    def stop(self):
        """停止 Worker"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("👷 Worker 守护进程已停止")
    
    def _loop(self):
        """主循环"""
        logger.info("🔄 Worker 循环启动")
        
        while self.running:
            try:
                job = self.queue.dequeue()
                
                if job:
                    logger.info(f"📦 取任务: {job['task_type']}")
                    
                    # 路由分发
                    success = TaskRouter.dispatch(job['task_type'], job['payload'])
                    
                    # 标记完成
                    self.queue.complete(job['id'], 'completed' if success else 'failed')
                    
                    status = "✅" if success else "❌"
                    logger.info(f"{status} 任务完成: {job['task_type']}")
                else:
                    time.sleep(WORKER_INTERVAL)
                    
            except Exception as e:
                logger.error(f"💥 Worker 异常: {e}")
                time.sleep(5)


def main():
    """直接运行 Worker"""
    worker = Worker()
    
    try:
        worker.start()
        
        # 保持运行
        while True:
            time.sleep(10)
            
    except KeyboardInterrupt:
        logger.info("👋 收到中断信号")
    finally:
        worker.stop()


if __name__ == "__main__":
    main()
