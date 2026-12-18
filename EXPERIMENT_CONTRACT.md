# JSS 线实验合同：Maven Central 公共镜像制品一致性分层抽样测量

- 目标刊：Journal of Systems and Software (JSS)
- 冻结时间：2026-12-18（Asia/Shanghai，实验执行前冻结；冻结后样本清单哈希另行记录于 data/sample_manifest.json）
- 执行者：JSS 线实验执行者（Muse）；下载在华硕机主机侧进行，分析脚本可隔离运行
- 先导背景：Instinct 先导仅抽查 3 对 JAR 的 SHA-256 一致，不作结论。本合同为正式抽样，先导数字不进入任何结论。

## 1. 研究问题

RQ1（内容一致性）：公共 Maven 镜像分发的制品文件（JAR、POM）与 Maven Central 官方仓库同坐标文件是否逐字节一致？
RQ2（校验文件一致性）：镜像分发的官方校验文件（.sha1、.md5）是否与 Central 一致，且与同源制品文件的实算校验值相符？
RQ3（元数据一致性）：镜像的 maven-metadata.xml 版本列表、latest/release 字段是否滞后于 Central？HTTP 头（Content-Length、ETag、Last-Modified）差异的形态如何？
RQ4（分层差异）：不一致（如有）是否与版本年份、文件大小、构件流行度层相关？

## 2. 数据源（跑前实测，2026-12-18 华硕机主机侧）

- 官方仓库：https://repo.maven.apache.org/maven2 （repo1.maven.org 同源，本实验以 repo.maven.apache.org 为准）
- 镜像 M1（Google）：https://maven-central.storage-download.googleapis.com/maven2 （实测 200，Content-Length 与官方一致）
- 镜像 M2（阿里云）：https://maven.aliyun.com/repository/public （实测 200；mirrors.aliyun.com/nexus/content/groups/public 对探针路径返回 404，不采用）
- 镜像 M3（华为云）：https://repo.huaweicloud.com/repository/maven （实测 200，Content-Length 与官方一致）
- storage-download.googleapis.com/maven2 对探针返回 403，不采用；采用其 maven-central 子域形态。

## 3. 抽样框与采样方法（可复现）

- 构件宇宙：脚本 scripts/sample.py 内冻结的 120 个构件坐标（groupId:artifactId）加 20 个后备坐标，覆盖 Apache Commons、Spring、Jackson、Netty、Kafka、Lucene 等高流行度构件与中小型工具库；构件按字母序与流行度层混合选取，清单随脚本冻结。
- 版本枚举：逐构件抓取 Central 的 maven-metadata.xml，解析全部版本；剔除含 SNAPSHOT、alpha、beta、rc、milestone、preview、dev（不分大小写）的预发布版本。
- 分层抽样：每构件将其发布版本按 metadata 顺序（发布时间序）等分为 3 个时间三分位（旧/中/新），以固定种子 20261218 的伪随机数在每层各抽 1 个版本。目标样本量 120×3=360 个构件版本（落在 300–600 区间）。
- 年份分层（分析层）：下载阶段记录 Central JAR 的 Last-Modified，年份层为 <2015、2015–2020、≥2021；大小分层按 Central JAR Content-Length 三分位；流行度层按宇宙清单标注的 tier（high/mid）。
- 后备规则：构件 metadata 抓取失败或可用版本 <3 时，逐条登记原因并按后备清单顺序补入，直至版本样本 ≥300；补入与剔除全部写入 data/sample_manifest.json，不静默丢弃。
- 冻结：样本清单（data/sample_list.csv）生成后计算 SHA-256 并记入 manifest，此后不再增删样本；下载失败逐条登记，不以新样本替换。

## 4. 测量协议

