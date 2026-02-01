# task_queue.py - 任务队列管理器
# 基于 SQLite 的持久化队列，支持优先级

import sqlite3
import json
import os
from datetime import datetime
from enum import Enum

# 队列数据库路径
QUEUE_DB = os.path.expanduser("~/.openclaw/workspace/memory/task_queue.db")


class Priority(Enum):
    HIGH = 1    # 用户指令
    MEDIUM = 2  # 常规任务
    LOW = 3     # Cron 任务


class JobQueue:
    """基于 SQLite 的持久化任务队列"""
    
    def __init__(self, db_path=QUEUE_DB):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_type TEXT NOT NULL,
                payload TEXT,
                priority INTEGER DEFAULT 2,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                started_at TEXT,
                completed_at TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def enqueue(self, task_type, payload=None, priority=Priority.MEDIUM):
        """
        入队
        
        Args:
            task_type: 任务类型（如 'daily_review', 'user_message'）
            payload: 任务数据（dict/list，会被 JSON 序列化）
            priority: 优先级（1=高，2=中，3=低）
        
        Returns:
            int: 任务 ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        payload_json = json.dumps(payload, ensure_ascii=False) if payload else "{}"
        created_at = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT INTO jobs (task_type, payload, priority, status, created_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (task_type, payload_json, priority.value, 'pending', created_at))
        
        job_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return job_id
    
    def dequeue(self):
        """
        出队（按优先级，高优先先出）
        
        Returns:
            dict: 任务信息或 None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 按优先级取任务
        cursor.execute('''
            SELECT id, task_type, payload, priority, created_at
            FROM jobs
            WHERE status = 'pending'
            ORDER BY priority ASC, created_at ASC
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        
        if row:
            job_id, task_type, payload, priority, created_at = row
            # 标记为执行中
            cursor.execute('''
                UPDATE jobs SET status = 'running', started_at = ?
                WHERE id = ?
            ''', (datetime.now().isoformat(), job_id))
            conn.commit()
            
            result = {
                'id': job_id,
                'task_type': task_type,
                'payload': json.loads(payload) if payload else {},
                'priority': priority,
                'created_at': created_at
            }
        else:
            result = None
        
        conn.close()
        return result
    
    def complete(self, job_id, status='completed'):
        """标记任务完成"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE jobs SET status = ?, completed_at = ?
            WHERE id = ?
        ''', (status, datetime.now().isoformat(), job_id))
        conn.commit()
        conn.close()
    
    def peek(self):
        """查看当前任务（不弹出）"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, task_type, payload, priority, status, created_at
            FROM jobs
            WHERE status = 'pending'
            ORDER BY priority ASC, created_at ASC
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'task_type': row[1],
                'payload': json.loads(row[2]) if row[2] else {},
                'priority': row[3],
                'status': row[4],
                'created_at': row[5]
            }
        return None
    
    def stats(self):
        """队列统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT status, COUNT(*) FROM jobs GROUP BY status
        ''')
        stats = dict(cursor.fetchall())
        
        cursor.execute('SELECT COUNT(*) FROM jobs WHERE status = "pending" AND priority = 1')
        high_priority = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total': sum(stats.values()),
            'pending': stats.get('pending', 0),
            'running': stats.get('running', 0),
            'completed': stats.get('completed', 0),
            'high_priority_pending': high_priority
        }
    
    def clear_completed(self, before_days=7):
        """清理已完成的历史任务"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM jobs 
            WHERE status = 'completed' 
            AND completed_at < datetime('now', '-{} days')
        '''.format(before_days))
        
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        
        return deleted


if __name__ == "__main__":
    # 测试
    q = JobQueue()
    
    print("=== JobQueue Test ===")
    
    # 入队测试
    q.enqueue('cron_daily_review', {'time': '01:00'}, Priority.LOW)
    q.enqueue('user_message', {'content': 'hello'}, Priority.HIGH)
    q.enqueue('cron_self_check', {'time': '08:00'}, Priority.LOW)
    
    print(f"Stats: {q.stats()}")
    
    # 出队测试
    print("\nDequeue order (should be HIGH first):")
    while True:
        job = q.dequeue()
        if not job:
            break
        print(f"  - [{job['priority']}] {job['task_type']}: {job['payload']}")
        q.complete(job['id'])
    
    print(f"\nFinal stats: {q.stats()}")
