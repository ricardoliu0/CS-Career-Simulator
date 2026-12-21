# 2016–2026 年度数据库
正式入口 annual.sqlite 的 team_seasons、player_year、historical_special_events。四份 CSV 为核心表的同版导出，请勿重复导入。旧模拟脚本尚未改接。本目录只合并年度层，比赛、逐图、周排名仍由原历史库与 export_2026 提供。
- annual_pool 用 year 和 key 联合匹配。1889 个赛季，2016–2025 共 1706，2026 共 183。2026 只供延续生涯，选出道年须限制 2016–2025。2026 国籍地区字段待接入，历史 ID 提示有 1499 个非数字占位，不能当作正式编号。
- roles_top1_50 共 697 行，主狙兼指挥 82 行。TOP51–100 共 1192 行尚无职责。team_seasons 以左连接保留全部战队。2026 的 Oramond 主狙推断，指挥仅模拟占位。igl_audit_2016_2025、simulation_only_2016_2025、igl_2026、awp_2026 保留来源标记。
- historical_special_events 为 122 条原记录和 9 条增量。lineup_2026_potential_events 及 weekly_links 仅是线索，不重复入库。
- player_year 共 9863 行，按 year、player_id 匹配。统一 TOP30。2025 采用复算最终分并重算等级，无 TOP30 明细时 maps、raw_score、reference 留空，不能按零处理。2026 逐图截至 8 月 28 日，周榜截至 12 月 14 日。2026 评分和阵容审计见 rating_2026_ 和 lineup_2026_ 前缀表。
- 新增数据时优先在能减少对话处理量时利用 Codespaces 计算并回传小结果，否则由助手计算。无法保证节省额度。对话较长或阶段结束时主动提示换窗口并交接，无法精确读取剩余上下文或保证压缩前提醒。
复算脚本备份位于 rebuild，需在含原依赖的项目根目录运行 refresh_2026.py。复算会生成阶段目录，不会自动更新正式库。
