"""
定时任务调度器测试
"""

import pytest
import tempfile
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

from simple_agent.services.task_scheduler import (
    TaskScheduler,
    ScheduledTask,
    ScheduleType,
    CronParser,
    get_scheduler,
    init_scheduler,
)


@pytest.fixture
def temp_storage():
    """创建临时存储文件"""
    temp_dir = tempfile.mkdtemp()
    storage_path = os.path.join(temp_dir, "scheduled_tasks.json")
    yield storage_path
    # 清理
    if os.path.exists(temp_dir):
        import shutil

        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def scheduler(temp_storage):
    """创建调度器实例"""
    scheduler = TaskScheduler(storage_path=temp_storage)
    yield scheduler
    scheduler.stop()


class TestCronParser:
    """测试 Cron 解析器"""

    def test_parse_every_minute(self):
        """测试每分钟"""
        minutes = CronParser.parse("* * * * *")
        assert len(minutes) == 60
        assert minutes == list(range(60))

    def test_parse_every_5_minutes(self):
        """测试每 5 分钟"""
        minutes = CronParser.parse("*/5 * * * *")
        assert minutes == [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]

    def test_parse_specific_minute(self):
        """测试特定分钟"""
        minutes = CronParser.parse("30 * * * *")
        assert minutes == [30]

    def test_parse_minute_range(self):
        """测试分钟范围"""
        minutes = CronParser.parse("0-5 * * * *")
        assert minutes == [0, 1, 2, 3, 4, 5]

    def test_invalid_expression(self):
        """测试无效表达式"""
        with pytest.raises(ValueError):
            CronParser.parse("invalid")

    def test_get_next_run(self):
        """测试计算下次执行时间"""
        next_run = CronParser.get_next_run("*/5 * * * *")
        assert isinstance(next_run, datetime)
        assert next_run.minute % 5 == 0


class TestScheduledTask:
    """测试 ScheduledTask 数据类"""

    def test_task_creation(self):
        """测试创建任务"""
        task = ScheduledTask(
            task_id="test-123",
            name="Test Task",
            schedule_type=ScheduleType.INTERVAL,
            agent_name="developer",
            input="test input",
        )
        assert task.task_id == "test-123"
        assert task.name == "Test Task"
        assert task.enabled is True
        assert task.total_runs == 0

    def test_task_with_interval(self):
        """测试间隔任务"""
        task = ScheduledTask(
            task_id="test-interval",
            name="Interval Task",
            schedule_type=ScheduleType.INTERVAL,
            agent_name="developer",
            input="test",
            interval_seconds=300,
        )
        assert task.interval_seconds == 300


