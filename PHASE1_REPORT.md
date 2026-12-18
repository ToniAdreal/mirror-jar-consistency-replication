# JSS 线 PHASE1 报告：Maven Central 公共镜像制品一致性分层抽样测量

- 目标刊：Journal of Systems and Software
- 合同：EXPERIMENT_CONTRACT.md（2026-12-18 冻结）
- 抓取时间窗：2026-12-18T17:35:07Z 至 17:59:49Z（文件抓取；元数据抓取在此之前同日完成）
- 数据：data/sample_list.csv（SHA-256 09eedfe1202887103e0f5640320160acda590c102b13168cfc5cbcdc30ad46f5）、data/file_records.csv（5,856 行）、data/metadata_records.csv（488 行）、data/summary.json（scripts/analyze.py 生成）
- 先导的 3 对 JAR 抽查不进入任何数字。

## 1. 样本

- 构件宇宙 120 个加后备 20 个（scripts/sample.py 冻结）；7 个坐标因 groupId 写错或 metadata 404 失败并逐条登记（commons-codec、commons-fileupload、commons-validator、commons-cli 及后备 commons-jxpath、commons-net、commons-dbutils），后备按序补入。最终 122 个构件、366 个构件版本（种子 20261218，每构件按版本时间三分位各抽 1 版）。
- Central 侧 JAR 可下载 363/366（≥300 门槛满足）。3 个版本在 Central 与三家镜像全部 404：org.testng:testng 5.9、org.hibernate:hibernate-core 6.2.23.Final、7.4.12.Final（Central metadata 列出该版本但 JAR 不存在，镜像忠实同步了 404）。此 3 版记 NO_BASELINE，不进入比较分母。
- 年份层（按 Central JAR Last-Modified）：<2015 共 86 版、2015–2020 共 141 版、≥2021 共 139 版。大小三分位：small 123、medium 122、large 121。
- 可比比较（双源完成哈希）：4,365 个（版本×文件×镜像）。3 个 Google 大 JAR 初次抓取超 120 秒截止（kafka-clients 3.9.2、sqlite-jdbc 3.31.1 与 3.53.1.0），经延长截止复测（data/recheck3.log）三者 SHA-256 与 Central 逐一相同，回填后计入分母。

## 2. 冻结数字与判定

### RQ1 内容一致性

- 主终点（全部文件）：内容不一致 59/4,365 = 1.35%，Wilson 95% CI [1.05%, 1.74%]，59 例全部经二次下载复核确认。
- 分文件类型：JAR 0/1,089（95% 上界：rule of three 0.28%）；POM 0/1,098（上界 0.27%）；jar.sha1 29/1,089 = 2.66% [1.86%, 3.80%]；jar.md5 30/1,089 = 2.75% [1.94%, 3.91%]。
- 分镜像（全部文件）：Google 0/1,455（上界 0.21%）；阿里云 36/1,455 = 2.47% [1.79%, 3.41%]；华为云 23/1,455 = 1.58% [1.06%, 2.36%]。
- 判定：抽样范围内未检出 JAR/POM 制品内容不一致（零事件，按合同给置信上界，不声称镜像普遍一致）；检出的不一致全部位于校验文件字节层，见 RQ2。

### RQ2 校验文件一致性

- 校验文件字节不一致 59/2,178 = 2.71% [2.11%, 3.48%]（阿里云 36 例、华为云 23 例、Google 0 例）。
- 59 例的声明校验值与 Central 逐一相同（59/59 agree，0 disagree）：差异纯属格式。字节级取证（华硕机 data/diffs/ 留存双份副本）：Central 旧式校验文件带 "  -\n" 后缀（如 logback-classic 0.2.5 的 jar.sha1，44 字节），阿里云与华为云剥除后缀（40 字节）；另一类 Central 无尾随换行（40 字节），阿里云前置 CRLF（42 字节）。阿里云字节差以 +2 为主（28 例），华为云以负差为主（剥除后缀与换行）。
- 校验值不符（同源 JAR 实算 SHA-1/MD5 与同源校验文件声明值不符）：0/2,898（上界 0.10%）。即镜像分发的校验值处处自洽，校验链未断。
- 判定：校验文件存在系统性格式重写（镜像侧规范化），但校验语义一致；以字节哈希比对校验文件的客户端会误报，解析声明值比对则无碍。

### RQ3 元数据一致性

