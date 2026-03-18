"""
项目进展推动Agent使用示例
"""

import os
import yaml
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ProjectInfo:
    """项目信息"""

    id: str
    name: str
    type: str  # "opencode", "cli", "generic"
    path: str
    language: str
    framework: str
    dependencies: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class Task:
    """任务信息"""

    id: str
    project_id: str
    description: str
    type: str
    priority: str
    effort_estimate: float
    dependencies: List[str] = field(default_factory=list)
    assigned_to: Optional[str] = None
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


@dataclass
class ProjectPlan:
    """项目计划"""

    project_id: str
    tasks: List[Task]
    dependencies: Dict[str, List[str]]
    estimated_timeline: Dict[str, any]


class ProjectProgressAgent:
    """项目进展推动Agent主类"""

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.projects: Dict[str, ProjectInfo] = {}
        self.plans: Dict[str, ProjectPlan] = {}

    def _load_config(self, config_path: Optional[str]) -> Dict:
        """加载配置"""
        if config_path and os.path.exists(config_path):
            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        else:
            return {
                "workspace_dir": "~/projects",
                "max_concurrent_projects": 5,
                "require_approval": True,
            }

    def discover_projects(
        self, workspace_dir: Optional[str] = None
    ) -> List[ProjectInfo]:
        """发现项目"""
        workspace = workspace_dir or self.config.get("workspace_dir", "~/projects")
        workspace = os.path.expanduser(workspace)

        projects = []
        if os.path.exists(workspace):
            for item in os.listdir(workspace):
                project_path = os.path.join(workspace, item)
                if os.path.isdir(project_path):
                    project_info = self._analyze_project(project_path)
                    if project_info:
                        projects.append(project_info)
                        self.projects[project_info.id] = project_info

        return projects

    def _analyze_project(self, project_path: str) -> Optional[ProjectInfo]:
        """分析单个项目"""
        project_name = os.path.basename(project_path)
        project_id = f"proj_{project_name}_{int(datetime.now().timestamp())}"

        # 检测项目类型
        files = os.listdir(project_path)
        project_type = "generic"

        if any(f.endswith(".opencode") or f == "AGENTS.md" for f in files):
            project_type = "opencode"
        elif any(f.startswith("cli_") or f == "commands.py" for f in files):
            project_type = "cli"

        # 检测语言和框架
        language = "python"
        framework = "unknown"

        if any(f.endswith(".py") for f in files):
            language = "python"
            if any("fastapi" in f.lower() or "flask" in f.lower() for f in files):
                framework = "web"
        elif any(f.endswith(".js") or f.endswith(".ts") for f in files):
            language = "javascript"
            if any("react" in f.lower() or "vue" in f.lower() for f in files):
                framework = "frontend"

        return ProjectInfo(
            id=project_id,
            name=project_name,
            type=project_type,
            path=project_path,
            language=language,
            framework=framework,
        )

    def generate_plan(self, project_id: str) -> ProjectPlan:
        """为项目生成计划"""
        if project_id not in self.projects:
            raise ValueError(f"Project {project_id} not found")

        project = self.projects[project_id]
        tasks = self._create_tasks_for_project(project)
        dependencies = self._resolve_dependencies(tasks)

        plan = ProjectPlan(
            project_id=project_id,
            tasks=tasks,
            dependencies=dependencies,
            estimated_timeline={
                "total_effort": sum(t.effort_estimate for t in tasks),
                "start_date": datetime.now(),
                "end_date": datetime.now(),
            },
        )

        self.plans[project_id] = plan
        return plan

    def _create_tasks_for_project(self, project: ProjectInfo) -> List[Task]:
        """为项目创建任务"""
        tasks = []

        # 基础任务
        tasks.append(
            Task(
                id=f"task_{project.id}_1",
                project_id=project.id,
                description="分析项目当前状态和代码质量",
                type="analysis",
                priority="high",
                effort_estimate=0.5,
            )
        )

        tasks.append(
            Task(
                id=f"task_{project.id}_2",
                project_id=project.id,
                description="识别改进机会和优化点",
                type="analysis",
                priority="high",
                effort_estimate=1.0,
            )
        )

        # 根据项目类型添加特定任务
        if project.type == "opencode":
            tasks.append(
                Task(
                    id=f"task_{project.id}_3",
                    project_id=project.id,
                    description="优化9层系统提示架构",
                    type="code_generation",
                    priority="medium",
                    effort_estimate=2.0,
                )
            )
        elif project.type == "cli":
            tasks.append(
                Task(
                    id=f"task_{project.id}_3",
                    project_id=project.id,
                    description="优化CLI命令处理逻辑",
                    type="code_generation",
                    priority="medium",
                    effort_estimate=1.5,
                )
            )

        # 测试和部署任务
        tasks.append(
            Task(
                id=f"task_{project.id}_4",
                project_id=project.id,
                description="添加或更新测试用例",
                type="testing",
                priority="medium",
                effort_estimate=1.5,
            )
        )

        tasks.append(
            Task(
                id=f"task_{project.id}_5",
                project_id=project.id,
                description="准备部署配置",
                type="deployment",
                priority="low",
                effort_estimate=1.0,
            )
        )

        return tasks

    def _resolve_dependencies(self, tasks: List[Task]) -> Dict[str, List[str]]:
        """解析任务依赖关系"""
        dependencies = {}
        for i, task in enumerate(tasks):
            if i > 0:
                dependencies[task.id] = [tasks[i - 1].id]
            else:
                dependencies[task.id] = []
        return dependencies

    def present_plan(self, plan: ProjectPlan, auto_approve: bool = False) -> bool:
        """向用户展示计划并获取确认"""
        print(f"\n=== 项目计划: {plan.project_id} ===")
        print(f"总任务数: {len(plan.tasks)}")
        print(f"预估总工作量: {plan.estimated_timeline['total_effort']} 天")

        print("\n任务列表:")
        for i, task in enumerate(plan.tasks, 1):
            print(f"{i}. [{task.priority.upper()}] {task.description}")
            print(f"   类型: {task.type}, 工作量: {task.effort_estimate} 天")

        if auto_approve:
            print("\n自动批准计划（演示模式）")
            return True
        elif self.config.get("require_approval", True):
            response = input("\n是否批准此计划？(yes/no): ").strip().lower()
            return response in ["yes", "y", "是"]
        else:
            return True

    def execute_plan(self, plan: ProjectPlan) -> Dict[str, any]:
        """执行计划"""
        print(f"\n开始执行计划: {plan.project_id}")
        results = {"success": True, "completed_tasks": [], "failed_tasks": []}

        for task in plan.tasks:
            print(f"执行任务: {task.description}")
            try:
                # 这里应该调用实际的执行逻辑
                # 为了示例，我们模拟成功执行
                task.status = "completed"
                task.completed_at = datetime.now()
                results["completed_tasks"].append(task.id)
                print(f"✓ 任务完成: {task.description}")
            except Exception as e:
                task.status = "failed"
                results["failed_tasks"].append({"task_id": task.id, "error": str(e)})
                print(f"✗ 任务失败: {task.description} - {str(e)}")
                results["success"] = False

        return results