class TestTaskScheduler:
    """测试 TaskScheduler"""

    def test_create_once_task(self, scheduler):
        """测试创建一次性任务"""
        run_at = datetime.now() + timedelta(hours=1)
        task_id = scheduler.create_once_task(
            name="Test Once Task",
            agent_name="developer",
            input="test input",
            run_at=run_at,
        )

        assert task_id is not None

        task = scheduler.get_task(task_id)
        assert task is not None
        assert task.name == "Test Once Task"
        assert task.schedule_type == ScheduleType.ONCE

    def test_create_interval_task(self, scheduler):
        """测试创建间隔任务"""
        task_id = scheduler.create_interval_task(
            name="Test Interval Task",
            agent_name="developer",
            input="test input",
            interval_seconds=60,
        )

        task = scheduler.get_task(task_id)
        assert task is not None
        assert task.schedule_type == ScheduleType.INTERVAL
        assert task.interval_seconds == 60

    def test_create_cron_task(self, scheduler):
        """测试创建 Cron 任务"""
        task_id = scheduler.create_cron_task(
            name="Test Cron Task",
            agent_name="developer",
            input="test input",
            cron_expression="*/5 * * * *",
        )

        task = scheduler.get_task(task_id)
        assert task is not None
        assert task.schedule_type == ScheduleType.CRON
        assert task.cron_expression == "*/5 * * * *"

    def test_list_tasks(self, scheduler):
        """测试列出任务"""
        scheduler.create_once_task(
            name="Task 1",
            agent_name="developer",
            input="test",
            run_at=datetime.now() + timedelta(hours=1),
        )

        scheduler.create_interval_task(
            name="Task 2", agent_name="developer", input="test", interval_seconds=60
        )

        tasks = scheduler.list_tasks()
        assert len(tasks) >= 2

    def test_enable_disable_task(self, scheduler):
        """测试启用/禁用任务"""
        task_id = scheduler.create_interval_task(
            name="Test Task", agent_name="developer", input="test", interval_seconds=60
        )

        # 禁用
        result = scheduler.disable_task(task_id)
        assert result is True
        task = scheduler.get_task(task_id)
        assert task.enabled is False

        # 启用
        result = scheduler.enable_task(task_id)
        assert result is True
        task = scheduler.get_task(task_id)
        assert task.enabled is True

    def test_delete_task(self, scheduler):
        """测试删除任务"""
        task_id = scheduler.create_interval_task(
            name="Test Task", agent_name="developer", input="test", interval_seconds=60
        )

        result = scheduler.delete_task(task_id)
        assert result is True

        task = scheduler.get_task(task_id)
        assert task is None

    def test_delete_nonexistent_task(self, scheduler):
        """测试删除不存在的任务"""
        result = scheduler.delete_task("nonexistent")
        assert result is False

    def test_register_callback(self, scheduler):
        """测试注册回调"""
        task_id = scheduler.create_interval_task(
            name="Test Task", agent_name="developer", input="test", interval_seconds=1
        )

        callback_called = []

        def callback(task):
            callback_called.append(task.task_id)

        scheduler.register_callback(task_id, callback)

        # 手动触发执行
        task = scheduler.get_task(task_id)
        scheduler._execute_task(task)

        assert task_id in callback_called
        assert task.total_runs == 1

    def test_task_persistence(self, temp_storage):
        """测试任务持久化"""
        # 创建调度器并添加任务
        scheduler1 = TaskScheduler(storage_path=temp_storage)
        task_id = scheduler1.create_interval_task(
            name="Persistent Task",
            agent_name="developer",
            input="test",
            interval_seconds=60,
        )
        scheduler1.stop()

        # 重新加载
        scheduler2 = TaskScheduler(storage_path=temp_storage)
        task = scheduler2.get_task(task_id)

        assert task is not None
        assert task.name == "Persistent Task"
        scheduler2.stop()

    def test_list_enabled_only(self, scheduler):
        """测试只列出启用的任务"""
        task_id1 = scheduler.create_interval_task(
            name="Task 1", agent_name="developer", input="test", interval_seconds=60
        )

        task_id2 = scheduler.create_interval_task(
            name="Task 2", agent_name="developer", input="test", interval_seconds=60
        )

        scheduler.disable_task(task_id2)

        enabled_tasks = scheduler.list_tasks(enabled_only=True)
        assert len(enabled_tasks) == 1
        assert enabled_tasks[0].name == "Task 1"


class TestGlobalFunctions:
    """测试全局函数"""

    def test_init_scheduler(self, temp_storage):
        """测试初始化调度器"""
        scheduler = init_scheduler(storage_path=temp_storage)
        assert isinstance(scheduler, TaskScheduler)
        scheduler.stop()

    def test_get_scheduler(self):
        """测试获取全局调度器"""
        scheduler = get_scheduler()
        assert isinstance(scheduler, TaskScheduler)


class TestSchedulerLifecycle:
    """测试调度器生命周期"""

    def test_start_stop(self, temp_storage):
        """测试启动和停止"""
        scheduler = TaskScheduler(storage_path=temp_storage)

        scheduler.start()
        assert scheduler._running is True

        scheduler.stop()
        assert scheduler._running is False

    def test_interval_task_execution(self, temp_storage):
        """测试间隔任务执行"""
        scheduler = TaskScheduler(storage_path=temp_storage)
        scheduler.start()

        executed = []

        def callback(task):
            executed.append(datetime.now())

        task_id = scheduler.create_interval_task(
            name="Quick Task", agent_name="developer", input="test", interval_seconds=1
        )

        scheduler.register_callback(task_id, callback)

        time.sleep(2.5)

        assert len(executed) >= 1

        scheduler.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