- 版本列表滞后：Google 3/122 个构件各缺 1 个最新版本（logback-classic 1.6.10、amqp-client 5.39.0、mapstruct 1.7.0.RC1）；华为云 2/122（logback-classic 1.6.10、amqp-client 5.39.0）；阿里云 0/122。
- latest 字段：阿里云 101/122 个构件的 metadata 缺失 <latest> 元素（release 字段与 Central 一致者 120/122）；华为云 21/122 latest 不同，其中 amqp-client 的 latest 为 6.0.0-SNAPSHOT（快照泄漏进 latest）；Google 3/122（与版本滞后同批）。
- HTTP 头（内容一致的 4,306 个比较内）：Last-Modified 与 Central 不同 4,306/4,306（100%，镜像普遍改写）；ETag 不同 2,851/4,306（66.3%）；Content-Length 头不同 0 例。判定：头差异是镜像实现常态，不构成内容不一致证据；以 Last-Modified 做新鲜度判断的工具在镜像上失效。
- 404：除 3 个全源 404 的基线失败版本外，镜像侧 MISSING_404 为 0。

### RQ4 分层差异

- 年份层（全部文件口径，事件均为校验文件格式差异）：<2015 为 21/1,032 = 2.03% [1.33%, 3.09%]；2015–2020 为 36/1,692 = 2.13% [1.54%, 2.93%]；≥2021 为 2/1,641 = 0.12% [0.03%, 0.44%]。时间三分位同向：旧层 39/1,455 = 2.68%、中层 12/1,455 = 0.82%、新层 8/1,455 = 0.55%。格式差异集中于旧版本，与旧式校验文件格式（带后缀/无换行）被镜像规范化的解释一致。
- 大小层：small 1.17%、medium 1.37%、large 1.52%，区间重叠，无可分辨差异。流行度层：high 1.38%、mid 1.32%，无差异。
- 判定：不一致（校验格式层）与版本年代相关，与大小、流行度无关；JAR/POM 内容层各层均为零事件。

## 3. 结论（按合同判定口径）

- 支持「抽样范围内制品内容一致」：JAR 与 POM 在三家公共镜像上与 Central 逐字节一致（0/1,089 与 0/1,098，上界约 0.28%）。
- 支持「校验文件字节不一致但语义一致」：2.71% 的校验文件被镜像重写格式，声明值 100% 一致、校验链 0 不符。这是本轮的主要新信号：镜像一致性须分内容层与格式层报告，只比文件哈希会高估风险，只比声明值会漏掉格式重写这一事实。
- 支持「元数据轻度滞后与字段语义差异」：版本列表滞后局限于个别最新版本（Google/华为云各 2–3 个构件），阿里云系统性缺失 <latest>，华为云出现快照泄漏进 latest。
- 不支持「镜像内容已被篡改或损坏」类主张：无任何确认的制品内容差异。

## 4. 效度威胁

- 抽样框为 122 个构件的人工宇宙（高流行度与常用库为主），结论只覆盖抽样框与抓取时间窗；长尾构件、小众 groupId 未覆盖。
- 镜像可用性与口径为抓取时点状态；版本滞后是时点量，数小时后可能自愈。
- Last-Modified 年份层依赖 Central 头字段；个别构件的 Last-Modified 可能为迁移时间而非发布时间，年份层为近似分层。
- 3 个基线失败版本显示 Central metadata 与制品存在性之间本身有缺口，本实验将其排除在分母外并单独报告，不归因于镜像。
- 抓取经华硕机代理出口，Google 大文件初测超时已用延长截止复测闭环；其余比较均有完整哈希。
- 协议工程修订：下载脚本 v1（urllib）因逐请求新建 TLS 过慢，改 v2（持久连接、120 秒单文件截止、JSONL 断点）；样本、数据源、文件类型、分类与判定口径未变，修订记录于 scripts/download2.py 头注。

## 5. 去向建议

成稿（JSS）。主张收窄为三层一致性模型：内容层零不一致（带置信上界）、校验格式层系统性重写但语义自洽、元数据层轻度滞后与字段语义差异。图件按 FIGURE_BRIEF.md 的 18 图规格执行（前 2 张框架图与逻辑图，参考图走 ChatGPT「图片生成器」High 档只定版式）；参考文献 61 篇已核实（LITERATURE_CHECK.md）。成稿前建议补一轮纵向复测（同一冻结样本、间隔数周）以刻画元数据滞后的持续时间，本轮数据可作基线。

## 6. 文件清单

- EXPERIMENT_CONTRACT.md、PHASE1_REPORT.md（本文件）、FIGURE_BRIEF.md、LITERATURE_CHECK.md
- scripts/sample.py、scripts/download.py（v1，存档）、scripts/download2.py（执行版）、scripts/analyze.py、scripts/patch_recheck.py、scripts/recheck3.py、scripts/lit_check.py、scripts/lit_search.py、scripts/build_lit.py
- data/sample_list.csv、data/sample_manifest.json、data/file_records.csv、data/metadata_records.csv、data/summary.json、data/file_checkpoint.jsonl、data/recheck3.log、data/lit_crossref_raw.json、data/lit_search_raw.json
- 差异文件双份副本留存于华硕机 /home/instinct/sqj-work/handoff/jss/data/diffs/（116 个文件），本地工作区不存 JAR 本体。