def main():
    """主函数示例"""
    # 创建Agent实例
    agent = ProjectProgressAgent()

    # 发现项目
    print("发现项目...")
    projects = agent.discover_projects("./example_projects")

    if not projects:
        print("未找到任何项目。创建示例项目...")
        # 创建示例项目目录
        os.makedirs("./example_projects/project_a", exist_ok=True)
        os.makedirs("./example_projects/project_b", exist_ok=True)

        # 创建示例文件
        with open("./example_projects/project_a/AGENTS.md", "w") as f:
            f.write("# OpenCode Project\n")
        with open("./example_projects/project_b/cli_commands.py", "w") as f:
            f.write("# CLI Project\n")

        projects = agent.discover_projects("./example_projects")

    print(f"发现 {len(projects)} 个项目:")
    for project in projects:
        print(f"- {project.name} ({project.type})")

    # 为第一个项目生成计划
    if projects:
        project = projects[0]
        print(f"\n为项目 '{project.name}' 生成计划...")
        plan = agent.generate_plan(project.id)

        # 展示计划并获取用户确认
        approved = agent.present_plan(plan, auto_approve=True)

        if approved:
            print("\n计划已批准，开始执行...")
            result = agent.execute_plan(plan)
            print(f"\n执行结果: {'成功' if result['success'] else '失败'}")
            print(f"完成任务: {len(result['completed_tasks'])}")
            print(f"失败任务: {len(result['failed_tasks'])}")
        else:
            print("\n计划被拒绝，取消执行。")


if __name__ == "__main__":
    main()
