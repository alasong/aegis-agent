"""
Git Worktree 功能测试
"""

import os
import tempfile
import shutil
import subprocess
import pytest
from datetime import datetime

from simple_agent.core.dev.git_worktree import (
    GitWorktreeManager,
    WorktreeInfo,
    get_worktree_manager,
    reset_worktree_manager,
)


@pytest.fixture
def temp_git_repo():
    """创建临时 Git 仓库"""
    temp_dir = tempfile.mkdtemp()

    # 初始化 git 仓库
    subprocess.run(["git", "init"], cwd=temp_dir, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=temp_dir,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"], cwd=temp_dir, capture_output=True
    )

    # 创建初始提交
    test_file = os.path.join(temp_dir, "test.txt")
    with open(test_file, "w") as f:
        f.write("initial content")
    subprocess.run(["git", "add", "."], cwd=temp_dir, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"], cwd=temp_dir, capture_output=True
    )

    yield temp_dir

    # 清理
    shutil.rmtree(temp_dir, ignore_errors=True)


class TestWorktreeInfo:
    """测试 WorktreeInfo 数据类"""

    def test_worktree_info_creation(self):
        """测试创建 WorktreeInfo"""
        info = WorktreeInfo(path="/tmp/test", branch="feature/test", head="abc123")
        assert info.path == "/tmp/test"
        assert info.branch == "feature/test"
        assert info.head == "abc123"
        assert info.is_locked is False

    def test_env_dir_property(self):
        """测试虚拟环境路径"""
        info = WorktreeInfo(path="/tmp/test", branch="main", head="abc123")
        assert info.env_dir == "/tmp/test/.venv"

    def test_to_dict(self):
        """测试序列化"""
        info = WorktreeInfo(
            path="/tmp/test",
            branch="main",
            head="abc123",
            created_at="2024-01-01T00:00:00",
        )
        d = info.to_dict()
        assert d["path"] == "/tmp/test"
        assert d["branch"] == "main"
        assert "created_at" in d


class TestGitWorktreeManager:
    """测试 GitWorktreeManager"""

    def test_init_valid_repo(self, temp_git_repo):
        """测试初始化有效仓库"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)
        assert manager.repo_path == temp_git_repo

    def test_init_invalid_repo(self):
        """测试初始化无效仓库"""
        with pytest.raises(ValueError, match="不是 git 仓库"):
            GitWorktreeManager(repo_path="/tmp/nonexistent")

    def test_list_worktrees(self, temp_git_repo):
        """测试列出 worktrees"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)
        worktrees = manager.list_worktrees()
        assert len(worktrees) >= 1  # 至少有主仓库

    def test_create_and_remove_worktree(self, temp_git_repo):
        """测试创建和删除 worktree"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)

        # 创建 worktree
        worktree = manager.create_worktree(name="test-feature", branch="feature/test")
        assert worktree.path.endswith("test-feature")
        assert worktree.branch == "feature/test"
        assert os.path.exists(worktree.path)

        # 清理
        manager.remove_worktree("test-feature", force=True)

    def test_get_worktree(self, temp_git_repo):
        """测试获取 worktree"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)

        # 创建 worktree
        manager.create_worktree(name="test-get", branch="feature/test-get")

        # 获取 worktree
        worktree = manager.get_worktree("test-get")
        assert worktree is not None
        assert "test-get" in worktree.path

        # 清理
        manager.remove_worktree("test-get", force=True)

    def test_get_nonexistent_worktree(self, temp_git_repo):
        """测试获取不存在的 worktree"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)
        worktree = manager.get_worktree("nonexistent")
        assert worktree is None

    def test_get_status(self, temp_git_repo):
        """测试获取状态"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)
        status = manager.get_status()

        assert "repo_path" in status
        assert "total_worktrees" in status
        assert "worktrees" in status

    def test_lock_unlock_worktree(self, temp_git_repo):
        """测试锁定和解锁 worktree"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)

        # 创建 worktree
        manager.create_worktree(name="test-lock", branch="feature/test-lock")

        # 锁定
        result = manager.lock_worktree("test-lock")
        assert result is True

        # 解锁
        result = manager.unlock_worktree("test-lock")
        assert result is True

        # 清理
        manager.remove_worktree("test-lock", force=True)


class TestGlobalFunctions:
    """测试全局函数"""

    def test_get_worktree_manager_singleton(self, temp_git_repo):
        """测试单例模式"""
        reset_worktree_manager()

        manager1 = get_worktree_manager(temp_git_repo)
        manager2 = get_worktree_manager(temp_git_repo)

        assert manager1 is manager2

        reset_worktree_manager()

    def test_reset_worktree_manager(self, temp_git_repo):
        """测试重置管理器"""
        manager1 = get_worktree_manager(temp_git_repo)
        reset_worktree_manager()
        manager2 = get_worktree_manager(temp_git_repo)

        # 重置后应该是新实例
        assert manager1 is not manager2


class TestWorktreeMetadata:
    """测试 Worktree 元数据"""

    def test_metadata_file_created(self, temp_git_repo):
        """测试元数据文件创建"""
        manager = GitWorktreeManager(repo_path=temp_git_repo)

        worktree = manager.create_worktree(name="test-meta", branch="feature/test-meta")

        # 检查元数据文件
        meta_file = os.path.join(worktree.path, ".worktree_meta.json")
        assert os.path.exists(meta_file)

        # 清理
        manager.remove_worktree("test-meta", force=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
