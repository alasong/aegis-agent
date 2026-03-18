# 9-Layer System Prompt Architecture

## 概述

本实现基于OpenClaw的9层系统提示架构，结合了现有的智能策略路由系统，形成了一个既能处理复杂任务又不会在简单任务上过度工程化的系统。

## 架构层次

### Layer 1: Core Instructions (核心指令)
- 不可变的代理DNA和行为规则
- 定义代理的基本身份、能力和行为准则
- 框架控制，用户不可编辑

### Layer 2: Tool Definitions (工具定义)
- 基于JSON Schema的工具定义
- 结构化的LLM工具调用
- 支持OpenAI函数调用格式

### Layer 3: Skills Registry (技能注册表)
- 自动发现的能力模块
- 从skills目录自动加载
- 支持动态技能匹配

### Layer 4: Model Aliases (模型别名)
- LLM后端的短标识符
- 简化模型配置
- 支持多模型路由

### Layer 5: Protocol Specifications (协议规范)
- 标准化通信协议
- 静默回复（Silent Replies）
- 心跳信号（Heartbeats）
- 回复标签（Reply Tags）

### Layer 6: Runtime Information (运行时信息)
- 环境上下文注入
- 当前时间、操作系统、工作目录等
- 动态更新

### Layer 7: Workspace Files (工作区文件)
- 用户可编辑的静态配置
- IDENTITY.md - 代理身份配置
- AGENTS.md - 代理配置
- MEMORY.md - 持久化记忆

### Layer 8: Bootstrap Hook System (引导钩子系统)
- 程序化运行时上下文注入
- 动态内容生成
- 支持自定义钩子

### Layer 9: Inbound Context (入站上下文)
- 自动注入的对话上下文
- 最近消息、工具结果、共享文件
- 剪贴板内容

## 使用方法

### 基本使用

```python
from simple_agent.core.nine_layer_enhanced_agent import NineLayerEnhancedAgent
from simple_agent.core.strategy_router import StrategyRouter
from simple_agent.core.llm import OpenAILLM

# 创建LLM
llm = OpenAILLM()

# 创建策略路由器
strategy_router = StrategyRouter()

# 创建9层增强代理
agent = NineLayerEnhancedAgent(
    llm=llm,
    workspace_dir=".",
    hooks_dir="./.openclaw/hooks",
    skills_dir="./skills",
    strategy_router=strategy_router
)

# 运行任务
result = agent.run("帮我分析这个项目的架构")
```

### 配置工作区文件

#### IDENTITY.md
```markdown
# Agent Identity

## Persona
- Name: SimpleAgent
- Role: AI Assistant
- Expertise: Software Engineering, Multi-agent Collaboration

## Preferences  
- Code Style: PEP 8 for Python
- Response Format: Clear, structured
```

#### AGENTS.md
```markdown
# Agent Configuration

## Available Agents
- **developer**: Software development
- **reviewer**: Code review
- **tester**: Testing and QA
```

### 自定义钩子

在`.openclaw/hooks/`目录下创建Python文件：

```python
# .openclaw/hooks/custom_hook.py

def hook(context):
    """自定义钩子函数"""
    return f"""
## Custom Context
Project: {context.get('project_name', 'Unknown')}
Environment: {context.get('environment', 'development')}
"""
```

## 优势

### 相对于OpenClaw的优势

1. **智能决策系统**
   - 动态策略选择
   - 专业匹配
   - 置信度评估

2. **部署和运维优势**
   - 渐进式复杂度
   - 成本效益
   - 资源优化

3. **可扩展性优势**
   - 弹性伸缩
   - 插件友好
   - 渐进增强

4. **实用性和易用性优势**
   - 透明决策
   - 智能降级
   - 上下文感知

## 文件结构

```
simple_agent/core/nine_layer/
├── __init__.py
├── core_instructions.py      # Layer 1
├── tool_definitions.py       # Layer 2
├── skills_registry.py        # Layer 3
├── model_aliases.py          # Layer 4
├── protocol_specifications.py # Layer 5
├── runtime_information.py    # Layer 6
├── workspace_files.py        # Layer 7
├── bootstrap_hook_system.py  # Layer 8
├── inbound_context.py        # Layer 9
└── system_prompt.py          # 系统提示组装器
```

## 测试

```bash
# 运行示例
python configs/nine_layer_examples/example_usage.py

# 查看系统提示
python -c "from simple_agent.core.nine_layer import NineLayerSystemPrompt; print(NineLayerSystemPrompt().build_system_prompt())"
```

## 下一步

1. 添加更多默认技能
2. 实现MCP协议集成
3. 增强协议规范
4. 添加更多钩子示例
5. 完善文档和测试