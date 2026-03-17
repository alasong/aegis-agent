# AGENTS.md - 全局规则

> 优先级：Root（最高）| 覆盖规则：子目录 AGENTS.md 就近覆盖，冲突必须写"覆盖原因"

---

## 1. 工作流（Workflow）

**强制顺序**：Plan → Edit → Verify → Deliver

```
┌──────┐    ┌──────┐    ┌────────┐    ┌─────────┐
│ Plan │ → │ Edit │ → │ Verify │ → │ Deliver │
└──────┘    └──────┘    └────────┘    └─────────┘
    │           │           │              │
    ▼           ▼           ▼              ▼
 引用条款    最小改动    跑测试门禁     输出格式
```

### 1.1 Plan 阶段（必须）

- **必须引用相关 AGENTS 条款**：在 Plan 中注明 `refs: [AGENTS#X.X]`
- **禁止跳过 Plan 直接修改代码**
- Plan 内容必须包含：
  - 目标（What）
  - 方案（How）
  - 影响范围（Impact）
  - 回滚策略（Rollback）

### 1.2 Edit 阶段

- **最小改动原则**：只改必要的代码
- **禁止重构无关代码**
- 每次修改必须有对应的测试或验证

### 1.3 Verify 阶段（必须）

```bash
# 最低验证门禁
./tests/run_daily_tests.sh  # 必须通过
```

### 1.4 Deliver 阶段

- 输出格式见 [§4 交付格式](#4-交付格式)

---

## 2. 证据输出（Evidence）

**强制要求**：任何修改必须有可追溯的证据

### 2.1 引用清单

每次提交必须包含：

```markdown
## Evidence
- Modified: [文件路径:行号]
- Reason: [修改原因]
- Refs: [AGENTS#条款号]
- Test: [验证方法/测试命令]
```

### 2.2 禁止行为

- ❌ 无 Plan 直接修改代码
- ❌ 修改后无测试验证
- ❌ 删除代码无回滚说明
- ❌ 引用不存在的 AGENTS 条款

---

## 3. 安全红线（Security Red Lines）

**零容忍**：触犯以下红线立即终止

| 红线 | 说明 |
|------|------|
| `eval()` / `exec()` | 禁止动态执行用户输入 |
| SQL 拼接 | 禁止字符串拼接 SQL，必须参数化 |
| 硬编码密钥 | 禁止在代码中硬编码 API Key/密码 |
| 未授权文件访问 | 必须通过沙箱目录限制 |
| 无限制 Bash 命令 | 危险命令需要 `confirmed_by_user=True` |

### 3.1 沙箱边界

```
允许访问：sandbox/{input,process,output}/
禁止访问：系统根目录、用户主目录、.env 文件
```

---

## 4. 交付格式（Deliver Format）

### 4.1 代码修改

```markdown
## Summary
[一句话描述修改内容]

## Changes
- `path/to/file.py:123` - [修改说明]

## Test
```bash
[测试命令]
```

## Evidence
- refs: AGENTS#X.X
```

### 4.2 功能交付

```markdown
## Feature: [功能名称]

### Acceptance
- [ ] 功能正常运行
- [ ] 测试通过
- [ ] 文档更新

### Regression
- [ ] `./tests/run_daily_tests.sh` 通过

### Non-goals
- [明确不做的事项]
```

---

## 5. 验证门禁（Gates）

### 5.1 PR 门禁

| 检查项 | 要求 |
|--------|------|
| Plan | 必须存在，引用 AGENTS 条款 |
| Evidence | 必须存在，包含修改文件和原因 |
| Tests | `run_daily_tests.sh` 必须通过 |
| Coverage | 新代码必须有对应测试 |

### 5.2 禁止合并条件

- ❌ 缺少 Plan
- ❌ 缺少 Evidence
- ❌ 测试失败
- ❌ 安全红线违规

---

## 6. 术语定义

| 术语 | 定义 |
|------|------|
| Plan | 变更计划，包含目标、方案、影响、回滚 |
| Evidence | 可追溯的修改证据，包含文件、原因、引用 |
| Gate | 验证门禁，必须通过才能继续 |
| Red Line | 安全红线，触犯即终止 |

---

## 7. 覆盖规则

子目录 AGENTS.md 可以覆盖本文件条款，但必须：

1. **明确标注覆盖**：`OVERRIDES: AGENTS#X.X`
2. **写明覆盖原因**：`Reason: [为什么需要覆盖]`
3. **保持向下兼容**：不能放松安全红线

---

## 附录：快速检查清单

```markdown
## Pre-commit Checklist
- [ ] 有 Plan 且引用 AGENTS 条款
- [ ] 修改遵循最小改动原则
- [ ] `./tests/run_daily_tests.sh` 通过
- [ ] 有 Evidence 说明
- [ ] 未触犯安全红线
```

---

## 附录：多层 AGENTS 体系

```
优先级（就近覆盖）：root → domain → service

/AGENTS.md                           ← 你在这里（全局规则）
/simple_agent/core/AGENTS.md         ← 核心层（Agent 生命周期、沙箱安全）
/simple_agent/swarm/AGENTS.md        ← 协作层（任务调度、并行执行）
/simple_agent/tools/AGENTS.md        ← 工具层（工具开发规范）
/simple_agent/services/api/AGENTS.md ← API 服务（认证、会话管理）
```

### 相关文档

- `docs/ARCHITECTURE_GUIDE.md` - 架构参考文档（详细架构说明）
- `CLAUDE.md` - 项目配置与开发指南