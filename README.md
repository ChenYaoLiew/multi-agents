# Multi-Agent Collaboration System

## 多Agent协作运营系统

A sophisticated AI-driven automation system for game community operations, content production, customer service management, and data analysis. Built for RPG game communities, this system automates player whitelist management, complaint handling, content generation, and 24/7 customer support.

---

## 🎯 项目背景与核心价值

### 解决的痛点

在传统游戏社区运营中，管理员面临以下挑战：
- **重复事务繁重**：每天手动处理数十条玩家申请、违规记录、客服问答
- **响应速度慢**：人工处理平均需要数小时，玩家体验差
- **容易遗漏**：大量信息同时涌入时，容易漏掉重要投诉或申请
- **数据分散**：玩家资料、经济记录、违规历史分散在不同系统

### 系统成果

上线后的量化效果：
- **人工工作量下降 70%**
- **玩家响应速度提升至分钟级**
- **投诉处理准确率提升 40%**
- **月均处理百万级Token调用**

---

## 🏗️ 系统架构

### 核心设计理念

系统采用**长链推理 + 多Agent Routing**架构，主控Agent识别用户意图后拆解任务，分配给不同Agent执行，最后统一汇总输出。

```
┌─────────────────────────────────────────────────────────────┐
│                     Orchestrator Agent                      │
│                   (意图识别 + 任务拆解)                      │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│Reception │  │ Review   │  │ Database │
│  接待    │  │  审核    │  │ 数据库   │
└──────────┘  └──────────┘  └──────────┘
        │            │            │
        └────────────┼────────────┘
                     │
                     ▼
            ┌──────────────┐
            │   Operation  │
            │    运营      │
            └──────────────┘
                     │
                     ▼
            ┌──────────────┐
            │   Support    │
            │    客服      │
            └──────────────┘
```

### Agent职责分工

| Agent | 职责 | 核心能力 |
|-------|------|---------|
| **Orchestrator** | 主控Agent | 意图识别、任务拆解、工作流编排、结果聚合 |
| **Reception** | 接待Agent | 玩家信息收集、请求分类、初步筛选 |
| **Review** | 审核Agent | 资料完整度检查、风险等级评估、历史违规查询 |
| **Database** | 数据库Agent | 玩家资料建档、经济数据记录、行为日志存储 |
| **Operation** | 运营Agent | 公告生成、活动文案、更新日志、社交媒体内容 |
| **Support** | 客服Agent | FAQ问答、常见问题解决、复杂问题转人工 |

---

## 🔄 典型工作流程示例

### 场景1：玩家申请加入服务器

```
1. 玩家提交信息 → Reception Agent收集资料
2. 资料验证 → Review Agent检查完整度与风险
3. 历史核查 → Database Agent查询违规记录
4. 自动建档 → Database Agent写入玩家资料
5. 欢迎消息 → Operation Agent生成个性化欢迎
6. 通知玩家 → 统一汇总输出结果
```

### 场景2：复杂投诉案件处理

```
1. 接收投诉 → Reception Agent收集案件详情
2. 查询历史 → Database Agent读取对话记录
3. 查询违规 → Database Agent调取处罚记录
4. 查询交易 → Database Agent获取交易日志
5. 多轮推理 → Review Agent分析证据链
6. 处理建议 → 给出裁定建议与处罚方案
```

---

## 🤖 AI内容生产系统

### 功能模块

系统具备完整的AI内容生产能力，输入产品资料后可自动生成：

- **商品标题优化**：适配Shopee、Amazon等平台规范
- **卖点文案提取**：自动提炼核心卖点与用户价值
- **SEO描述生成**：关键词优化，提升搜索排名
- **短视频脚本**：60秒TikTok/YouTube Shorts脚本
- **广告A/B测试文案**：多版本生成，支持对比测试
- **多平台适配**：自动调整格式适配不同平台

### 示例

输入产品资料：
```python
product = {
    "product_name": "游戏手柄 Pro X1",
    "key_features": ["人体工学设计", "40小时续航", "1ms延迟"],
    "target_audience": "游戏玩家",
}
```

自动生成：
- 3个Shopee标题变体
- 5条核心卖点
- SEO优化描述
- TikTok 60秒视频脚本
- A/B测试广告文案3套

---

## 💰 Token成本控制策略

系统采用**分层模型策略**，确保成本可控：

| 任务类型 | 模型层级 | 示例场景 |
|---------|---------|---------|
| **轻量任务** | Light (GPT-3.5/Haiku) | 简单问答、FAQ回复、问候语 |
| **标准任务** | Standard (GPT-4/Sonnet) | 内容生成、资料审核、常规分析 |
| **复杂决策** | Advanced (GPT-4-turbo) | 投诉分析、风险判定、多轮推理 |
| **关键任务** | Premium (Claude Opus) | 重大决策、争议裁定 |

### 成本优化机制

- **高频问题缓存**：缓存常见问答，减少重复调用
- **智能路由**：根据任务复杂度自动选择模型
- **预算告警**：达到80%预算时自动告警
- **用量追踪**：详细统计各Agent调用成本

---

## 📊 项目结构

