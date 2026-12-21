# 2016–2025 年度角色数据 v33
模拟读取 roles_top1_50_v33.csv，按年份和战队键联合匹配。文件以 UTF-8 BOM 编码，五人组按 | 分隔。642 个战队赛季均有主狙和指挥，79 个由同一人兼任。主狙依据含报道、线索、共用狙击与推断。

igl_audit.csv 在主表基础上保留指挥证据及来源。522 条有报道或档案支持，116 条推断，4 条仅供模拟，见 simulation_only.csv。不要把后两类当作已确认的历史事实。

historical_special_events.csv 有 122 条事件，日期按公告或报道记录，实际生效时间见说明。historical_special_events.sqlite 中 annual_igl 和 historical_special_events 对应审计表和事件表，使用 CSV 或 SQLite 其中一种方式读取即可。

本目录独立存放，不替换旧文件或 cs_history.sqlite，未修改模拟脚本读取路径。
