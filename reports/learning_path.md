# 三阶段学习路径与作品集

> 目标岗位：`网络安全工程师（AI安全 / 大模型安全方向）`  
> 周期：12 周，建议每周 10~15 小时  
> 原则：岗位导向、项目驱动、产出可验证、每阶段有验收标准

## 1. 能力差距

目标岗位的能力要求见 `reports/position_profile.md`。建议先按自己的实际情况做一次 1~5 分自评，重点观察以下差距：

- 网络基础（TCP/IP、VLAN、路由、抓包）；
- Linux 与日志分析；
- SIEM / 检测规则 / 应急响应；
- Python / Shell 自动化；
- AI / LLM 安全（OWASP LLM Top 10、Prompt Injection、RAG / Agent 安全）。

如果网络和安全运营基础较弱，应先完成 P1、P2，再进入 P3；如果已有安全运营经验，可以把 P1 压缩到 2 周，把更多时间放在 P3 的 LLM 安全评测项目上。

## 2. 阶段计划

| 阶段 | 周次 | 学习内容 | 项目 | 可验证产出 | 验收标准 |
|---|---|---|---|---|---|
| P1 网络与系统基础 | 1-4 | TCP/IP、VLAN、路由、Linux、Python、Git | `netlab-basics` | 拓扑图、配置脚本、Wireshark 分析报告 | 3 节点互通；VLAN 隔离验证；5 个抓包分析；README 可复现 |
| P2 安全运营 | 5-8 | SIEM、日志、IDS/IPS、漏洞评估、应急响应、等保 | `soc-lab` | Wazuh/ELK + Suricata，10 条检测规则，3 个攻击演练，事件报告 | 规则映射 ATT&CK；有命中率 / 误报率；报告含时间线、遏制、复盘 |
| P3 AI 时代安全与求职 | 9-12 | OWASP LLM Top 10、NIST AI RMF、Prompt Injection、RAG 安全、Agent 安全、简历 / 面试 | `llm-security-lab` + `jd-insight` | LLM 测试用例、防护前后对比、模型卡、作品集、2 篇博客 | 复现 ≥5 类 LLM 风险；防护拦截率 / 误报率有数据；3 个置顶项目可演示 |

## 3. 每阶段详细产出

### P1：网络与系统基础（第 1-4 周）

**目标**：能独立搭建一个小型网络实验环境，并用抓包工具解释常见协议。

**项目**：`netlab-basics`

- 3 台虚拟机：客户端、服务器、防火墙 / 路由器；
- 配置 VLAN、DHCP、DNS、NAT；
- 用 Wireshark 抓包分析 TCP 三次握手、DNS、HTTP；
- 输出：拓扑图、配置脚本、抓包报告、README。

**验收**：

- [ ] 3 节点互通；
- [ ] VLAN 隔离验证；
- [ ] 至少 5 个抓包分析；
- [ ] 新人按 README 可复现；
- [ ] 源码 / 配置提交到 GitHub。

### P2：安全运营（第 5-8 周）

**目标**：能搭建一个最小 SOC 实验环境，写出可触发的检测规则并完成一次事件响应演练。

**项目**：`soc-lab`

- 部署 Wazuh / ELK 或同类 SIEM；
- 部署 Suricata / Zeek；
- 设计 10 条检测规则，映射 MITRE ATT&CK；
- 模拟 3 个攻击场景（暴力破解、Web 扫描、异常登录）；
- 写事件响应报告。

**验收**：

- [ ] 10 条规则全部可触发；
- [ ] 记录命中率 / 误报率；
- [ ] 事件报告含时间线、影响、遏制、根除、复盘；
- [ ] 有仪表盘截图；
- [ ] 规则和测试脚本可复现。

### P3：AI 时代安全与求职（第 9-12 周）

**目标**：能按 OWASP LLM Top 10 设计测试用例，完成防护前后对比，并把项目整理成可展示的作品集。

**项目 A**：`llm-security-lab`

- 按 OWASP LLM Top 10 设计测试用例；
- 测试 Prompt Injection、敏感信息泄露、输出处理不当、过度代理、系统提示泄露、RAG / 向量安全等；
- 实现至少 2 种防护（输入过滤、输出过滤、权限限制、工具白名单等）；
- 对比防护前后的拦截率 / 误报率；
- 写模型卡和安全评估报告。

**项目 B**：`jd-insight`（本课程作业）

- 数据筛选 / 清洗 / 脱敏；
- Qwen 抽取 + 人工标注 + P/R/F1；
- 正则 baseline 对比与误差分析；
- 目标岗位画像与学习路径。

**验收**：

- [ ] 至少复现 5 类 LLM 风险；
- [ ] 有防护前后对比数据；
- [ ] 引用 OWASP LLM Top 10 / NIST AI RMF 具体条目；
- [ ] 3 个置顶项目有 README、截图、复现命令；
- [ ] 每个项目有 1~2 分钟演示。

## 4. 作品集

| 项目 | 展示能力 | 仓库 |
|---|---|---|
| `jd-insight` | 数据清洗、LLM 抽取评估、可视化、报告 | https://github.com/yclv9921-cloud/jd-insight |
| `soc-lab` | 安全运营、检测规则、应急响应 | 计划中 |
| `netlab-basics` | 网络基础、Linux、抓包 | 计划中 |
| `llm-security-lab` | AI 安全、OWASP LLM Top 10 | 计划中 |

每个项目 README 至少包含：

- 问题背景；
- 架构图；
- 环境与部署；
- 关键结果（指标 / 截图）；
- 局限；
- 复现命令；
- 许可证。

## 5. 求职转化

- [ ] 简历按目标岗位 JD 关键词定制；
- [ ] 每个项目准备 1~2 分钟演示；
- [ ] 2 篇技术博客（如“我用本地 Qwen 评估 300 条安全 JD”“OWASP LLM Top 10 实战”）；
- [ ] 3 次模拟面试；
- [ ] 20 家目标公司投递清单；
- [ ] 证书规划：优先关注 CISP、CISSP、CISA 等样本中出现过的证书，不盲目堆砌。

## 6. 学习资源

- 网络：Cisco NetAcad、GNS3 / EVE-NG、Wireshark 文档；
- Linux / 基础：OverTheWire Bandit、Linux Journey；
- Web 安全：PortSwigger Web Security Academy、OWASP Juice Shop；
- 蓝队：TryHackMe Cyber Defense、LetsDefend、Wazuh / Suricata 文档；
- AI 安全：OWASP GenAI Security Project、NIST AI RMF、MITRE ATLAS；
- 标准：NIST CSF 2.0、NIST SP 800-61r3、等保 2.0。
