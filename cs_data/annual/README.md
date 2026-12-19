# 年度队伍与候选阵容

来源是 setup_cs.py 建立的 cs_history.sqlite，周榜来自 https://github.com/julienc91/hltv-ranking/tree/rankings 。
这些表按周榜统计，不能用来代替年度同场地图数。按第四版第 48 条，年度主阵容认定需另外核实一起打图最多的完整五人组，并列时看重大赛事出场。周榜不能确认 T 方位置和 IGL。决赛按当届名单处理。

- annual_teams.csv 每年每个曾被观测到进入前 100 的队伍一行。year 与 team_id 联合标识。last_name 是年内最后一次出现的名称。first_top100、last_top100 和 top100_weeks 仅限进前 100 的记录。observed_weeks 与完整名单计数使用该队该年所有可见周榜，包括跌出前 100 后的记录。best_rank 是观测到的最好名次。top100_depth_weeks 统计当年列满 100 队的快照数。未观察到不等于不合格。
- weekly_lineups.csv 收录所有完整的五人组合。按选手编号排序，忽略页面顺序。is_leader=1 指观测次数最多的组合，并列全部保留。team 表中的唯一候选仅在独占第一时填入。单周只出现一次也保留，由 lead_weeks 标注样本量。first_seen 至 last_seen 之间可能断开。
- player_weeks.csv 保留各队当年每名选手上榜的起止日期及出现期数，包含不满五人的周记录。日期不是合同日期。昵称使用该队该年最后一次出现时的写法。
- yearly_summary.csv 列出每年收录范围及候选状态。2015 仅作开局参考，2016–2025 属于首次出道窗口，2026 只延续已有生涯。2024-09-09 以前每期最多 30 队，早期不能据此还原全部前 100 队。

status 三种取值为 unique（独占周榜第一）、tie（并列）、missing（没有完整五人组）。三类都还需要实际同场图数核验。所有 CSV 为 UTF-8。重复执行时会重新生成同名文件，人工校对结果请另存。
