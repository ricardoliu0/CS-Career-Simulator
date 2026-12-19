# 年度五人组交叉核查

来源为 https://github.com/tedtay/CS-GO-Pro-Matches-Comprehensive-Dataset/tree/ce8a5f242a768c5698f8068828eeedc4fc134db1 下 scraped_data 的两张表。周榜和战队 ID 来自 setup_cs.py 生成的数据库。结果仅用于项目内部核对。按地图 ID 去重，用源表日期按自然年分组，比赛双方各计一次。不筛对手强度。2023 年只到 7 月 13 日，2024–2025 年无数据。2016–2022 年跨全年，仍可能漏图。

- comparison.csv 逐队对照。先看 result 为 different 的行。weekly_lead_weeks 为周榜出现期数，lead_maps 为来源中最多同场图数，linked_maps 是该队能组成五人的地图数，missing_or_invalid_maps 是已匹配队名但缺少有效五人或无法判断归属的图数，lead_margin 为第一组领先第二组的图数（仅一组时对零计算）。并列保留全部候选，不填唯一名单。
- map_lineups.csv 保留全部组合与图数，map_evidence.csv 给出单图证据，可按 mapstatsid 复查。unlinked_teams.csv 包含周榜未收录的低排名队伍和可能的别名，不能一律判为错误。
- summary.csv 的结果互斥。agree 表示两种唯一候选相同，different 表示不同，one_of_ties 表示命中周榜并列组合之一，outside_ties 表示与周榜所有并列组合不同。map_tie 是同场图数并列，需再核对重大赛事。check_names 表示第一组的身份待核，no_weekly_five 表示缺周榜五人组，no_linked_five 表示无可关联的五人记录，outside_source 表示超出来源时间范围。
- 队名经大小写和空格归一化后在当年唯一才关联，另将 Ninjas in Pyjamas 与当年的 NIP（4411）对应。赛程的队伍顺序可能与逐图表不一致。用当年同队周榜昵称分别检查两侧，每侧只计算唯一对应的不同编号。较多的一侧至少命中 3 人且比另一侧多 2 人及以上时才采用，双方争用同一侧时两者均记为 side_conflict，未达标记为 unclear_side，不计入组合。hits_first 和 hits_second 为两侧命中数，reversed 表示按相反顺序关联。该筛选可能漏掉之前从未上周榜的阵容，结果是可匹配样本中的候选。五个昵称都能在同年同队唯一对应五个不同 ID 时，标为 inferred 并按推定编号合并。其余完整组合按五个昵称单独计数，标为 names_only。昵称顺序不对应 T 方分工。重名、别名、源表两侧顺序、缺图仍需复核。不能据此确定官方主阵容，不能用单图评分均值替代年度 TOP50 Rating。
- 本工具只重新生成 cs_data/map_check 中同名文件。手工复核请另存，缓存保存在 cs_data/map_sources。来源项目附带的许可文本见 source_LICENSE.txt，第三方数据再分发范围需另行核实。