```
multi_agent_system/
├── src/
│   ├── core/                    # 核心组件
│   │   ├── agent.py            # Agent基类
│   │   ├── message.py           # 消息系统
│   │   ├── orchestrator.py    # 主控Agent
│   │   └── model_router.py     # 模型路由
│   │
│   ├── agents/                  # 业务Agent
│   │   ├── reception_agent.py  # 接待Agent
│   │   ├── review_agent.py     # 审核Agent
│   │   ├── database_agent.py    # 数据库Agent
│   │   ├── operation_agent.py  # 运营Agent
│   │   └── support_agent.py    # 客服Agent
│   │
│   ├── content/                 # AI内容生产
│   │   └── content_generator.py
│   │
│   ├── database/              # 数据库管理
│   │   └── db_manager.py
│   │
│   └── utils/                   # 工具类
│       ├── config.py           # 配置管理
│       ├── logger.py           # 日志系统
│       └── cache.py            # 缓存工具
│
├── config/                     # 配置文件
│   ├── config.yaml            # 主配置
│   └── agents.yaml            # Agent配置
│
├── examples/                   # 使用示例
│   ├── player_onboarding.py   # 玩家入服示例
│   └── content_production.py  # 内容生产示例
│
├── tests/                      # 测试套件
│   └── test_agents.py
│
├── requirements.txt            # 依赖清单
└── README.md                  # 项目文档
```

---

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行示例

**玩家入服流程示例：**
```bash
python examples/player_onboarding.py
```

**AI内容生产示例：**
```bash
python examples/content_production.py
```

### 运行测试

```bash
pytest tests/ -v
```

---

## ⚙️ 配置说明

### 环境变量

```bash
# API Keys
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"

# 预算控制
export AGENT_DAILY_BUDGET="100.0"
export AGENT_ALERT_THRESHOLD="0.8"

# 数据库
export AGENT_DATABASE_PATH="data/multi_agent.db"
```

### 配置文件 (config/config.yaml)

```yaml
# 预算控制
budget:
  daily_limit: 100.0
  alert_threshold: 0.8
  
  model_tiers:
    light:
      max_calls_per_day: 10000
      models: ["gpt-3.5-turbo", "claude-3-haiku"]
    standard:
      max_calls_per_day: 5000
      models: ["gpt-4", "claude-3-sonnet"]

# Agent配置
agents:
  reception:
    enabled: true
    greeting_templates: 5
    
  review:
    enabled: true
    auto_approve_low_risk: true
    risk_threshold: "medium"
```

---

## 📈 性能指标与监控

### Agent性能追踪

系统内置性能监控，追踪以下指标：
- 任务完成数 / 失败数
- 平均响应时间
- Token使用量
- 错误率统计

### 成本监控

- 实时Token消耗追踪
- 按Agent成本分摊
- 预算告警机制
- 月度用量报告

---

## 🔧 扩展开发

### 创建自定义Agent

```python
from src.core.agent import BaseAgent, AgentCapability
from src.core.message import Message

class MyCustomAgent(BaseAgent):
    def __init__(self, agent_id, message_bus, config=None):
        capabilities = [
            AgentCapability(
                name="my_task",
                description="Description of my task",
            )
        ]
        super().__init__(agent_id, "MyAgent", capabilities, message_bus, config)
    
    async def process(self, message: Message) -> Message:
        # 实现处理逻辑
        result = await self.handle_task(message.content)
        
        return Message(
            sender=self.agent_id,
            receiver=message.sender,
            content={"result": result},
            message_type="response",
        )
```

### 注册Agent到系统

```python
# 创建Agent实例
my_agent = MyCustomAgent("my_agent_001", message_bus)

# 注册到任务路由器
await task_router.register_agent(my_agent)

# 订阅消息
await message_bus.subscribe(my_agent.agent_id, my_agent.receive)

# 启动Agent
await my_agent.start()
```

---

## 📝 技术栈

- **Python 3.10+**
- **Asyncio** - 异步处理
- **Pydantic** - 数据验证
- **PyYAML** - 配置管理
- **aiosqlite** - 异步SQLite
- **structlog** - 结构化日志

### LLM集成
- OpenAI API (GPT-3.5, GPT-4)
- Anthropic API (Claude系列)
- Tiktoken (Token计数)

---

## 🎓 学习要点

本项目展示了以下核心概念：

1. **Multi-Agent架构设计**：如何设计协作Agent系统
2. **任务路由算法**：基于能力的智能任务分配
3. **工作流编排**：多步骤业务流程自动化
4. **成本控制策略**：大模型应用的Token成本优化
5. **缓存策略**：高频问题的智能缓存机制
6. **消息驱动架构**：异步消息传递与解耦

---

## 📄 License

MIT License - 详见 LICENSE 文件

---

## 👤 作者

AI Agent System Team

---

## 🤝 贡献

欢迎提交Issue和PR！

---

## 🔗 相关链接

- [OpenAI API文档](https://platform.openai.com/docs)
- [Anthropic Claude文档](https://docs.anthropic.com/)
- [Pydantic文档](https://docs.pydantic.dev/)

---

**用AI重构运营，让效率倍增。** 🚀
