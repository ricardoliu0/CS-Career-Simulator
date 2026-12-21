from pathlib import Path
import hashlib,sqlite3,sys
base=Path(__file__).resolve().parent
root=base.parents[1]
old={'CS_roles_2026_v1.zip': ['fe9255f819391c9a642ffc2e5eaaf95071254a5d22d1173eb53007020c09ab3d'], 'cs_data/roles/2026/README.md': ['b8736676e24f1ab85e2f059aa584eaa0188a97d48b22108304bf8f4e444874cf'], 'cs_data/roles/2026/awp_2026.csv': ['d5fa9d284b8727b81398e61fbe2e94e40e7a089675157f11939d0ab99f263411'], 'cs_data/roles/2026/events_2026.csv': ['b18eba5fadbb0938aa569d629f39bfeb4e663597596cfb99bcb3317d69dce48e'], 'cs_data/roles/2026/igl_2026.csv': ['05046f4688829b7245ff681e7f23bd8d5e7f8bac03e892501d276593b4362dd7'], 'cs_data/roles/2026/roles_2026.csv': ['0c42d20cf488fcabd5693340d4fdbff48b75dc547a02fa889279ce02b4bc0a3e'], 'cs_data/roles/2026/roles_top1_50_2026.csv': ['dbec33c4167791afce76b6c71daa7824907588cd2bcfc5df62a65be27b27dab6'], 'events_2026_awp.csv': ['f40bead72824d8519b1090a1edc2763a7ce90e7557a28395b313c9f425be3478'], 'awp_2026.csv': ['d5fa9d284b8727b81398e61fbe2e94e40e7a089675157f11939d0ab99f263411'], 'CS_2026_lineups_ratings_v1.zip': ['b7fb5b6a57dad53ae8f907b482c3308b70bb12aeebe70dab97fb0f711670e507'], 'HANDOFF_2026.md': ['8d465ac95f23bfbf25aee7217c753f3fb752eae9326c9b3709969cfc976e39ef'], 'cs_data/lineups_2026/README.md': ['e7cc10602594a4eeed16192ae70fbba345ad406b7364135996a3c5f540db751a', 'e7cc10602594a4eeed16192ae70fbba345ad406b7364135996a3c5f540db751a'], 'cs_data/lineups_2026/audit.csv': ['529d46e3f197c94bdd8950b8be183bdb81bffaff1cb5509d44ab2dca67d86105', '529d46e3f197c94bdd8950b8be183bdb81bffaff1cb5509d44ab2dca67d86105'], 'cs_data/lineups_2026/candidates.csv': ['2c038ab3b73f106b939f4cc4c31c8ec01b302390db108024b23a339b961204cf', '2c038ab3b73f106b939f4cc4c31c8ec01b302390db108024b23a339b961204cf'], 'cs_data/lineups_2026/differences.csv': ['19c0924013e9c4dc1fa91713b74844c4b054405d91640f9e16394f69f886c21c', '19c0924013e9c4dc1fa91713b74844c4b054405d91640f9e16394f69f886c21c'], 'cs_data/lineups_2026/excluded.csv': ['77c16b9e8171141111a1ef69b49e98c58db4d8e2cd952ce49e47568f20a87560', '77c16b9e8171141111a1ef69b49e98c58db4d8e2cd952ce49e47568f20a87560'], 'cs_data/lineups_2026/potential_events.csv': ['87a612df9b4911bff79ad1533bceb80acb8377ce4895f68622339d51657c9475', '87a612df9b4911bff79ad1533bceb80acb8377ce4895f68622339d51657c9475'], 'cs_data/lineups_2026/representative_2026.csv': ['8aec891a746701afe04df0e26b2463377edfb4f26b77d0ed6b7ff25b78468195', '8aec891a746701afe04df0e26b2463377edfb4f26b77d0ed6b7ff25b78468195'], 'cs_data/lineups_2026/weekly_links.csv': ['c32997240621d126933ddc65d27fad025853ace20d497249a2d1c5140221b617', 'c32997240621d126933ddc65d27fad025853ace20d497249a2d1c5140221b617'], 'CS_2026_lineups.zip': ['286213eabc5dc7bbbeb00ba1e11cfda36c61114e9beebe01d78c7e84780126b0']}
new={'annual.sqlite': '833e200b90d46d3d80e765145a15abff80fe53338dd42928428d7a48b7821db2', 'README.md': '00314e94e07d010c9b1383d6619f4aeca4ef147004f639b80aeda5d54c31d5c9', 'historical_special_events.csv': 'c92fdd1fcf85440d4e7d9f05b6d62216a9f4832d077e2c55964a7125c3f6c2e0', 'annual_pool.csv': '9256e24dec9e5321fef79057fb839a3c344977b48b990d21be4a548523cf9131', 'player_year.csv': '169a67fa0ee465ba2b772207c492ed348e765f26dc382e3036e4205beaf009cb', 'roles_top1_50.csv': 'eb56d28e5a7d8b592463b4523cffa382314591d3aeea5c9b0e325f2857d4445f'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if base.name!='annual_2016_2026' or base.parent.name!='cs_data':raise SystemExit('目录错误')
for k,v in new.items():
 if digest(base/k)!=v:raise SystemExit('新版校验未通过 '+k)
with sqlite3.connect((base/'annual.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 if db.execute('pragma integrity_check').fetchone()[0]!='ok':raise SystemExit('SQLite error')
for k,vs in old.items():
 p=root/k
 if not p.exists():continue
 if p.resolve()!=p or not p.is_file() or digest(p) not in vs:
  print('跳过改动或链接',k);continue
 if sys.argv[1:]==['--apply']:
  p.unlink();print('已删除',k)
 else:print('可删除',k)
print('新版通过校验。保留历史库、源数据、脚本和 TOP30 复算输入。')