- 每样本版本、每数据源抓取 4 类文件：<artifact>-<version>.jar、.pom、.jar.sha1、.jar.md5；每构件、每数据源另抓 maven-metadata.xml 一份。
- 每文件记录：HTTP 状态、Content-Length、ETag、Last-Modified、实测字节数、SHA-256、SHA-1、MD5、抓取时间戳（UTC）、最终 URL、错误类型。
- JAR/POM 本体不落本地工作区：下载脚本流式计算哈希后丢弃本体；仅当某文件与 Central 的 SHA-256 不一致时，保留该文件双份副本于华硕机侧 data/diffs/ 供取证复核。
- 礼貌抓取：并发 ≤6，请求带研究用途 User-Agent，失败重试 1 次（间隔 5 秒），全程记录时间戳；不绕过任何访问控制。
- 复核规则：任何 CONTENT_DIFF 在记入结论前须二次独立下载复核一次，两次均不一致才确认；复核结果单独登记。

## 5. 不一致分类（判定口径，跑前冻结）

以 Central 为基准，逐（版本×文件×镜像）比较：
- IDENTICAL：SHA-256 与 Central 相同。
- CONTENT_DIFF：HTTP 200 且 SHA-256 不同（复核后确认）。
- SIZE_DIFF：实测字节数不同（CONTENT_DIFF 的子标记，单独计数）。
- CHECKSUM_FILE_DIFF：.sha1/.md5 文件内容（规范化首字段）与 Central 对应校验文件不同。
- CHECKSUM_MISMATCH：某源 JAR 实算 SHA-1/MD5 与同源校验文件声明值不符。
- MISSING_404：镜像返回 404 而 Central 为 200。
- HTTP_ERROR / TIMEOUT：其他非 200 或超时（重试后仍失败）。
- 元数据类（逐构件×镜像）：VERSION_LAG（Central 版本列表中存在而镜像 metadata 缺失的版本数）、LATEST_DIFF、RELEASE_DIFF、LASTUPDATED_LAG_HOURS。

## 6. 判定门槛与统计口径（跑前冻结）

- 主终点：内容不一致率 = CONTENT_DIFF 数 / 成功完成双源下载的（版本×文件×镜像）比较数；报告 Wilson 95% 置信区间。
- 若主终点分子为 0：结论为「抽样范围内未检出内容不一致」，并以 rule of three 给出 95% 置信上界 3/n；不得声称镜像普遍一致。
- 若分子 >0：结论为「检出内容不一致」，逐条报告坐标、镜像、复核证据与分层分布，不外推总体率超过置信区间表述。
- 次终点：CHECKSUM_FILE_DIFF 率、CHECKSUM_MISMATCH 率、MISSING_404 率、VERSION_LAG 构件占比与滞后版本数分布、HTTP 头差异率（ETag/Last-Modified 与 Central 不同但内容相同者单列为「头差异、内容一致」）。
- 分层分析：按年份层、大小三分位、流行度层报告各层不一致率与计数；层间差异只作描述，不做显著性外推，除非层内事件数 ≥5。
- 退出条件：样本版本成功完成 Central 侧下载者 <300 时，本轮判定为样本不足，报告缺口并停，不补抽新样本改口径。

## 7. 效度与边界

- 结论只覆盖抽样框内构件与抓取时间窗；镜像内容随时间变化，抓取时间戳即结论的时间边界。
- Last-Modified 可能被镜像改写（实测华为云探针的 Last-Modified 与官方不同日），年份层以 Central 的 Last-Modified 为准，镜像头差异单独报告。
- 本实验不测构建可复现性、不测签名（.asc）验证、不测依赖解析行为；与已投稿稿件（Dynasties/SQJ/EMSE 方差/CCPE）无主张或图表重叠。

## 8. 交付物

EXPERIMENT_CONTRACT.md（本文件）、scripts/（sample.py、download.py、analyze.py）、data/（sample_list.csv、sample_manifest.json、file_records.csv、metadata_records.csv、summary.json）、PHASE1_REPORT.md、FIGURE_BRIEF.md、LITERATURE_CHECK.md。不投稿。
