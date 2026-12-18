# JSS 线期刊核查（2026-12-18）

稿件：Maven Central 公共镜像制品一致性分层抽样测量（内容层零不一致带置信上界、校验格式层系统性重写但语义自洽、元数据层轻度滞后）。

## 选定期刊：Journal of Systems and Software（Elsevier）

- Scope 契合：JSS 覆盖软件工程各方面，含软件系统、软件质量与实证研究；本稿为软件分发与供应链完整性的实证测量，属其核心收稿范围。JSS 本刊已有 Maven 仓库实证先例（Raemaekers et al. 2017, Semantic Versioning and Impact of Breaking Changes in the Maven Repository, JSS 129），同类测量稿在本刊有明确归宿。
- 零事件主结果呈现口径：本稿主终点分子非零（全部文件口径 59/4365，全部为校验文件格式差异）；制品内容层（JAR 0/1089、POM 0/1098）为零事件，按合同以 rule of three 给 95% 置信上界（约 0.28%），不声称镜像普遍一致。JSS 对实证稿要求结论与证据强度匹配，该口径可直接写入结果与效度威胁。
- 模板：Elsevier elsarticle（本地已由 CTAN elsarticle 包生成 elsarticle.cls 与 elsarticle-num.bst，置于 manuscript/）。单栏 review 模式排版（投稿稿式），参考文献数字编号（elsarticle-num）。
- 摘要结构：非结构化摘要，上限 250 词；关键词 1–7 个；Highlights 3–5 条、每条 ≤85 字符（投稿时单独提交，成稿内附 highlights 段）。
- AI 披露政策：Elsevier 要求在参考文献前设 "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process" 一节声明 AI 使用（工具名与用途）；AI 生成的说明性图片须在图注中披露。本稿 AI 披露定版句（"AI-assisted tools were used for language editing and figure design. All numbers come from frozen experimental records."）置于该节；图件由脚本从冻结数据渲染，参考图仅定版式，图注写明数据来源文件。
- 零费用：JSS 为混合刊，订阅路线不收出版费（ScienceDirect 期刊页明示 "Subscription: No publication fee charged to authors"；开放获取 APC 约 USD 3,670–3,820，为可选付费项，本稿走订阅路线，零费用）。核查来源：ScienceDirect 期刊 Insights 页与 Elsevier Journal Finder 页（2026-12-18 检索）。

## 备选排序

1. Information and Software Technology（IST，Elsevier）：同为订阅路线零费用，软件工程实证 scope 契合；但 IST 要求结构化摘要（Context/Objective/Method/Results/Conclusion）且对实证稿篇幅与结构要求更严，作为 JSS 拒稿后的第一备选。
2. Empirical Software Engineering（EMSE，Springer）：订阅路线零费用，实证方法学导向强；但本稿为测量型报告（无新方法），与 EMSE 偏好的方法学贡献契合度低于 JSS/IST，作为第二备选。转投前须按 EMSE 的 replication 与数据可用性要求补强。

## 结论

JSS 为首选：scope 直接契合、同刊有 Maven 实证先例、订阅路线零费用、elsarticle 模板本地可用。投稿前 7 天内复核 Guide for Authors 的费用与格式条款。
