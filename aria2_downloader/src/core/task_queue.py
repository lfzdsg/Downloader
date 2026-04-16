"""
任务队列模块
管理下载任务的排队和优先级
"""

import heapq
import logging
import threading
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import IntEnum

logger = logging.getLogger(__name__)


class TaskPriority(IntEnum):
    """任务优先级"""
    LOW = 0      # 低优先级
    NORMAL = 1   # 正常优先级（默认）
    HIGH = 2     # 高优先级
    URGENT = 3   # 紧急优先级


@dataclass(order=True)
class QueuedTask:
    """队列中的任务"""
    priority: int           # 优先级（数值越小优先级越高，使用负值实现最大堆）
    added_time: float       # 添加时间
    task_id: str = field(compare=False)  # 任务ID（不参与比较）
    retry_count: int = field(default=0, compare=False)  # 重试次数


class TaskQueue:
    """任务队列"""

    def __init__(self):
        """初始化任务队列"""
        self._queue: List[Tuple[int, float, str]] = []  # 最小堆（优先级，时间，任务ID）
        self._task_info: Dict[str, QueuedTask] = {}     # 任务信息映射
        self._lock = threading.RLock()                  # 线程锁
        self._max_retries = 3                           # 最大重试次数
        
        logger.info("任务队列初始化完成")

    def add_task(self, task_id: str, priority: Union[TaskPriority, int] = TaskPriority.NORMAL) -> bool:
        """
        添加任务到队列

        Args:
            task_id: 任务ID
            priority: 任务优先级

        Returns:
            bool: 添加是否成功
        """
        with self._lock:
            if task_id in self._task_info:
                logger.warning(f"任务已存在: {task_id}")
                return False

            # 创建队列任务
            import time
            try:
                priority = TaskPriority(priority)
            except ValueError:
                logger.warning(f"Invalid task priority {priority}, using NORMAL")
                priority = TaskPriority.NORMAL

            queued_task = QueuedTask(
                priority=-priority.value,  # 使用负值实现最大堆
                added_time=time.time(),
                task_id=task_id,
            )
            
            # 添加到堆
            heapq.heappush(self._queue, (queued_task.priority, queued_task.added_time, task_id))
            self._task_info[task_id] = queued_task
            
            logger.debug(f"添加任务到队列: {task_id} (优先级: {priority.name})")
            return True

    def get_next_task(self) -> Optional[str]:
        """
        获取下一个要处理的任务

        Returns:
            Optional[str]: 任务ID，队列为空时返回None
        """
        with self._lock:
            if not self._queue:
                return None
            
            # 获取优先级最高的任务
            _, _, task_id = heapq.heappop(self._queue)
            
            if task_id in self._task_info:
                # 从任务信息中移除
                del self._task_info[task_id]
                logger.debug(f"从队列获取任务: {task_id}")
                return task_id
            
            return None

    def remove_task(self, task_id: str) -> bool:
        """
        从队列中移除任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 移除是否成功
        """
        with self._lock:
            if task_id not in self._task_info:
                return False
            
            # 标记任务为已移除（实际从堆中移除需要重建）
            del self._task_info[task_id]
            
            # 重建堆（移除已删除的任务）
            new_queue = []
            for priority, added_time, tid in self._queue:
                if tid in self._task_info:
                    heapq.heappush(new_queue, (priority, added_time, tid))
            
            self._queue = new_queue
            heapq.heapify(self._queue)
            
            logger.debug(f"从队列移除任务: {task_id}")
            return True

    def requeue_task(self, task_id: str, increment_retry: bool = True) -> bool:
        """
        重新排队任务（用于重试）

        Args:
            task_id: 任务ID
            increment_retry: 是否增加重试计数

        Returns:
            bool: 重新排队是否成功
        """
        with self._lock:
            if task_id not in self._task_info:
                logger.warning(f"任务不存在，无法重新排队: {task_id}")
                return False
            
            task = self._task_info[task_id]
            
            # 检查重试次数
            if increment_retry:
                task.retry_count += 1
                
                if task.retry_count >= self._max_retries:
                    logger.warning(f"任务达到最大重试次数: {task_id}")
                    self.remove_task(task_id)
                    return False
            
            # 降低优先级（每次重试降低一级）
            import time
            new_priority = task.priority - 1  # 优先级值更小（因为使用负值）
            new_added_time = time.time()
            
            # 更新队列中的任务
            self.remove_task(task_id)
            
            # 重新添加
            heapq.heappush(self._queue, (new_priority, new_added_time, task_id))
            task.priority = new_priority
            task.added_time = new_added_time
            self._task_info[task_id] = task
            
            logger.debug(f"重新排队任务: {task_id} (重试次数: {task.retry_count})")
            return True

    def change_priority(self, task_id: str, new_priority: TaskPriority) -> bool:
        """
        更改任务优先级

        Args:
            task_id: 任务ID
            new_priority: 新的优先级

        Returns:
            bool: 更改是否成功
        """
        with self._lock:
            if task_id not in self._task_info:
                return False
            
            # 移除并重新添加
            self.remove_task(task_id)
            return self.add_task(task_id, new_priority)

    def get_task_info(self, task_id: str) -> Optional[QueuedTask]:
        """获取任务信息"""
        with self._lock:
            return self._task_info.get(task_id)

    def get_queue_size(self) -> int:
        """获取队列大小"""
        with self._lock:
            return len(self._queue)

    def get_waiting_tasks(self) -> List[str]:
        """获取所有等待中的任务ID"""
        with self._lock:
            # 按优先级排序返回
            sorted_tasks = sorted(self._queue, key=lambda x: (x[0], x[1]))
            return [task_id for _, _, task_id in sorted_tasks]

    def clear(self):
        """清空队列"""
        with self._lock:
            self._queue.clear()
            self._task_info.clear()
            logger.info("任务队列已清空")

    def is_empty(self) -> bool:
        """检查队列是否为空"""
        with self._lock:
            return len(self._queue) == 0

    def get_queue_stats(self) -> Dict[str, any]:
        """获取队列统计信息"""
        with self._lock:
            priorities = {}
            for task in self._task_info.values():
                priority_name = TaskPriority(-task.priority).name
                priorities[priority_name] = priorities.get(priority_name, 0) + 1
            
            return {
                "total_tasks": len(self._queue),
                "priority_distribution": priorities,
                "max_retries": self._max_retries,
            }

    def set_max_retries(self, max_retries: int):
        """设置最大重试次数"""
        with self._lock:
            self._max_retries = max_retries
            logger.info(f"设置最大重试次数: {max_retries}")


