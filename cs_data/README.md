# CS 生涯转盘 · 历史数据（内部核对）
周榜来源 https://github.com/julienc91/hltv-ranking/tree/63c4d184baaa62a07d8bea03971ddadccff6f6c2
2015-10-01 到 2026-12-14，共 583 期。提取队伍、选手编号和周榜字段。
2024-09-09 以前每期最多 30 队，缺失排名保持未知。周名单不能替代共同出场最多的五人组。
observed_top100 仅为曾观测到的队伍。yearly_coverage 记录覆盖度。list_order 无位置含义。
国籍权重来自第四版附录 C，单位为百分数。rating_check 仅含交接包 8 条样本，不可据此标准化。
roles_2024 源自 Jamie Packer 的 CS2 Playstyle & Roles Dataset (2024)，
标签来自 Harry Richards (@NER0cs) 的 Positions Database，采用 CC BY 4.0。
https://github.com/Jamie-Packer/cs2-playstyle-dataset-2024
https://creativecommons.org/licenses/by/4.0/
交接包选列并整理 IGL 线索，本脚本将它们导入 SQLite 和 CSV。Steam ID 按文本处理，勿当作 HLTV ID。
本脚本与数据只供项目内部核对。公开前请核实各来源的使用与分发权限。
