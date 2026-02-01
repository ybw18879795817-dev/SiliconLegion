#!/usr/bin/env python3
# test_task_queue.py - 任务队列验证脚本
# 测试优先级和消费者模式

import sys
import time
import threading
sys.path.insert(0, '/Users/darwindylan1haoji/SiliconLegion/src/infrastructure')

from task_queue import JobQueue, Priority

print("=" * 60)
print("Task Queue Verification")
print("=" * 60)

# 1. 测试入队顺序
print("\n[1] 测试入队顺序（应该先处理高优先级）")

queue = JobQueue()

# 模拟入队
queue.enqueue('cron_daily_review', {'time': '01:00'}, Priority.LOW)
queue.enqueue('user_message', {'content': 'hello'}, Priority.HIGH)
queue.enqueue('cron_self_check', {'time': '08:00'}, Priority.LOW)
queue.enqueue('urgent_command', {'cmd': 'restart'}, Priority.HIGH)
queue.enqueue('cron_backup', {}, Priority.LOW)

print(f"   Stats: {queue.stats()}")
print("   Enqueued: LOW, HIGH, LOW, HIGH, LOW")

# 2. 测试出队顺序
print("\n[2] 测试出队顺序（应该 HIGH 先出）")

results = []
for _ in range(5):
    job = queue.dequeue()
    if job:
        results.append((job['priority'], job['task_type']))
        queue.complete(job['id'])
    else:
        break

print("   Dequeue order:")
for p, t in results:
    print(f"      [{p}] {t}")

# 验证顺序
expected = [1, 1, 3, 3, 3]  # HIGH, HIGH, LOW, LOW, LOW
actual = [p for p, t in results]
assert actual == expected, f"顺序错误! expected {expected}, got {actual}"
print("   ✅ 优先级顺序正确!")

# 3. 测试 Worker 模式
print("\n[3] 测试 Worker 消费者模式")

executed = []
queue2 = JobQueue()

def worker():
    for _ in range(3):
        job = queue2.dequeue()
        if job:
            executed.append(job['task_type'])
            queue2.complete(job['id'])
        else:
            time.sleep(0.1)

# 入队
queue2.enqueue('task_a', {}, Priority.LOW)
queue2.enqueue('task_b', {}, Priority.HIGH)
queue2.enqueue('task_c', {}, Priority.MEDIUM)

# 启动 Worker
thread = threading.Thread(target=worker)
thread.start()
thread.join(timeout=2)

print(f"   Executed: {executed}")
assert 'task_b' in executed[0], "HIGH 优先级应该先执行"
print("   ✅ Worker 模式正常!")

# 4. 统计测试
print("\n[4] 队列统计")
stats = queue.stats()
print(f"   Total: {stats['total']}")
print(f"   Pending: {stats['pending']}")
print(f"   Running: {stats['running']}")
print(f"   Completed: {stats['completed']}")

print("\n" + "=" * 60)
print("✅ All Tests Passed!")
print("=" * 60)