# 工具函数
def create_task_queue() -> TaskQueue:
    """创建任务队列实例"""
    return TaskQueue()


if __name__ == "__main__":
    # 测试代码
    import time
    
    logging.basicConfig(level=logging.DEBUG)
    
    queue = TaskQueue()
    
    # 添加测试任务
    print("添加任务...")
    queue.add_task("task1", TaskPriority.NORMAL)
    queue.add_task("task2", TaskPriority.HIGH)
    queue.add_task("task3", TaskPriority.LOW)
    queue.add_task("task4", TaskPriority.URGENT)
    
    print(f"队列大小: {queue.get_queue_size()}")
    
    # 获取任务信息
    print("\n任务信息:")
    for task_id in queue.get_waiting_tasks():
        task_info = queue.get_task_info(task_id)
        if task_info:
            priority = TaskPriority(-task_info.priority).name
            print(f"  {task_id}: 优先级={priority}, 添加时间={task_info.added_time}")
    
    # 获取下一个任务
    print("\n获取下一个任务:")
    for _ in range(5):
        task_id = queue.get_next_task()
        if task_id:
            print(f"  处理任务: {task_id}")
        else:
            print("  队列为空")
            break
    
    # 测试重新排队
    print("\n测试重新排队:")
    queue.add_task("task5", TaskPriority.NORMAL)
    task_id = queue.get_next_task()
    if task_id:
        print(f"  获取任务: {task_id}")
        queue.requeue_task(task_id)
        print(f"  重新排队后队列大小: {queue.get_queue_size()}")
    
    # 测试优先级更改
    print("\n测试优先级更改:")
    queue.add_task("task6", TaskPriority.LOW)
    queue.change_priority("task6", TaskPriority.HIGH)
    
    task_info = queue.get_task_info("task6")
    if task_info:
        priority = TaskPriority(-task_info.priority).name
        print(f"  任务6新优先级: {priority}")
    
    # 获取统计信息
    print("\n队列统计:")
    stats = queue.get_queue_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n测试完成")
