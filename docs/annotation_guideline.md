# 人工标注指南

## 1. 标注对象

- 文件：`data/annotations/gold.csv`
- 抽样：脚本从清洗数据中固定随机抽取 60 条（`--seed 42`）
- 你需要填写：
  - `job_family`：从 `config/skills.json` 的 7 个类别中选 1 个；
  - `ai_related`：1 表示 JD 涉及 AI/大模型/LLM/生成式 AI（不限于安全），0 表示不涉及；
  - 20 个技能列：JD 中明确出现或作为岗位职责/任职要求清晰表达该技能，填 1；否则填 0；
  - `notes`：拿不准时记录，便于后续讨论。

## 2. 通用规则

1. **看全文**：包括岗位标题、岗位职责、任职要求，不要只看标题。
2. **明确提及即可**：出现“熟悉 Linux”“了解 WAF”都算 1；不区分硬性/加分项。
3. **不要凭常识补全**：JD 没提 TCP/IP，不能因为它是网安岗位就默认标 1。
4. **隐含但明确**：如“负责等保测评”可以标 `compliance`；“负责日志告警研判”可以标 `siem`。
5. **粒度统一**：只判断该技能是否出现，不判断水平高低；不要把“精通 Python”与“会 Python”区分开。
6. **证书单列**：证书信息不填进技能列（例如 CISP 不算 `compliance`，除非正文同时提到等保/合规）。
7. **技能可以多选**：一条 JD 可以同时有多个技能。
8. **不要留空**：每个技能列只能填 1 或 0。

## 3. 岗位类别定义

| 类别 | 典型标题/关键词 |
|---|---|
| 网络工程师 | 网络工程师、网络运维、网络实施、路由交换、数通 |
| 网络安全工程师 | 网络安全工程师、信息安全工程师、安全运维、安全建设、安全服务 |
| 安全运营 | 安全运营、SOC、安全监测、应急响应、事件研判、蓝队、护网 |
| 渗透测试 | 渗透测试、红队、Web 安全、攻防演练、漏洞挖掘、代码审计 |
| 云安全 | 云安全、云平台安全、容器安全、云原生安全 |
| AI安全 | 大模型安全、AI安全、模型安全、内容安全、AI代码安全、Agent安全 |
| 其他 | 以上都不明显，或明显是其他方向 |

> 如果标题同时包含多个方向，按**主要职责**选一个。例如“安全运营工程师（渗透方向）”但职责主要是监控告警，选安全运营。

## 4. 20 个技能定义

| key | 技能 | 标注为 1 的典型情况 |
|---|---|---|
| linux | Linux | Linux、Unix、CentOS、Ubuntu、麒麟、统信、RHEL |
| windows | Windows | Windows Server、域控、Active Directory |
| tcpip | TCP/IP | TCP/IP、OSI、IPv4/IPv6、DNS、DHCP、ARP、网络协议 |
| routing | 路由交换 | VLAN、OSPF、BGP、STP、交换机、路由器、数通、静态路由 |
| firewall | 防火墙 | 防火墙、iptables、安全网关、边界防护、ACL、堡垒机 |
| waf | WAF | WAF、Web 应用防火墙 |
| idsips | IDS/IPS | IDS、IPS、入侵检测、入侵防御、Snort、Suricata、Zeek |
| siem | SIEM/日志分析 | SIEM、SOC、日志分析、ELK、Splunk、Wazuh、态势感知、告警研判 |
| vuln | 漏洞扫描/评估 | 漏洞扫描、漏扫、漏洞管理、Nessus、OpenVAS、AWVS、基线检查、风险评估 |
| pentest | 渗透测试 | 渗透测试、红队、Web 安全、漏洞利用、提权、内网渗透、代码审计、CTF |
| incident | 应急响应 | 应急响应、事件响应、入侵排查、溯源、取证、护网、重保 |
| compliance | 等保/合规 | 等保、等级保护、合规、网络安全法、数据安全法、ISO27001、审计 |
| cloud | 云安全 | 云安全、阿里云/华为云/腾讯云/AWS/Azure、私有云、混合云、虚拟化、云原生 |
| python | Python/Shell | Python、Shell、Bash、PowerShell、脚本、自动化脚本 |
| database | 数据库 | MySQL、Oracle、SQL Server、PostgreSQL、Redis、MongoDB、SQL |
| container | 容器/K8s | Docker、Kubernetes、K8s、容器安全、镜像安全 |
| crypto | 密码学/PKI | 密码学、加密、解密、PKI、TLS/SSL、国密、数字签名、密钥管理 |
| datasec | 数据安全 | 数据安全、数据脱敏、数据分类分级、DLP、数据防泄漏、隐私保护 |
| llmsec | AI/LLM安全 | AI 安全、大模型安全、LLM 安全、Prompt 注入、RAG 安全、模型供应链、内容安全 |
| netauto | 网络自动化 | 网络自动化、Ansible、Terraform、NETCONF、SDN、DevOps、CI/CD |

## 5. 容易混淆的边界

- **AI 相关 vs AI/LLM 安全**：
  - JD 只是提到“使用 AI 工具提效”“了解大模型” → `ai_related=1`，但 `llmsec` 不一定为 1；
  - JD 明确要求“大模型安全”“Prompt 注入防护”“RAG 安全” → `llmsec=1`。
- **等保/合规 vs 数据安全**：
  - “等保测评”“等级保护” → `compliance=1`；
  - “数据分类分级”“数据脱敏”“DLP” → `datasec=1`；
  - 两者同时出现可以同时为 1。
- **防火墙 vs WAF**：
  - 防火墙/iptables/ACL → `firewall=1`；
  - Web 应用防火墙/WAF → `waf=1`。
- **SIEM vs IDS/IPS**：
  - 日志、告警、SOC、态势感知 → `siem=1`；
  - 入侵检测/防御、Snort/Suricata → `idsips=1`。
- **证书**：
  - “持有 CISP”“Security+ 优先”只写入 `certificates` 字段，不自动算某个技能。

## 6. 建议流程

1. 先标 5 条，检查对规则的理解是否一致；
2. 再标剩下 55 条；
3. 如果有同学，互相抽 10~20 条复核，记录分歧；
4. 完成后运行：

```powershell
python run.py evaluate
```

如果 `evaluate` 提示技能列有空格，回到 `gold.csv` 补齐。

## 7. 可选：一致性检查

如果两人各标了一份文件，可计算：

- 岗位类别一致率；
- 技能单元格一致率；
- 每条 JD 技能集合的 Jaccard 相似度。

时间不够可跳过，但在报告中写“未做双人标注，这是局限之一”。
