"""
硅基军团内容中台 - 总控制器
7x24 小时轮询飞书，自动调度 Agent 执行任务
"""
import os
import sys
import time
import logging
import traceback
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 尝试导入截图库
try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False
    print("⚠️ pyautogui 未安装，截图功能不可用")

# ============ 配置 ============

LOG_DIR = os.path.expanduser("~/SiliconLegion/logs")
os.makedirs(LOG_DIR, exist_ok=True)

# 日志配置
LOG_FILE = os.path.join(LOG_DIR, "system.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("MainController")

# 轮询间隔（秒）
POLL_INTERVAL = 60

# ============ 辅助函数 ============


def take_snapshot(error_msg: str = ""):
    """
    截图留证 - 当系统崩溃时调用
    """
    if not PYAUTOGUI_AVAILABLE:
        logger.warning(f"📸 截图跳过 (pyautogui 不可用): {error_msg}")
        return
    
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(LOG_DIR, f"CRASH_{timestamp}.png")
        pyautogui.screenshot(filename)
        logger.error(f"📸 已截图保存: {filename} | 原因: {error_msg}")
    except Exception as e:
        logger.error(f"❌ 截图失败: {e}")


def log_system_status():
    """记录系统状态"""
    logger.info("=" * 60)
    logger.info("🔥 硅基军团内容中台 (Silicon Legion OS) 启动")
    logger.info(f"📅 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"📁 日志目录: {LOG_DIR}")
    logger.info(f"⏱️ 轮询间隔: {POLL_INTERVAL} 秒")
    logger.info("=" * 60)


# ============ 主程序 ============


def main():
    """主循环 - 不死鸟"""
    log_system_status()
    
    # 初始化组件
    try:
        from core.feishu_client import FeishuClient
        from agents.agent_02_writer import Agent02Writer
        
        feishu = FeishuClient()
        agent_02 = Agent02Writer()
        
        logger.info("✅ 核心组件初始化成功")
        logger.info("  - FeishuClient: OK")
        logger.info("  - Agent02Writer: OK")
        
    except Exception as e:
        logger.critical(f"❌ 启动失败: {e}")
        logger.critical(traceback.format_exc())
        take_snapshot(f"启动失败: {e}")
        return
    
    # 死循环
    cycle_count = 0
    
    try:
        while True:
            cycle_count += 1
            logger.info(f"💓 心跳 #{cycle_count}: 正在扫描任务...")
            
            try:
                # ========== 调度 Agent 02: 编剧 ==========
                pending_tasks = feishu.get_pending_tasks()
                
                if pending_tasks:
                    logger.info(f"👀 发现 {len(pending_tasks)} 个待写稿任务，唤醒 Agent 02...")
                    
                    for task in pending_tasks:
                        task_id = task.get("record_id", "unknown")
                        title = task.get("fields", {}).get("选题标题", "无标题")
                        
                        logger.info(f"📝 处理任务: {title} ({task_id})")
                        
                        result = agent_02.run(task)
                        
                        if result:
                            logger.info(f"✅ 任务完成: {title}")
                        else:
                            logger.warning(f"⚠️ 任务被跳过: {title} (详见 Agent02 日志)")
                        
                        # 任务间隔，防止 API 限流
                        time.sleep(3)
                else:
                    logger.info("💤 无待写稿任务，休眠中...")
                
                # ========== 未来扩展 ==========
                # run_agent_01()  # 调度捕手
                # run_agent_06()  # 调度蚁小二
                
            except Exception as e:
                logger.error(f"💥 本轮执行异常: {e}")
                logger.error(traceback.format_exc())
                take_snapshot(f"执行异常: {e}")
            
            # 休眠等待下一轮
            logger.info(f"😴 休眠 {POLL_INTERVAL} 秒...")
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        logger.info("👋 用户手动停止 (Ctrl+C)")
    except Exception as e:
        logger.critical(f"💥 主循环崩溃: {e}")
        logger.critical(traceback.format_exc())
        take_snapshot(f"主循环崩溃: {e}")
    finally:
        logger.info("👋 程序退出")
        logger.info(f"📜 运行日志已保存至: {LOG_FILE}")


# ============ 快捷测试入口 ============


def test_once():
    """单次测试模式（不进入死循环）"""
    print("=" * 60)
    print("🧪 单次测试模式")
    print("=" * 60)
    
    try:
        from core.feishu_client import FeishuClient
        from agents.agent_02_writer import Agent02Writer
        
        feishu = FeishuClient()
        agent_02 = Agent02Writer()
        
        # 扫描任务
        tasks = feishu.get_pending_tasks()
        
        if not tasks:
            print("✅ 没有待写稿的任务")
            return
        
        print(f"📋 发现 {len(tasks)} 个待写稿任务")
        
        success = 0
        for task in tasks:
            if agent_02.run(task):
                success += 1
        
        print(f"\n🎉 完成！成功 {success}/{len(tasks)} 个任务")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    # 判断运行模式
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_once()
    else:
        main()
