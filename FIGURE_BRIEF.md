# JSS 线图件简报（15–18 图）

通用规则：每张 figure 先让 ChatGPT 调用「图片生成器」出参考图（指令必须明确提到「图片生成器」一词、High 档位、逐张输出），参考图只定版式与视觉，数据只来自冻结结果文件、由脚本渲染，绝不从生成图取数；图注写数据来源文件。正文引用位置为建议，成稿时按 JSS 模板调整。

| 图号 | 标题 | 图型 | 数据源文件与字段 | 要表达的结论 | 正文引用位置建议 |
|---|---|---|---|---|---|
| Fig. 1 | 系统框架图：官方仓库与公共镜像分发拓扑 | 框架图（框图+箭头） | 无数据字段（结构图）；节点：Maven Central、Google 镜像、阿里云镜像、华为云镜像、构建客户端 | 镜像是制品分发的信任边界，内容一致性是供应链完整性的前提 | 引言/背景 |
| Fig. 2 | 研究逻辑图：抽样—测量—判定流水线 | 流程图 | EXPERIMENT_CONTRACT.md 第 3–6 节口径；data/sample_manifest.json（seed、样本量） | 方法可复现：分层抽样、冻结口径、复核规则 | 方法 |
| Fig. 3 | 样本构成：版本年份层 × 大小层分布 | 堆叠柱状图 | data/summary.json：year_stratum_version_counts、size_stratum_version_counts | 样本覆盖 2015 前/2015–2020/2021 后与大小三分位 | 方法/样本 |
| Fig. 4 | 构件版本数时间三分位构成 | 柱状图 | data/sample_list.csv：tertile、n_versions_usable | 每构件旧/中/新三层各抽一版的实际分布 | 方法/样本 |
| Fig. 5 | 主终点：各镜像内容不一致率与 Wilson 95% 区间 | 森林图（点估计+区间） | data/summary.json：per_mirror.*.content_inconsistency（k、n、rate、wilson95） | 主结论：不一致率的量级与不确定度（零事件时显示 rule-of-three 上界） | 结果 RQ1 |
| Fig. 6 | 按文件类型的不一致率（jar/pom/sha1/md5） | 分组柱状图 | data/summary.json：per_file_kind | 校验文件与制品文件的不一致形态差异 | 结果 RQ1/RQ2 |
| Fig. 7 | 分类计数全景：IDENTICAL/CONTENT_DIFF/404/HTTP_ERROR | 堆叠条形图 | data/summary.json：classification_counts、per_mirror.*.classification_counts | 失败模式构成，区分内容问题与可用性问题 | 结果 RQ1 |
| Fig. 8 | 校验文件字节不一致率、声明值一致率与校验值不符率 | 三柱图+字节差直方图 | data/summary.json：checksum_file_diff、checksum_file_diff_declared_agree/disagree、checksum_mismatch；data/file_records.csv：bytes 差 | RQ2：格式重写但语义自洽，校验链完整 | 结果 RQ2 |
| Fig. 9 | 元数据滞后：各镜像缺失版本数分布 | 直方图/箱线图 | data/metadata_records.csv：versions_json（与 central 差集）；data/summary.json：metadata_lag | RQ3：版本列表滞后的普遍程度与极端值 | 结果 RQ3 |
| Fig. 10 | latest/release 字段差异构件占比 | 柱状图 | data/summary.json：metadata_lag.*.latest_diff_artifacts、release_diff_artifacts | 元数据指针层面的滞后 | 结果 RQ3 |
| Fig. 11 | HTTP 头差异但内容一致的构成（ETag/Last-Modified/Content-Length） | 柱状图 | data/summary.json：header_diffs_among_identical、identical_comparisons | 头差异多为镜像实现差异而非内容差异，避免误判 | 结果 RQ3 |
| Fig. 12 | 年份层不一致率 | 柱状图+区间 | data/summary.json：strata_year | RQ4：老版本是否更易不一致 | 结果 RQ4 |
| Fig. 13 | 大小层不一致率 | 柱状图+区间 | data/summary.json：strata_size | RQ4：大文件是否更易不一致 | 结果 RQ4 |
| Fig. 14 | 流行度层不一致率 | 柱状图+区间 | data/summary.json：strata_popularity | RQ4：高流行度构件的镜像同步质量 | 结果 RQ4 |
| Fig. 15 | 时间三分位不一致率 | 柱状图+区间 | data/summary.json：strata_tertile | 与年份层互证的时间维度 | 结果 RQ4 |
| Fig. 16 | 404 与基线失败清单构成（按镜像×文件类型） | 热力图 | data/file_records.csv：classification=NO_BASELINE、http_status=404 分组计数；data/summary.json：baseline_fail_versions | 可用性缺口的定位（全源 404 的 metadata—制品缺口） | 结果/效度 |
| Fig. 17 | 抓取时间窗与请求量时序（礼貌抓取证据） | 时序散点/折线 | data/file_records.csv：fetched_utc | 测量时间边界与抓取强度可审计 | 方法/效度 |
| Fig. 18 | 判定总览：四研究问题结论卡 | 汇总表图（四象限） | data/summary.json 全体主/次终点 | 一页收口：支持/不支持/上界 | 讨论/结论 |

注：若主终点为零事件，Fig. 5、12–15 改为「零事件+置信上界」呈现（点估计为 0、上界线为 3/n），图数不缩减；若某分层无可比样本，该图在成稿时合并并写明理由，不凑图。
