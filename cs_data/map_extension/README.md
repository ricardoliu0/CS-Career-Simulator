# 年度阵容补充核对

仅供内部核验。数据源 https://github.com/No-user345/cs2-pro-predictor/tree/336abcb66bb6f80ebea8be69f86bfb837ca43140 的 cs2_predictor.db
SHA-256 176dbbb30a84fcd85d36f359aa4b7155ec3439865d33e05ea9b1a2eb5671ba26。未运行第三方代码。原始数据库与衍生数据的再分发授权未确认。
周榜来自 setup_cs.py 和 annual_teams.py。旧资料来源、推断方式见 ../map_check/README.md。

- summary.csv 前两项按新来源的不同比赛编号和地图名计数。2023 年只新增 10 月 4 日起的数据。2024、2025 年有跨全年样本，未证实完整。ok 要求两队各五个不同且可查的选手编号，双方无重叠，并排除无效地图、比分及归属冲突。异常地图不计入双方，原因见 exceptions.csv。
- evidence.csv 为新来源的分队明细，一图两行。match_id 是比赛编号，不能与旧表的 mapstatsid 关联。队名和昵称可能变化，以编号为准。in_annual 表示是否属于现有年度候选池。保留其他战队的比赛证据，不据此自动扩大年度池。
- comparison.csv 比较已有战队赛季的两种候选。2023 年合并截至 7 月 13 日的旧样本和 10 月 4 日起的新样本。7 月 14 日至 10 月 3 日空缺。旧数据中可推定的五个编号参与合并，只有昵称的另列。early_maps、new_maps 分列两来源可用的图数。excluded_new_maps 是该队在新来源被排除的图数，不含数据源本身缺失的地图。
- lineups.csv 按五个选手编号的无序组合统计。is_leader=1 包括全部并列第一。地图数并列时需另查重大赛事，暂不决定。姓名顺序不代表分工。
- agree 和 different 仅比较双方各自唯一且能对应编号的候选。map_tie 为图数并列，no_weekly_five 为缺周榜完整五人组，one_of_ties 和 outside_ties 指是否命中周榜并列之一，check_names 为领先组合只有昵称，no_data 为无可用五人组。covered 包含任意可用五人组，不代表已确定主力。
- sample_2025.csv 单独试算三名选手的对手排名，不限制己方。prior 用比赛日前最近一期，same_day_allowed 允许使用比赛当天的榜单。两者都未核实发布时间。unknown 表示未找到对手排名，over_7_days 为榜单距比赛超过七天的图数，已含在各类中。reference_top50 引用已有核对样本。图数相同不保证地图集合或统计标准完全一致。
- 阵容统计涵盖全部对手。未计算年度对 TOP50 的 Rating、Z-score 或概率，不替代第四版的评分基准。
