"""
WorkflowDAG - 工作流编排

支持依赖关系、并行执行、条件分支
"""

from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import asyncio
from collections import defaultdict


class NodeType(Enum):
    """节点类型"""
    TOOL = "tool"
    AGENT = "agent"
    CONDITION = "condition"
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"


@dataclass
class WorkflowNode:
    """工作流节点"""
    id: str
    node_type: NodeType
    config: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)
    condition: Optional[Callable] = None  # 条件函数


@dataclass
class WorkflowResult:
    """工作流结果"""
    success: bool
    outputs: Dict[str, Any]
    errors: Dict[str, str]
    execution_order: List[str]


class WorkflowDAG:
    """工作流 DAG 编排器"""

    def __init__(self):
        self.nodes: Dict[str, WorkflowNode] = {}
        self.edges: Dict[str, List[str]] = defaultdict(list)  # 依赖图

    def add_node(
        self,
        node_id: str,
        node_type: NodeType,
        config: Dict[str, Any],
        dependencies: List[str] = None
    ) -> "WorkflowDAG":
        """
        添加节点

        Args:
            node_id: 节点ID
            node_type: 节点类型
            config: 配置（如工具名、参数等）
            dependencies: 依赖的节点ID列表

        Returns:
            WorkflowDAG: self（链式调用）
        """
        node = WorkflowNode(
            id=node_id,
            node_type=node_type,
            config=config,
            dependencies=dependencies or []
        )

        self.nodes[node_id] = node

        # 建立边
        for dep in (dependencies or []):
            if dep not in self.edges:
                self.edges[dep] = []
            self.edges[dep].append(node_id)

        return self

    def add_tool(
        self,
        node_id: str,
        tool_name: str,
        arguments: Dict[str, Any] = None,
        dependencies: List[str] = None
    ) -> "WorkflowDAG":
        """添加工具节点"""
        return self.add_node(
            node_id,
            NodeType.TOOL,
            {"tool": tool_name, "arguments": arguments or {}},
            dependencies
        )

    def add_agent(
        self,
        node_id: str,
        agent_type: str,
        task: str,
        dependencies: List[str] = None
    ) -> "WorkflowDAG":
        """添加 Agent 节点"""
        return self.add_node(
            node_id,
            NodeType.AGENT,
            {"agent": agent_type, "task": task},
            dependencies
        )

    def add_condition(
        self,
        node_id: str,
        condition: Callable,
        true_branch: str,
        false_branch: str,
        dependencies: List[str] = None
    ) -> "WorkflowDAG":
        """添加条件分支节点"""
        return self.add_node(
            node_id,
            NodeType.CONDITION,
            {
                "condition": condition,
                "true_branch": true_branch,
                "false_branch": false_branch
            },
            dependencies
        )

    def topological_sort(self) -> List[str]:
        """拓扑排序"""
        in_degree = defaultdict(int)

        # 计算入度
        for node_id, node in self.nodes.items():
            in_degree[node_id]  # 确保所有节点都有入度
            for dep in node.dependencies:
                pass  # 依赖关系已经建立

        for node_id, node in self.nodes.items():
            in_degree[node_id] = len(node.dependencies)

        # 找出入度为 0 的节点
        queue = [nid for nid, deg in in_degree.items() if deg == 0]
        result = []

        while queue:
            # 可以并行执行的节点
            batch = queue[:]
            queue = []

            for node_id in batch:
                result.append(node_id)

                # 更新依赖此节点的节点
                for next_id in self.edges.get(node_id, []):
                    in_degree[next_id] -= 1
                    if in_degree[next_id] == 0:
                        queue.append(next_id)

        return result

    async def execute(
        self,
        tool_executor: Callable = None,
        agent_executor: Callable = None,
        context: Dict[str, Any] = None
    ) -> WorkflowResult:
        """
        执行工作流

        Args:
            tool_executor: 工具执行函数 async (tool, args) -> result
            agent_executor: Agent 执行函数 async (agent, task) -> result
            context: 上下文数据

        Returns:
            WorkflowResult: 执行结果
        """
        context = context or {}
        outputs: Dict[str, Any] = {}
        errors: Dict[str, str] = {}
        execution_order: List[str] = []

        # 拓扑排序获取执行顺序
        order = self.topological_sort()

        # 找出可以并行执行的层级
        levels = self._get_execution_levels()

        for level in levels:
            # 同一层级可以并行执行
            tasks = []

            for node_id in level:
                node = self.nodes[node_id]
                task = self._execute_node(
                    node, context, outputs, tool_executor, agent_executor
                )
                tasks.append((node_id, task))

            # 并行执行
            results = await asyncio.gather(
                *[t[1] for t in tasks],
                return_exceptions=True
            )

            for (node_id, _), result in zip(tasks, results):
                execution_order.append(node_id)

                if isinstance(result, Exception):
                    errors[node_id] = str(result)
                    outputs[node_id] = None
                else:
                    outputs[node_id] = result

        success = len(errors) == 0

        return WorkflowResult(
            success=success,
            outputs=outputs,
            errors=errors,
            execution_order=execution_order
        )

    def _get_execution_levels(self) -> List[List[str]]:
        """获取执行层级（同一层级可并行）"""
        levels = []
        remaining = set(self.nodes.keys())
        completed = set()

        while remaining:
            # 找出所有依赖已完成的节点
            level = []
            for node_id in list(remaining):
                node = self.nodes[node_id]
                if all(dep in completed for dep in node.dependencies):
                    level.append(node_id)

            if not level:
                # 循环依赖，强制添加剩余节点
                level = list(remaining)

            levels.append(level)
            completed.update(level)
            remaining -= set(level)

        return levels

    async def _execute_node(
        self,
        node: WorkflowNode,
        context: Dict[str, Any],
        outputs: Dict[str, Any],
        tool_executor: Callable,
        agent_executor: Callable
    ) -> Any:
        """执行单个节点"""
        if node.node_type == NodeType.TOOL:
            if tool_executor:
                tool = node.config["tool"]
                args = node.config["arguments"]
                # 注入上游输出
                args = self._inject_outputs(args, outputs)
                return await tool_executor(tool, args)
            return None

        elif node.node_type == NodeType.AGENT:
            if agent_executor:
                agent = node.config["agent"]
                task = node.config["task"]
                # 注入上游输出
                task = self._inject_outputs(task, outputs)
                return await agent_executor(agent, task)
            return None

        elif node.node_type == NodeType.CONDITION:
            condition = node.config["condition"]
            result = condition(context, outputs)
            return result

        return None

    def _inject_outputs(self, template: Any, outputs: Dict[str, Any]) -> Any:
        """注入上游输出"""
        if isinstance(template, str):
            for node_id, output in outputs.items():
                placeholder = f"${{{node_id}}}"
                if placeholder in template:
                    template = template.replace(placeholder, str(output))
            return template
        elif isinstance(template, dict):
            return {k: self._inject_outputs(v, outputs) for k, v in template.items()}
        elif isinstance(template, list):
            return [self._inject_outputs(item, outputs) for item in template]
        return template

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "nodes": [
                {
                    "id": node.id,
                    "type": node.node_type.value,
                    "config": node.config,
                    "dependencies": node.dependencies
                }
                for node in self.nodes.values()
            ]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowDAG":
        """从字典导入"""
        dag = cls()
        for node_data in data.get("nodes", []):
            dag.add_node(
                node_id=node_data["id"],
                node_type=NodeType(node_data["type"]),
                config=node_data["config"],
                dependencies=node_data.get("dependencies", [])
            )
        return dag


# 便捷函数
def create_workflow() -> WorkflowDAG:
    """创建工作流"""
    return WorkflowDAG()