# 2016–2026 年度数据库
正式入口 annual.sqlite 的 team_seasons、player_year、historical_special_events。五份 CSV 为核心表的同版导出，请勿重复导入。旧模拟脚本尚未改接。本目录只合并年度层，比赛、逐图、周排名仍由原历史库与 export_2026 提供。
- annual_pool 用 year 和 key 联合匹配。1889 个赛季，2016–2025 共 1706，2026 共 183。2026 只供延续生涯，选出道年须限制 2016–2025。2026 国籍地区字段已补齐，历史 ID 提示有 1499 个非数字占位，不能当作正式编号。
- roles_top1_50 共 697 行，主狙兼指挥 82 行。TOP51–100 共 1192 行，职责见 roles_top51_100。team_seasons 以左连接保留全部战队。2026 的 Oramond 主狙推断，指挥仅模拟占位。igl_audit_2016_2025、simulation_only_2016_2025、igl_2026、awp_2026 保留来源标记。
- historical_special_events 为 122 条原记录和 9 条增量。lineup_2026_potential_events 及 weekly_links 仅是线索，不重复入库。
- player_year 共 9863 行，按 year、player_id 匹配。统一 TOP30。2025 采用复算最终分并重算等级，无 TOP30 明细时 maps、raw_score、reference 留空，不能按零处理。2026 逐图截至 8 月 28 日，周榜截至 12 月 14 日。2026 评分和阵容审计见 rating_2026_ 和 lineup_2026_ 前缀表。
- 新增数据时优先在能减少对话处理量时利用 Codespaces 计算并回传小结果，否则由助手计算。无法保证节省额度。对话较长或阶段结束时主动提示换窗口并交接，无法精确读取剩余上下文或保证压缩前提醒。
复算脚本备份位于 rebuild，需在含原依赖的项目根目录运行 refresh_2026.py。复算会生成阶段目录，不会自动更新正式库。

## TOP51–100 职责合并

team_seasons 保持原字段顺序。按 year、文本 key 关联 roles_top51_100 或同名 CSV 查看明细。原 TOP50 的职责与依据原样保留。全库 1889 队季，主狙 1638，指挥 1889，兼任 176。2026 禁止新出道。

- TOP51–100 主狙共 941 名。750 条推断、97 条低置信推断、94 条仅模拟占位。另有 6 条候选冲突、245 条待核实，awp 均为 NULL。awp_player_id 中问号表示原名单缺 ID，不能用于跨队匹配。
- 视图 awp_evidence 展示状态和规则。明细表 awp_evidence 保存原始 JSON。A1/A2/A3 分别代表未来连续三年、相邻前后年、过去连续三年。A5 为前后三年内至少两年。A7 为履历结合队内最低爆头率且不超过 38%。
- A4、A6、A9 分别要求最低爆头率不超过 35%、38%、40%，与第二低至少相差 8、5、3 个百分点。A10 为剩余唯一最低者。history 和 history_weak 代表同年或前三年履历补充，后者含较弱线索或既有强爆头率观察。
- 指挥全部为最低 Rating 模拟占位。取固定阵容有效地图的回合加权平均 Rating 最低者，不使用 DPR。igl_rating 为上游四位小数值。maps 和 source 为指挥数据来源。兼任 94 条。主狙缺失时 dual_role=0 仅代表未记录兼任。
- 既有 rebuild 脚本未包含本次职责合并。请保留 roles_top51_100.csv 和合并后的 SQLite。覆盖率不等于识别准确率。

## 2026 国籍与地区（基于 c9eeeb3）
仅补 annual_pool 的 flag_hints、nation、continent，team_seasons 随视图同步。183 队、915 席、854 个不同 ID。按 id_hints 原顺序记录年度比赛旗帜，不代表法律国籍或俱乐部所在地。来源为 export_2026/roster_week.csv 49 期（1 月 5 日至 12 月 14 日），优先同队同 ID，14 席用同年其他队唯一旗帜。players.csv 仅辅助核对身份。
- 经确认的跨队统一例外按最后登记旗帜处理。20417 Anlelele DK→VN（10-05），21690 StRoGo RU→TJ（09-28），22967 ogwizard UA→US（03-09），23047 Sdaim UA→RU（03-30）。日期为周榜首次观察到新旗帜的日期。
- 周榜缺失按用户确认资料补录 20748 SYDOX PT、25636 sun RU、26204 Stoynes RU、20662 arbnorz XK。
- 同国至少三人取该国，否则混编。大洲取人数最多者，平票按中文名称升序取首项。沿用 simulate_first_team.py 和 country_weights.csv 映射，AL 欧洲、JP 亚洲。历史年度不变。原 rebuild 脚本不包含此次补充。
