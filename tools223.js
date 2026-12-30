const [fields223,teams223]=menu223, controls=new Map();
function selection(){
 return Object.fromEntries([...controls].filter(([,el])=>el.value).map(([k,el])=>[k,el.value]))
}
function fill223(k,entries){
 const el=controls.get(k),old=el.value;
 el.replaceChildren(new Option('随机',''));
 for(const [v,name] of entries)el.add(new Option(name,v));
 if(entries.some(([v])=>v===old))el.value=old;
}
for(const [key,values] of Object.entries({...fields223,首队:[]})){
 const label=document.createElement('label'),el=document.createElement('select');
 controls.set(key,el);el.name=key;label.append(key,el);$('fields').append(label);
 fill223(key,values.map(x=>[x,x]))
}
function filter223(){
 const birth=+controls.get('出生年份').value,skill=Math.min(...['瞄准','道具','理解','狙击'].map(k=>'SABCDE'.indexOf(controls.get(k).value||'E')));
 const awp=controls.get('位置').value==='主狙';
 for(const k of ['T 方位置','CT 方位置']){
   const el=controls.get(k);el.disabled=awp;if(awp)el.value='';
 }
 fill223('出道年龄',fields223.出道年龄.filter(a=>!birth||(birth+ +a>=2016&&birth+ +a<=2025)).map(x=>[x,x]));
 fill223('天赋',fields223.天赋.filter((g,i)=>i<=skill).map(x=>[x,x]));
 const year=birth+ +controls.get('出道年龄').value;
 fill223('首队',Object.entries(teams223[year]||{}).sort((a,b)=>a[1].localeCompare(b[1])));
 controls.get('首队').disabled=!teams223[year];
 const count=Object.keys(selection()).length;
 txt('settitle','自定义开局'+(count?' · '+count:''))
}
$('fields').onchange=filter223;
$('reset223').onclick=()=>{controls.forEach(el=>el.value='');filter223()};
filter223();
function updatePreset(s){
 const c=s.custom||{},year=+c.出生年份+ +c.出道年龄;
 show('preset',!!Object.keys(c).length);
 $('preset').lastElementChild.textContent=Object.entries(c).map(([k,v])=>k+' '+(k==='首队'?teams223[year]?.[v]||v:v)).join(' · ')
}

// Only hold the current recording in this tab. No media goes through /api.
const preview=$('preview223'),video=preview.querySelector('video');
let recorder,stream,clip,url223,timer223,elapsed,start223,requesting=false;
function tick223(){
 const seconds=Math.floor((elapsed+(recorder?.state==='recording'?performance.now()-start223:0))/1000);
 txt('clock223','● '+Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0'))
}
function clean223(){
 clearInterval(timer223);stream?.getTracks().forEach(t=>t.stop());stream=null;
 show('recordbar',false);show('record',!clip);show('reopen',!!clip)
}
function open223(){if(!preview.open)preview.showModal()}
$('record').onclick=async()=>{
 if(requesting||clip)return;
 txt('recmsg','');
 if(!navigator.mediaDevices?.getDisplayMedia||!window.MediaRecorder)return txt('recmsg','此浏览器不支持录屏，请使用桌面 Chrome 或 Edge。');
 requesting=true;$('record').disabled=true;
 try{
  stream=await navigator.mediaDevices.getDisplayMedia({video:{frameRate:30},audio:true,preferCurrentTab:true});
  const parts=[];
  const mime=['video/webm;codecs=vp8,opus','video/webm','video/mp4'].find(x=>MediaRecorder.isTypeSupported(x));
  recorder=new MediaRecorder(stream,{...(mime?{mimeType:mime}:{}),videoBitsPerSecond:3000000});
  recorder.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
  recorder.onerror=()=>txt('recmsg','录制中断');
  recorder.onstop=()=>{
   if(parts.length){
    clip=new Blob(parts,{type:parts[0].type||recorder.mimeType});parts.length=0;
    url223=URL.createObjectURL(clip);video.src=url223;txt('savemsg','');open223()
   }else txt('recmsg','没有可保存的录像');
   clean223();recorder=null
  };
  stream.getVideoTracks()[0].onended=stopRecording;
  recorder.start(1000);elapsed=0;start223=performance.now();tick223();timer223=setInterval(tick223,500);
  show('record',false);show('recordbar',true);txt('pause223','暂停')
 }catch(e){clean223();recorder=null;txt('recmsg',e.name==='NotAllowedError'?'已取消或未授权录屏':'无法录屏 '+e.name)}
 finally{requesting=false;$('record').disabled=false}
};
function stopRecording(){if(recorder&&recorder.state!=='inactive')recorder.stop()}
$('stop223').onclick=stopRecording;
$('pause223').onclick=()=>{
 if(recorder?.state==='recording'){elapsed+=performance.now()-start223;recorder.pause();txt('pause223','继续')}
 else if(recorder?.state==='paused'){start223=performance.now();recorder.resume();txt('pause223','暂停')}
};
$('reopen').onclick=open223;
$('close223').onclick=()=>preview.close();
preview.onclose=()=>video.pause();
$('discard223').onclick=()=>{
 if(!confirm(tr('删除当前录像？')))return;
 preview.close();video.removeAttribute('src');video.load();URL.revokeObjectURL(url223);clip=null;clean223()
};
function downloadClip(name){
 const a=document.createElement('a');a.href=url223;a.download=name;a.click()
}
$('download223').onclick=async()=>{
 const ext=clip.type.includes('mp4')?'mp4':'webm',name='CS-Career-'+new Date().toISOString().slice(0,19).replaceAll(':','-')+'.'+ext;
 if(!window.showSaveFilePicker)return downloadClip(name);
 try{
  const handle=await showSaveFilePicker({suggestedName:name,types:[{description:'Video',accept:{['video/'+ext]:['.'+ext]}}]});
  const file=await handle.createWritable();await file.write(clip);await file.close();txt('savemsg','已保存')
 }catch(e){if(e.name!=='AbortError')downloadClip(name)}
};
window.addEventListener('beforeunload',e=>{if(recorder||clip){e.preventDefault();e.returnValue=true}});
const traditional={"与": "與", "业": "業", "东": "東", "两": "兩", "个": "個", "临": "臨", "为": "為", "举": "舉", "义": "義", "乌": "烏", "乔": "喬", "买": "買", "于": "於", "亚": "亞", "仅": "僅", "从": "從", "众": "眾", "优": "優", "会": "會", "传": "傳", "伦": "倫", "伪": "偽", "体": "體", "储": "儲", "兰": "蘭", "关": "關", "兹": "茲", "内": "內", "冈": "岡", "军": "軍", "决": "決", "况": "況", "几": "幾", "凭": "憑", "凯": "凱", "击": "擊", "则": "則", "刚": "剛", "创": "創", "删": "刪", "别": "別", "办": "辦", "动": "動", "劳": "勞", "匀": "勻", "区": "區", "协": "協", "单": "單", "占": "佔", "卢": "盧", "历": "歷", "参": "參", "双": "雙", "发": "發", "变": "變", "叙": "敘", "号": "號", "后": "後", "启": "啓", "员": "員", "响": "響", "团": "團", "围": "圍", "国": "國", "图": "圖", "圣": "聖", "场": "場", "处": "處", "复": "復", "夺": "奪", "奖": "獎", "奥": "奧", "宁": "寧", "实": "實", "宾": "賓", "对": "對", "寻": "尋", "将": "將", "尔": "爾", "届": "屆", "属": "屬", "屿": "嶼", "岁": "歲", "岛": "島", "干": "乾", "并": "並", "库": "庫", "应": "應", "开": "開", "异": "異", "强": "強", "归": "歸", "当": "當", "录": "錄", "征": "徵", "径": "徑", "态": "態", "总": "總", "戏": "戲", "战": "戰", "扬": "揚", "护": "護", "拟": "擬", "择": "擇", "挝": "撾", "挥": "揮", "损": "損", "换": "換", "据": "據", "数": "數", "断": "斷", "无": "無", "旧": "舊", "时": "時", "昵": "暱", "显": "顯", "晋": "晉", "暂": "暫", "术": "術", "机": "機", "杀": "殺", "权": "權", "条": "條", "来": "來", "极": "極", "枪": "槍", "标": "標", "档": "檔", "检": "檢", "欧": "歐", "汤": "湯", "沟": "溝", "没": "沒", "泽": "澤", "济": "濟", "浏": "瀏", "湾": "灣", "满": "滿", "热": "熱", "爱": "愛", "独": "獨", "现": "現", "盘": "盤", "础": "礎", "确": "確", "离": "離", "种": "種", "积": "積", "称": "稱", "稳": "穩", "签": "簽", "简": "簡", "类": "類", "约": "約", "级": "級", "纪": "紀", "纳": "納", "纽": "紐", "线": "線", "组": "組", "细": "細", "终": "終", "绍": "紹", "经": "經", "结": "結", "绝": "絕", "统": "統", "继": "繼", "绩": "績", "续": "續", "维": "維", "综": "綜", "缅": "緬", "编": "編", "网": "網", "罗": "羅", "职": "職", "联": "聯", "胜": "勝", "脱": "脫", "腊": "臘", "苏": "蘇", "范": "範", "荐": "薦", "荣": "榮", "莱": "萊", "获": "獲", "萨": "薩", "补": "補", "观": "觀", "规": "規", "览": "覽", "触": "觸", "誉": "譽", "计": "計", "认": "認", "训": "訓", "记": "記", "设": "設", "评": "評", "识": "識", "试": "試", "诚": "誠", "诞": "誕", "该": "該", "详": "詳", "语": "語", "请": "請", "诺": "諾", "读": "讀", "谁": "誰", "调": "調", "谋": "謀", "贝": "貝", "责": "責", "败": "敗", "贫": "貧", "资": "資", "赋": "賦", "赚": "賺", "赛": "賽", "赞": "贊", "跻": "躋", "车": "車", "转": "轉", "轮": "輪", "载": "載", "较": "較", "输": "輸", "边": "邊", "达": "達", "过": "過", "还": "還", "这": "這", "进": "進", "远": "遠", "连": "連", "适": "適", "选": "選", "释": "釋", "钟": "鐘", "钱": "錢", "锁": "鎖", "长": "長", "门": "門", "闭": "閉", "问": "問", "闯": "闖", "间": "間", "队": "隊", "阵": "陣", "阶": "階", "际": "際", "随": "隨", "隐": "隱", "韦": "韋", "韩": "韓", "页": "頁", "项": "項", "顺": "順", "顿": "頓", "预": "預", "领": "領", "颜": "顏", "额": "額", "马": "馬", "骤": "驟", "鲁": "魯", "鲜": "鮮", "麦": "麥", "齐": "齊", "龄": "齡"};
const regions={"俄罗斯": "RU", "丹麦": "DK", "波兰": "PL", "瑞典": "SE", "乌克兰": "UA", "芬兰": "FI", "法国": "FR", "德国": "DE", "保加利亚": "BG", "葡萄牙": "PT", "罗马尼亚": "RO", "白俄罗斯": "BY", "捷克": "CZ", "英国": "GB", "挪威": "NO", "塞尔维亚": "RS", "西班牙": "ES", "斯洛伐克": "SK", "匈牙利": "HU", "科索沃": "XK", "拉脱维亚": "LV", "比利时": "BE", "立陶宛": "LT", "爱沙尼亚": "EE", "北马其顿": "MK", "波黑": "BA", "荷兰": "NL", "瑞士": "CH", "克罗地亚": "HR", "爱尔兰": "IE", "黑山": "ME", "奥地利": "AT", "希腊": "GR", "卢森堡": "LU", "巴西": "BR", "阿根廷": "AR", "乌拉圭": "UY", "智利": "CL", "哥伦比亚": "CO", "秘鲁": "PE", "美国": "US", "加拿大": "CA", "墨西哥": "MX", "危地马拉": "GT", "中国": "CN", "哈萨克斯坦": "KZ", "蒙古": "MN", "土耳其": "TR", "泰国": "TH", "以色列": "IL", "韩国": "KR", "新加坡": "SG", "印度尼西亚": "ID", "马来西亚": "MY", "乌兹别克斯坦": "UZ", "菲律宾": "PH", "越南": "VN", "阿塞拜疆": "AZ", "中国香港": "HK", "约旦": "JO", "黎巴嫩": "LB", "格鲁吉亚": "GE", "伊拉克": "IQ", "吉尔吉斯斯坦": "KG", "巴基斯坦": "PK", "巴勒斯坦": "PS", "中国台湾": "TW", "塔吉克斯坦": "TJ", "澳大利亚": "AU", "新西兰": "NZ", "南非": "ZA"};
const english=Object.fromEntries(`普通 Regular
跟随对象 Follow player
同分队内顺位 Tiebreak rank
签约球队归属 Team region
凭借赛季表现跻身年度前二十。 Earned a place in the annual Top 20.
已捧起 Major 奖杯。 Won a Major trophy.
曾闯入 Major 决赛，距离捧杯只差一场胜利。 Reached a Major final and finished one win short of the trophy.
留下了冠军纪录，还没有进入年度前二十。 Won a title but has yet to reach the annual Top 20.
观察期内尚未夺冠。 No titles during the simulated career.
未进入 Outside
范围 range
之前 before
之外 outside
已结算 Finished
其他标签页已更新进度，请确认后再返回首页。 Another tab updated this game. Check your progress before leaving.
上一操作处理中，请稍后刷新。 Previous action in progress. Refresh shortly.
职业生涯 Career
当前属性 Current attributes
关闭 Close
职业选手生涯 Pro player career
属性 Stats
返回首页 Home
录屏 Record
暂停 Pause
停止 Stop
预览录像 Preview recording
另存为 Save as
删除录像 Delete recording
删除当前录像？ Delete this recording?
已保存 Saved
此浏览器不支持录屏，请使用桌面 Chrome 或 Edge。 Recording unavailable. Try Chrome or Edge on desktop.
录制中断 Recording interrupted
没有可保存的录像 No recording available
已取消或未授权录屏 Recording cancelled or access denied
无法录屏 Recording unavailable
自定义开局 Customize player
对位 Matchup
转动 Spin
重抽 Reroll
回退 Undo
到结尾 Simulate
选手建档 Player setup
建档 Setup
征战 Play
开启职业生涯 New career
选手 Player
游戏模式 Game mode
人生 Classic
接受每一次抽取结果 Keep each roll
无限 Unlimited
可以重抽当前结果 Reroll any result
创造 Creative
可以重抽，回到指定步骤 Reroll or rewind
未指定的项目随机抽取。选择出生年份和出道年龄后可指定首队。综合按位置和四项能力计算。指定天赋在档内随机，其他指定等第取档内最低值。 Leave fields random to spin. Choose birth year and debut age to unlock the first team. Overall uses role weights and four skills. Potential varies within its selected grade. Other selected grades start at their minimum.
全部随机 Reset to random
开始生涯 Start career
同一浏览器共用一局。3 分钟无操作会释放名额，可从本机存档继续。请勿清除网站数据。结算后请下载档案。 Tabs share a game. After 3 idle minutes, resume from a local save. Keep site data and download your final report.
继续未完成的生涯 Resume a career
继续 Continue
转盘选项 Wheel options
动态 News
抽取记录 History
本地自动保存 Local autosave
转会目的队 New team
夺冠赛事 Events won
回到第 Rewind to step
项？该项及后续结果将被清除。 ? This step and all later results will be deleted.
确认选手资料后，这里会显示生涯动态。 Career news will appear after player setup.
查看详情 Details
回到此项 Rewind here
暂无已确认记录 No confirmed rolls
普通赛事 Regular
模式 mode
队友离队名单 Departing teammates
一次抽出所有离队队友，每个选项是一种组合。 Each option represents a group of departing teammates.
生涯档案 Career report
下载生涯档案 Download career report
确认结算 Finish career
旧档 Legacy
待抽取 Ready
自动存档 Autosave
人离队 leaving
已抽取 Rolled
成长后 After growth
提升至 Up to
下滑后 After decline
下滑至 Down to
确认并继续 Confirm & continue
转动转盘 Spin
保存失败，请检查浏览器存储空间，请勿关闭网页。 Save failed. Check storage and keep this tab open.
抽取中 Rolling
处理中 Loading
转动中 Spinning
连接异常，请刷新页面恢复当前进度。 Connection lost. Refresh to resume.
自动抽取至生涯结尾？ Simulate to the end?
是 Yes
否 No
随机 Random
出道年龄 Debut age
兼任指挥 In-game leader
大洲 Continent
亚洲 Asia
欧洲 Europe
北美洲 North America
南美洲 South America
大洋洲 Oceania
非洲 Africa
国籍 Nationality
出生年份 Birth year
岁确定出道 Guaranteed debut
岁出道 Debut at this age
未出道 No debut
出道 Debut
位置 Role
突破 Entry
自由 Lurker
补枪 Trader
大区协防 A rotator
小区协防 B rotator
大区主防 A anchor
小区主防 B anchor
方位置 -side role
主狙判定 AWP role
主狙 AWPer
步枪 Rifler
天赋 Potential
沟通 Communication
战术 Tactics
团队协作 Teamwork
协作 Teamwork
颜值 Looks
心态 Mentality
大赛发挥 Big matches
职业态度 Professionalism
忠诚 Loyalty
瞄准 Aim
理解 Game sense
狙击 AWP
道具 Utility
签约方向 Signing region
非本国战队 Foreign team
本国战队 Domestic team
目的大洲 Destination
战队地区 Team region
首队 First team
出道原因 Motivation
热爱游戏 Love of the game
天赋出众 Natural ability
赚钱谋生 Earn a living
追名逐利 Fame and fortune
家境贫寒 Financial hardship
朋友引荐 Friend referral
青训发掘 Academy scout
参赛数 Entries
冠军数 Titles
数量 Count
年度排名 Annual ranking
榜外 Unranked
年终成长 Year-end growth
命中 Yes
年终下滑 Year-end decline
未中 No
成长属性 Skill growth
继续成长 Further growth
常规转会 Regular transfer
是否转会 Transfer decision
转会地区 Destination region
阵容调整 Roster changes
未入选 Not qualified
离队 Leaving
留队 Stay
补员档位 Replacement tier
平换 Equal
补员 Replacement
大幅补强 Major upgrade
未获 None
保留资格 Retain spot
强队招募 Recruited by a top team
国际混编 International
调整人数 Changes
调整席位 Slot
名次 Placement
四强止步 Semifinal exit
八强止步 Quarterfinal exit
四强 Semifinals
荣誉 Awards
无奖 No award
无人离队 No departures
冠军 Champion
未进淘汰赛 Missed playoffs
晋级决赛 Reached final
晋级 Advance
决赛对手 Final opponent
先禁图 First ban
禁图 Map ban
决胜图选边权 Decider side pick
双方指挥战术 IGL matchup
占优 Advantage
上半场 First half
下半场 Second half
无影响 No effect
稳住 Held firm
名场面 Highlight
补强 Upgrade
八强 Quarterfinals
失守 Crumbled
出局 Eliminated
切换后天赋 potential after switching
决胜图 Decider
选边权 Side choice
战术影响 Tactical impact
心态判定 Mentality check
未获奖 No award
保留 Retain
未能出道 No debut
是否退役 Retire this season?
转指挥 Switch to IGL
生涯结算 Career summary
切换 Switch
不适应 Struggled
适应 Adapted
下滑属性 Skill decline
大幅削弱 Major downgrade
削弱 Downgrade
入围 Play-in
退役与转型 Retirement or role change
亚军 Runner-up
选手位置 Player roles
综合 Overall
接替选手 Replaced player
接替 replaces
赛季 Season
年出生 Birth year
年出道 Debut year
岁 years old
指挥 IGL
超精赛事 Super-elite event
未邀请 No invite
年度荣誉 Season awards
年终变化 Year-end changes
转会窗口 Transfer window
转会原因 Transfer reason
主动转会 Voluntary transfer
队友变动 Roster changes
无符合跟随条件的队友 No eligible teammate to follow
初始能力 Starting ability
首次签约 First signing
世界 World
美洲赛区 Americas
估算 Estimate
未参赛 Did not attend
参赛 Entries
超精 Super-elite
全球 Global
线下预选赛 LAN qualifier
亚太赛区 Asia-Pacific
欧洲赛区 Europe
预选赛 Qualifier
继续效力 Stay
核心不足落选 Lost core eligibility
本年未举办 Not held this year
赛区积分 Regional points
首禁 First ban
半场 Half
终场 Final score
个人表现 Performance
个人荣誉 Individual awards
资格赛 Qualifier
双狙阵容 Double AWP
双狙位 Second AWPer
排名资格 Ranking eligibility
截至 Through
年底未退役 Active at year-end
在队峰值 Peak with team
在队 Team tenure
休赛 Inactive
年度入榜 Annual appearances
含队友及对手 Including teammates and opponents
曾拿到 Earned
加时 Overtime
美洲 Americas
亚太 Asia-Pacific
次登上世界第一 times ranked #1
额外下滑 Extra decline
队伍 Team
地图 Map
类型 Type
一打三 1v3
没有有效排名 No valid ranking
观察期内尚未夺冠 No titles yet
被踢 Benched
被调整出首发后重新签约 Signed after being benched
留下了冠军纪录 Won a title
还没有进入年度前二十 No annual Top 20 yet
缺员转队 Incomplete roster transfer
原队未能补齐五人阵容 Former team lacked five players
重新寻找战队 Looking for a new team
历史事件 Historical event
继承 Succession
原队无法补齐阵容 Former team could not fill its roster
转投新队 Joined a new team
北美 North America
南美 South America
曾闯入 Reached
距离捧杯只差一场胜利 One win away from the title
主狙席位 AWP slot
换谁 Who leaves
未能签约 Unsigned
复出 Return
离队情况 Departures
本年没有赛事或奖项 No events or awards this year
休赛后复出 Returned after a break
跟随转会 Follow teammate
历史特殊事件 Historical event
转会档位 Transfer tier
升档 Move up
降档 Move down
同档 Same tier
决赛 Final
资格 Qualification
退役 Retire
转会 Transfer
解散 Disbanded
跟随 Follow
被动 Forced
主动 Voluntary
转型 Role change
国际化 International roster
无 None
第 No.
图 Map
方 side
季 season
年 year
次 times
枚 medals
轮 round
其中 including
请从下方选择存档继续。 Choose a local save below.
同时在线人数已满，请稍后重试。 All slots occupied. Try again soon.
未能载入生涯，请保留浏览器存档并联系站长。 Load failed. Keep your save and contact the host.`.split('\n').map(s=>[s.slice(0,s.indexOf(' ')),s.slice(s.indexOf(' ')+1)]));
Object.assign(english,{
 'T 方位置':'T-side role','CT 方位置':'CT-side role',
 '一打五翻盘':'Won a 1v5 clutch','1 HP 一打三':'Won a 1v3 on 1 HP',
 '两秒五杀':'Aced in two seconds','两次手枪局全包':'Dominated both pistol rounds',
 '烈火拆包':'Defused in the flames','五人眼皮下偷包':'Pulled off a ninja defuse against five',
 '踩火读秒下包':'Planted in the flames at the last second','空中双杀':'Scored two kills in midair',
 '跳起一穿二':'Hit a jumping collateral','经济局五杀翻盘':'Won an eco round with an ace'
});
const names223=new Intl.DisplayNames(['en'],{type:'region'});
for(const [name,code] of Object.entries(regions))english[name]=names223.of(code);
Object.assign(traditional,{'负':'負','载':'載','较':'較','侧':'側','过':'過','优':'優','势':'勢','挥':'揮','术':'術','战':'戰','轻':'輕'});
Object.assign(english,{
 '指挥负荷':'IGL workload','轻度':'Light','中度':'Moderate','较重':'High','重度':'Heavy',
 '指挥分心':'IGL distracted','指挥过载':'IGL overloaded','己方战术优势失效':'Your team lost its tactical advantage',
 '下赛季接任主指挥':'Taking over as IGL next season','年终转型':'Role change'
});
const pattern223=new RegExp(Object.keys(english).sort((a,b)=>b.length-a.length).join('|'),'gu');
// Add a locale here with its own notice and optional UI dictionary (ui).
// Missing notice fields and untranslated UI strings fall back to English.
const ja241={
  "普通": "通常",
  "跟随对象": "同行する選手",
  "同分队内顺位": "同点時のチーム内順位",
  "签约球队归属": "契約先の所属",
  "凭借赛季表现跻身年度前二十。": "シーズンの活躍が評価され、年間TOP 20入り。",
  "已捧起": "獲得済み",
  "曾闯入": "進出歴",
  "留下了冠军纪录，还没有进入年度前二十。": "優勝経験はあるが、年間TOP 20入りはまだない。",
  "观察期内尚未夺冠。": "対象期間中の優勝はなし。",
  "未进入": "圏外",
  "范围": "範囲",
  "之前": "以前",
  "之外": "以外",
  "已结算": "集計済み",
  "其他标签页已更新进度，请确认后再返回首页。": "別のタブで進行状況が更新されました。確認してからホームに戻ってください。",
  "上一操作处理中，请稍后刷新。": "前の操作を処理中です。しばらくしてから再読み込みしてください。",
  "职业生涯": "キャリア",
  "当前属性": "現在の能力",
  "关闭": "閉じる",
  "职业选手生涯": "プロ選手のキャリア",
  "属性": "能力",
  "返回首页": "ホームへ",
  "录屏": "画面録画",
  "暂停": "一時停止",
  "停止": "停止",
  "预览录像": "録画を確認",
  "另存为": "名前を付けて保存",
  "删除录像": "録画を削除",
  "删除当前录像？": "この録画を削除しますか？",
  "已保存": "保存済み",
  "此浏览器不支持录屏，请使用桌面": "このブラウザでは録画できません。PC版をご利用ください：",
  "录制中断": "録画が中断されました",
  "没有可保存的录像": "保存できる録画がありません",
  "已取消或未授权录屏": "録画がキャンセルされたか、許可されませんでした",
  "无法录屏": "録画できません",
  "自定义开局": "初期設定",
  "对位": "マッチアップ",
  "转动": "回す",
  "重抽": "引き直す",
  "回退": "戻る",
  "到结尾": "最後まで進む",
  "选手建档": "選手作成",
  "建档": "作成",
  "征战": "参戦",
  "开启职业生涯": "キャリアを始めよう",
  "选手": "選手",
  "游戏模式": "ゲームモード",
  "人生": "一発勝負",
  "接受每一次抽取结果": "すべての抽選結果を受け入れる",
  "无限": "無制限",
  "可以重抽当前结果": "直前の結果を引き直せる",
  "创造": "クリエイティブ",
  "可以重抽，回到指定步骤": "引き直しや指定した時点への巻き戻しが可能",
  "未指定的项目随机抽取。选择出生年份和出道年龄后可指定首队。综合按位置和四项能力计算。指定天赋在档内随机，其他指定等第取档内最低值。": "未指定の項目はランダムに決まります。生年とデビュー年齢を選ぶと、最初のチームを指定できます。総合力は役割と4つの能力から算出します。ポテンシャルは指定ランク内でランダムに決まり、他の能力は指定ランクの最低値から始まります。",
  "全部随机": "すべてランダムに戻す",
  "开始生涯": "キャリアを開始",
  "继续未完成的生涯": "キャリアを再開",
  "继续": "続ける",
  "转盘选项": "ルーレットの候補",
  "动态": "ニュース",
  "抽取记录": "抽選履歴",
  "本地自动保存": "端末に自動保存",
  "转会目的队": "移籍先",
  "夺冠赛事": "優勝した大会",
  "回到第": "戻る：",
  "项？该项及后续结果将被清除。": "番目に戻りますか？この項目以降の結果は削除されます。",
  "确认选手资料后，这里会显示生涯动态。": "選手情報を確定すると、ここにニュースが表示されます。",
  "查看详情": "詳細を見る",
  "回到此项": "ここまで戻る",
  "暂无已确认记录": "確定した結果はまだありません",
  "普通赛事": "通常大会",
  "模式": "モード",
  "队友离队名单": "離脱メンバー",
  "一次抽出所有离队队友，每个选项是一种组合。": "チームを離れるメンバーを一度に抽選します。各候補はメンバーの組み合わせです。",
  "生涯档案": "キャリア記録",
  "下载生涯档案": "キャリア記録をダウンロード",
  "确认结算": "結果を確定",
  "旧档": "旧データ",
  "待抽取": "抽選待ち",
  "自动存档": "自動保存",
  "人离队": "人が離脱",
  "已抽取": "抽選済み",
  "成长后": "成長後",
  "提升至": "上昇後",
  "下滑后": "衰退後",
  "下滑至": "低下後",
  "确认并继续": "確定して続ける",
  "转动转盘": "ルーレットを回す",
  "保存失败，请检查浏览器存储空间，请勿关闭网页。": "保存できませんでした。ページを閉じずにブラウザの空き容量を確認してください。",
  "抽取中": "抽選中",
  "处理中": "処理中",
  "转动中": "回転中",
  "连接异常，请刷新页面恢复当前进度。": "接続エラー。ページを再読み込みして再開してください。",
  "自动抽取至生涯结尾？": "キャリア終了まで自動で抽選しますか？",
  "是": "はい",
  "否": "いいえ",
  "随机": "ランダム",
  "出道年龄": "デビュー年齢",
  "兼任指挥": "IGL兼任",
  "大洲": "大陸",
  "亚洲": "アジア",
  "欧洲": "ヨーロッパ",
  "北美洲": "北アメリカ",
  "南美洲": "南アメリカ",
  "大洋洲": "オセアニア",
  "非洲": "アフリカ",
  "国籍": "国籍",
  "出生年份": "生年",
  "岁确定出道": "歳でデビュー決定",
  "岁出道": "歳でデビュー",
  "未出道": "デビュー前",
  "出道": "デビュー",
  "位置": "役割",
  "突破": "エントリー",
  "自由": "ラーク",
  "补枪": "トレード",
  "大区协防": "大サイトのサポート",
  "小区协防": "小サイトのサポート",
  "大区主防": "大サイトのアンカー",
  "小区主防": "小サイトのアンカー",
  "方位置": "側の役割",
  "主狙判定": "メインAWP判定",
  "主狙": "メインAWP",
  "步枪": "ライフル",
  "天赋": "ポテンシャル",
  "沟通": "コミュニケーション",
  "战术": "戦術",
  "团队协作": "チームワーク",
  "协作": "連携",
  "颜值": "ルックス",
  "心态": "メンタル",
  "大赛发挥": "大舞台での強さ",
  "职业态度": "プロ意識",
  "忠诚": "忠誠心",
  "瞄准": "エイム",
  "理解": "ゲーム理解度",
  "狙击": "狙撃",
  "道具": "投げ物",
  "签约方向": "契約先の候補",
  "非本国战队": "海外チーム",
  "本国战队": "国内チーム",
  "目的大洲": "移籍先の大陸",
  "战队地区": "チームの地域",
  "首队": "最初のチーム",
  "出道原因": "プロを目指した理由",
  "热爱游戏": "ゲームが好き",
  "天赋出众": "才能に恵まれた",
  "赚钱谋生": "生計を立てるため",
  "追名逐利": "名声と富を求めて",
  "家境贫寒": "家計を支えるため",
  "朋友引荐": "友人の紹介",
  "青训发掘": "育成チームに見出された",
  "参赛数": "出場回数",
  "冠军数": "優勝回数",
  "数量": "数",
  "年度排名": "年間順位",
  "榜外": "圏外",
  "年终成长": "シーズン終了時の成長",
  "命中": "成功",
  "年终下滑": "シーズン終了時の衰え",
  "未中": "失敗",
  "成长属性": "成長する能力",
  "继续成长": "さらに成長",
  "常规转会": "通常移籍",
  "是否转会": "移籍の有無",
  "转会地区": "移籍先の地域",
  "阵容调整": "メンバー変更",
  "未入选": "選外",
  "离队": "離脱",
  "留队": "残留",
  "补员档位": "補充選手のランク",
  "平换": "同等の交代",
  "补员": "メンバー補充",
  "大幅补强": "大幅強化",
  "未获": "未獲得",
  "保留资格": "出場権維持",
  "强队招募": "強豪からのオファー",
  "国际混编": "多国籍チーム",
  "调整人数": "交代人数",
  "调整席位": "交代枠",
  "名次": "順位",
  "四强止步": "準決勝敗退",
  "八强止步": "準々決勝敗退",
  "四强": "ベスト4",
  "荣誉": "受賞歴",
  "无奖": "受賞なし",
  "无人离队": "離脱者なし",
  "冠军": "優勝",
  "未进淘汰赛": "プレーオフ進出ならず",
  "晋级决赛": "決勝進出",
  "晋级": "進出",
  "决赛对手": "決勝の相手",
  "先禁图": "先攻BAN",
  "禁图": "マップBAN",
  "决胜图选边权": "最終マップのサイド選択権",
  "双方指挥战术": "両チームのIGLの戦術",
  "占优": "優勢",
  "上半场": "前半",
  "下半场": "後半",
  "无影响": "影響なし",
  "稳住": "持ちこたえた",
  "名场面": "ハイライト",
  "补强": "強化",
  "八强": "ベスト8",
  "失守": "守り切れず",
  "出局": "敗退",
  "切换后天赋": "変更後のポテンシャル",
  "决胜图": "最終マップ",
  "选边权": "サイド選択権",
  "战术影响": "戦術の影響",
  "心态判定": "メンタル判定",
  "未获奖": "受賞なし",
  "保留": "維持",
  "未能出道": "デビューならず",
  "是否退役": "引退の有無",
  "转指挥": "IGLに転向",
  "生涯结算": "キャリア総括",
  "切换": "変更",
  "不适应": "適応できず",
  "适应": "適応",
  "下滑属性": "低下する能力",
  "大幅削弱": "大幅弱体化",
  "削弱": "弱体化",
  "入围": "選出",
  "退役与转型": "引退と転向",
  "亚军": "準優勝",
  "选手位置": "選手の役割",
  "综合": "総合力",
  "接替选手": "交代する選手",
  "接替": "後任",
  "赛季": "シーズン",
  "年出生": "年生まれ",
  "年出道": "年デビュー",
  "岁": "歳",
  "指挥": "IGL",
  "超精赛事": "最上位大会",
  "未邀请": "招待なし",
  "年度荣誉": "年間表彰",
  "年终变化": "シーズン終了時の変化",
  "转会窗口": "移籍期間",
  "转会原因": "移籍理由",
  "主动转会": "自主移籍",
  "队友变动": "チームメイトの動向",
  "无符合跟随条件的队友": "一緒に移籍できるメンバーはいません",
  "初始能力": "初期能力",
  "首次签约": "初契約",
  "世界": "世界",
  "美洲赛区": "南北アメリカ地区",
  "估算": "推定",
  "未参赛": "不参加",
  "参赛": "出場",
  "超精": "最上位",
  "全球": "全世界",
  "线下预选赛": "オフライン予選",
  "亚太赛区": "アジア太平洋地区",
  "欧洲赛区": "ヨーロッパ地区",
  "预选赛": "予選",
  "继续效力": "契約続行",
  "核心不足落选": "コアメンバー不足で落選",
  "本年未举办": "今年は開催なし",
  "赛区积分": "地域ポイント",
  "首禁": "最初のBAN",
  "半场": "ハーフ",
  "终场": "試合終了",
  "个人表现": "個人成績",
  "个人荣誉": "個人賞",
  "资格赛": "予選",
  "双狙阵容": "ダブルAWP構成",
  "双狙位": "ダブルAWP枠",
  "排名资格": "ランキング枠",
  "截至": "時点",
  "年底未退役": "年末時点で現役",
  "在队峰值": "在籍中の最高値",
  "在队": "在籍",
  "休赛": "休養",
  "年度入榜": "年間ランク入り",
  "含队友及对手": "味方と対戦相手を含む",
  "曾拿到": "獲得歴",
  "加时": "延長",
  "美洲": "南北アメリカ",
  "亚太": "アジア太平洋",
  "次登上世界第一": "回世界1位に到達",
  "额外下滑": "追加低下",
  "队伍": "チーム",
  "地图": "マップ",
  "类型": "種類",
  "一打三": "1対3",
  "没有有效排名": "有効な順位なし",
  "观察期内尚未夺冠": "対象期間中の優勝なし",
  "被踢": "戦力外",
  "被调整出首发后重新签约": "先発を外れ、新たに契約",
  "留下了冠军纪录": "優勝経験あり",
  "还没有进入年度前二十": "年間TOP 20入りはまだなし",
  "缺员转队": "人数不足による移籍",
  "原队未能补齐五人阵容": "元のチームで5人揃わず",
  "重新寻找战队": "新しいチームを探す",
  "历史事件": "史実イベント",
  "继承": "引き継ぎ",
  "原队无法补齐阵容": "元のチームで人数が揃わず",
  "转投新队": "新チームへ移籍",
  "北美": "北米",
  "南美": "南米",
  "距离捧杯只差一场胜利": "優勝まであと1勝",
  "主狙席位": "メインAWP枠",
  "换谁": "交代する選手",
  "未能签约": "契約に至らず",
  "复出": "復帰",
  "离队情况": "離脱状況",
  "本年没有赛事或奖项": "今年は出場大会・受賞ともになし",
  "休赛后复出": "休養から復帰",
  "跟随转会": "同行移籍",
  "历史特殊事件": "史実に基づく特別イベント",
  "转会档位": "移籍先のランク",
  "升档": "ランクアップ",
  "降档": "ランクダウン",
  "同档": "同ランク",
  "决赛": "決勝",
  "资格": "出場権",
  "退役": "引退",
  "转会": "移籍",
  "解散": "解散",
  "跟随": "同行",
  "被动": "受動的",
  "主动": "自主的",
  "转型": "転向",
  "国际化": "国際化",
  "无": "なし",
  "第": "第",
  "图": "マップ",
  "方": "側",
  "季": "シーズン",
  "年": "年",
  "次": "回",
  "枚": "個",
  "轮": "ラウンド",
  "其中": "うち",
  "请从下方选择存档继续。": "下のセーブデータを選んで再開してください。",
  "同时在线人数已满，请稍后重试。": "現在満員です。しばらくしてからお試しください。",
  "未能载入生涯，请保留浏览器存档并联系站长。": "キャリアを読み込めませんでした。ブラウザのセーブデータを残して管理者に連絡してください。",
  "同一浏览器共用一局。3 分钟无操作会释放名额，可从本机存档继续。请勿清除网站数据。结算后请下载档案。": "同じブラウザのタブ間で進行状況を共有します。3分間操作がないと接続枠が解放されます。端末のセーブデータから再開できます。サイトデータは消去せず、終了時に記録をダウンロードしてください。"
};
Object.assign(ja241,{
 '传奇组席位':'レジェンド枠','回归席位':'前大会出場チーム枠','独联体':'CIS','阵容':'ラインナップ','禁':'BAN','前':'上位',
 '此浏览器不支持录屏，请使用桌面 Chrome 或 Edge。':'このブラウザでは録画できません。PC版のChromeまたはEdgeをお使いください。',
 '同一浏览器共用一局。3':'同じブラウザで進行状況を共有します。3',
 'T 方位置':'T側の役割','CT 方位置':'CT側の役割','一打五翻盘':'1対5から逆転','1 HP 一打三':'残り1 HPで1対3を制す',
 '两秒五杀':'2秒でエース','两次手枪局全包':'両方のピストルラウンドを制す','烈火拆包':'炎の中で爆弾を解除','五人眼皮下偷包':'敵5人の目を盗んで爆弾を解除',
 '踩火读秒下包':'炎の中、時間ぎりぎりで爆弾を設置','空中双杀':'空中でダブルキル','跳起一穿二':'ジャンプ撃ちで2人抜き','经济局五杀翻盘':'エコラウンドでエースを決め逆転',
 '指挥负荷':'IGLの負担','轻度':'軽い','中度':'中程度','较重':'やや重い','重度':'重い','指挥分心':'IGLの集中力低下','指挥过载':'IGLの過負荷',
 '己方战术优势失效':'自チームの戦術的優位が消失','下赛季接任主指挥':'来季からIGLに就任','年终转型':'シーズン終了時の役割変更',
 '本年度没有符合 EVP 评选条件的普通赛事。':'今季はEVP選考の対象となる通常大会がありませんでした。','综合能力已达到天赋上限。':'総合力がポテンシャルの上限に達しました。',
 '已捧起 Major 奖杯。':'Majorで優勝を果たしました。','曾闯入 Major 决赛，距离捧杯只差一场胜利。':'Major決勝に進出し、優勝まであと1勝に迫りました。',
 '职业生涯':'キャリア','NEW CAREER':'新規キャリア','CAREER REPORT':'キャリア記録','CAREER UPDATE':'キャリアニュース','CAREER':'キャリア','STEP':'ステップ'
});
const names241=new Intl.DisplayNames(['ja'],{type:'region'});
for(const [name,code] of Object.entries(regions))ja241[name]=names241.of(code);
const pattern241=new RegExp(Object.keys(ja241).sort((a,b)=>b.length-a.length).map(k=>k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|'),'gu');
function translate241(v){
 if(Object.hasOwn(ja241,v))return ja241[v];
 return v.replace(/截至 2026 年底未退役，(\d+) 岁/,'2026年末時点で現役（$1歳）')
 .replace(/(\d+) 年退役，(\d+) 岁/,'$1年に引退（$2歳）')
 .replace(/曾 (\d+) 次登上世界第一。/,'世界ランキング1位を$1回獲得。')
 .replace(/曾拿到 (\d+) 枚 Major MVP。/,'Major MVPを$1回獲得。')
 .replace(/第 (\d+) 图/g,'マップ$1')
 .replace(/回到第 (\d+) 项？该项及后续结果将被清除。/,'$1番目の抽選に戻りますか？この項目以降の結果は削除されます。')
 .replace(/从 (S\d) 开始/g,'$1から出場')
 .replace(/(\d+) 岁于 (\d+) 年出道/g,'$2年に$1歳でデビュー')
 .replace(pattern241,k=>ja241[k]).replace(/，/g,'、')
}
const notice241={
 link:'シミュレーションについて',title:'キャリアを始める前に',
 intro:'CS Career Simulatorへようこそ。実際のCSの大会や選手構成をもとに、もう一つの世界を作りました。ルーレットで選手人生を最後まで楽しめるよう、史実や大会ルールの一部を簡略化しています。',
 history:'史実データ',facts:[
 '各チームには年ごとに代表的なメンバー構成を一つ採用しています。実際の大会の先発と異なる場合や、同じ選手が同一年に複数のチームに登場する場合があります。',
 'メインAWPやIGLなど一部の役割は過去のデータから推定し、不明な能力値はモデルで補っています。',
 'チームの改名、買収、解散、選手の移籍などはすべてを再現しているわけではありません。'],
 model:'シミュレーションのルール',rules:[
 '能力値、ポテンシャル、成長曲線はゲーム内の計算に使われます。契約、移籍、成長、引退には運も影響します。',
 '世界ランキング、大会招待、Major出場条件、地域別の出場枠は簡略化しています。一部の大会では各ラウンドの進行を省略し、出場チームや結果が史実と異なることがあります。',
 'MVP、EVP、年間TOP 20はゲーム独自の基準で選出します。国籍、言語、年齢、地域による制限も簡略化しています。'],
 people:'実在の人物・団体について',fiction:'試合のハイライトや一部のニュースはフィクションです。ゲーム内の物語、評価、移籍、試合結果は、実在の人物や団体の経験、能力、見解を示すものではありません。',
 unofficial:'本作は非公式のシミュレーションです。Valve、HLTV、大会主催者、クラブ、プロ選手とは公式な関係はありません。',
 motto:'出発点は史実から。その先の未来はルーレット次第。',hide:'次回から自動表示しない',ok:'確認してゲームを始める →'
};
const feedback241=['更新履歴','最新','フィードバック','カテゴリー','内容（1,000文字以内）','連絡先（任意）','ゲームの不具合|データの誤り|ゲームバランス|機能の提案|その他','送信する','閉じる','Brevo経由で開発者に送信します。パスワードや秘密鍵は入力しないでください。送信される追加情報','送信中…','ありがとうございます。メールサービスが受け付けました。','送信先が未設定のため送信できませんでした。','送信回数の上限に達しました。しばらくしてからお試しください。','送信を確認できませんでした。後でもう一度お試しください。','内容を入力してください。'];

const locales225={
 ja:{name:"日本語",tag:"ja",notice:notice241},
 zh:{name:'简体中文',tag:'zh-CN',notice:{
 link:'模拟说明',title:'开始你的职业生涯之前',
 intro:'欢迎来到 CS Career Simulator。我们用真实的 CS 赛事和阵容数据搭建了一个平行世界。为了让一段职业生涯能在转盘上玩完，部分历史细节和比赛规则做了简化。',
 history:'历史数据',facts:[
 '每支战队每年选取一套代表阵容。它可能与某场比赛的实际首发不同，同一名选手也可能出现在当年的多支战队中。',
 '部分主狙、指挥和其他位置由历史数据推断。缺失的能力数据由模型估算。',
 '战队更名、收购、解散和转会等事件可能未被完整还原。'],
 model:'模拟规则',rules:[
 '能力值、天赋和成长曲线仅用于游戏计算。签约、转会、成长和退役都带有随机性。',
 '世界排名、赛事邀请、Major 资格和赛区名额采用简化规则。部分赛事省略了逐轮比赛，参赛队伍和结果可能与历史不同。',
 'MVP、EVP 和年度 TOP 20 由游戏独立评选。国籍、语言、年龄和赛区限制也做了简化。'],
 people:'真实人物与组织',fiction:'比赛名场面和部分新闻由游戏虚构。随机生成的剧情、评价、转会和赛果不代表相关个人或组织的真实经历、能力或立场。',
 unofficial:'本项目为非官方模拟作品，与 Valve、HLTV、赛事主办方、俱乐部及职业选手均无官方关联。',
 motto:'历史决定了你的起点，转盘决定了你的未来。',
 hide:'不再自动显示',ok:'我已了解，开始游戏 →'}},
 tw:{name:'繁體中文',tag:'zh-Hant',notice:{
 link:'模擬說明',title:'開始你的職業生涯之前',
 intro:'歡迎來到 CS Career Simulator。我們用真實的 CS 賽事和陣容資料打造了一個平行世界。為了讓你能用轉盤玩完整段職業生涯，部分歷史細節和比賽規則做了簡化。',
 history:'歷史資料',facts:[
 '每支戰隊每年選用一套代表陣容，可能與特定比賽的實際先發不同。同一名選手也可能出現在當年的多支戰隊中。',
 '部分主狙、指揮和其他位置由歷史資料推斷。缺少的能力資料由模型估算。',
 '戰隊更名、收購、解散和轉會等事件可能未被完整還原。'],
 model:'模擬規則',rules:[
 '能力值、天賦和成長曲線僅用於遊戲計算。簽約、轉會、成長和退役都帶有隨機性。',
 '世界排名、賽事邀請、Major 參賽資格和賽區名額採用簡化規則。部分賽事省略了逐輪比賽，參賽隊伍和結果可能與歷史不同。',
 'MVP、EVP 和年度 TOP 20 由遊戲獨立評選。國籍、語言、年齡和賽區限制也做了簡化。'],
 people:'真實人物與組織',fiction:'比賽精彩時刻和部分新聞由遊戲虛構。隨機產生的劇情、評價、轉會和賽果不代表相關個人或組織的真實經歷、能力或立場。',
 unofficial:'本專案為非官方模擬作品，與 Valve、HLTV、賽事主辦單位、俱樂部及職業選手均無官方關聯。',
 motto:'歷史決定了你的起點，轉盤決定了你的未來。',
 hide:'不再自動顯示',ok:'我已了解，開始遊戲 →'}},
 en:{name:'English',tag:'en',notice:{
 link:'About the simulation',title:'Before you start your career',
 intro:'Welcome to CS Career Simulator. Your career starts with real CS rosters and tournament data. We simplified some historical details and competition rules so you can play through a career one spin at a time.',
 history:'Historical data',facts:[
 'Each team has one representative lineup per year. It may differ from the lineup at a specific event, and a player may appear on multiple teams in the same year.',
 'We infer some AWP, IGL and other roles from historical data and estimate missing player ratings.',
 'The simulation may omit team name changes, acquisitions, disbandments and roster moves.'],
 model:'Simulation rules',rules:[
 'Ratings, potential and growth curves are game mechanics. Chance affects signings, transfers, development and retirement.',
 'World rankings, invitations, Major qualification and regional slots follow simplified rules. Some events skip individual rounds. Teams and results may differ from historical records.',
 'The game awards MVPs, EVPs and annual Top 20 spots using its own criteria. It also simplifies nationality, language, age and regional restrictions.'],
 people:'Real people and organizations',fiction:'Match highlights and some news stories are fictional. Generated stories, assessments, transfers and results do not represent the actual experiences, abilities or views of the people or organizations involved.',
 unofficial:'This unofficial project has no affiliation with Valve, HLTV, tournament organizers, clubs or professional players.',
 motto:'History sets your starting point. The wheel decides what comes next.',
 hide:'Don’t show automatically',ok:'Got it, let’s play →'}}
};
const notice=$('notice225'),pref225='cs-career-hide-notice';
let language=localStorage.getItem('cs223-language')||'zh';
if(!Object.hasOwn(locales225,language))language='zh';
for(const id of ['language','noticeLang']){
 const el=$(id);
 el.replaceChildren(...Object.entries(locales225).map(([key,l])=>new Option(l.name,key)));
 el.value=language;
}
const logs228=(/*CHANGES228*/[]).sort((a,b)=>b.date.localeCompare(a.date)||b.version.localeCompare(a.version,undefined,{numeric:true}));
const latest228=logs228[0].date+'/'+logs228[0].version+'/'+(logs228[0].revision||1);
const copy228={
 ja:feedback241,
 zh:['更新日志','最新','反馈','反馈类型','反馈内容（最多 1000 字）','联系方式（选填）','游戏错误|数据错误|平衡性|功能建议|其他','提交反馈','关闭','将通过 Brevo 发给开发者。请勿填写密码或密钥。随附信息','发送中…','感谢反馈，邮件服务已接收。','反馈邮箱尚未配置，内容未发送。','提交过于频繁或已达限额，请稍后再试。','发送未确认，请稍后再试。','请填写反馈内容。'],
 tw:['更新日誌','最新','回饋','回饋類型','回饋內容（最多 1000 字）','聯絡方式（選填）','遊戲錯誤|資料錯誤|平衡性|功能建議|其他','送出回饋','關閉','將透過 Brevo 寄給開發者。請勿填寫密碼或金鑰。隨附資訊','傳送中…','感謝回饋，郵件服務已接收。','回饋信箱尚未設定，內容未送出。','送出過於頻繁或已達上限，請稍後再試。','傳送未確認，請稍後再試。','請填寫回饋內容。'],
 en:['Updates','Latest','Feedback','Category','Message (up to 1,000 characters)','Contact (optional)','Game bug|Data error|Balance|Suggestion|Other','Send feedback','Close','Sent to the developer via Brevo. Leave out passwords and keys. Included details','Sending…','Thanks! The email service accepted your feedback.','Feedback email is not configured. Nothing was sent.','Too many submissions. Try again later.','Delivery unconfirmed. Please try again later.','Enter your feedback.']
};
let context228='',sending228=false;
function panelLabels228(){
 const t=copy228[language];
 $('updates228').textContent=t[0];$('feedback226').textContent=t[2];
 $('updates228').classList.toggle('unread',localStorage.getItem('cs-seen-update')!==latest228);
 $('close228').setAttribute('aria-label',t[8]);
}
$('close228').onclick=()=>$('panel228').close();
$('updates228').onclick=()=>{
 const t=copy228[language],box=$('notes228');
 $('form228').hidden=true;box.hidden=false;box.replaceChildren();
 $('title228').textContent=t[0];
 logs228.forEach((x,i)=>{
  const header=document.createElement('h3'),list=document.createElement('ul');
  header.textContent='V'+x.version+'　'+x.date+(i?'':'　· '+t[1]);
  for(const line of x[language]||x.en){const li=document.createElement('li');li.textContent=line;list.append(li)}
  box.append(header,list)
 });
 $('panel228').showModal();$('panel228').scrollTop=0;
 localStorage.setItem('cs-seen-update',latest228);panelLabels228()
};
$('feedback226').onclick=()=>{
 const t=copy228[language],sel=$('kind228'),prev=sel.value;
 $('form228').hidden=false;$('notes228').hidden=true;
 ['title228','type228','message228','optional228','submit228'].forEach((id,i)=>$(id).textContent=t[[2,3,4,5,7][i]]);
 sel.replaceChildren(...t[6].split('|').map((v,i)=>new Option(v,['Bug','Data','Balance','Suggestion','Other'][i])));
 if(prev)sel.value=prev;
 const season=(state.season||'').split('·');
 context228=['V1.0',season[0]?.trim(),season[2]?.trim(),state.step?'Step '+state.step:''].filter(Boolean).join(' · ').slice(0,220);
 $('info228').textContent=t[9]+'\n'+context228;
 $('panel228').showModal();$('panel228').scrollTop=0
};
$('form228').onsubmit=async e=>{
 e.preventDefault();if(sending228)return;
 const t=copy228[language],out=$('response228'),form=e.currentTarget;
 const message=$('body228').value.trim();
 if(!message){out.textContent=t[15];return}
 const payload={kind:$('kind228').value,message,contact:$('contact228').value.trim(),context:context228};
 sending228=true;out.textContent=t[10];
 for(const el of form.elements)el.disabled=true;
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),18000);
 try{
  const r=await fetch('/feedback',{method:'POST',headers:{'Content-Type':'application/json','X-Game':'215'},body:JSON.stringify(payload),signal:ctl.signal});
  if(r.ok && await r.text()==='200'){form.reset();out.textContent=t[11]}
  else out.textContent=t[r.status===503?12:r.status===429?13:14]
 }catch{out.textContent=t[14]}
 finally{clearTimeout(timer);sending228=false;for(const el of form.elements)el.disabled=false}
};
$('form228').oninput=()=>{if(!sending228)$('response228').textContent=''};
function paintNotice(){
 const n={...locales225.en.notice,...locales225[language].notice};
 $('about225').textContent=n.link;
 panelLabels228();
 $('noticeTitle').textContent=n.title;
 $('hideLabel').textContent=n.hide;
 $('accept225').textContent=n.ok;
 const body=$('noticeText');body.replaceChildren();
 function add(tag,value,parent=body){
  const item=document.createElement(tag);item.textContent=value;parent.append(item);return item
 }
 add('p',n.intro);
 for(const [heading,items] of [[n.history,n.facts],[n.model,n.rules]]){
  add('h3',heading);const list=add('ul','');for(const item of items)add('li',item,list)
 }
 add('h3',n.people);add('p',n.fiction);add('p',n.unofficial);add('strong',n.motto);
 body.scrollTop=0;
}
function openNotice(auto){
 $('hide225').checked=auto||localStorage.getItem(pref225)==='1';
 notice.showModal();$('noticeText').scrollTop=0;
}
$('about225').onclick=()=>openNotice(false);
$('accept225').onclick=()=>{
 localStorage.setItem(pref225,$('hide225').checked?'1':'0');
 notice.close();
};
function tr(v){
 if(language==="ja"&&typeof v==="string")return translate241(v);
 if(v==='本年度没有符合 EVP 评选条件的普通赛事。')return {en:'No regular event qualified for EVP consideration this season.',tw:'本年度沒有符合 EVP 評選條件的普通賽事。'}[language]||v;
 if(v==='综合能力已达到天赋上限。')return {en:'Overall rating has reached its potential limit.',tw:'綜合能力已達到天賦上限。'}[language]||v;
 if(typeof v!=='string'||language==='zh'||!/[一-鿿]/.test(v))return v;
 if(language==='tw')return v.replace(/[一-鿿]/g,k=>traditional[k]||k);
 if(locales225[language].ui?.[v])return locales225[language].ui[v];
 if(english[v])return english[v];
 v=v.replace(/截至 2026 年底未退役，(\d+) 岁/,'Active at the end of 2026, age $1')
    .replace(/(\d+) 年退役，(\d+) 岁/,'Retired in $1 at age $2')
    .replace(/在队 (\d+) 季\s+休赛 /,'Seasons played: $1    Inactive: ')
    .replace(/在队峰值 (\S+)\s+·\s+(\d+) 年 /,'Peak rating: $1 · $2 · ')
    .replace(/名场面 (\d+) 次（含队友及对手）/,'Highlights: $1 (including teammates and opponents)')
    .replace(/曾 (\d+) 次登上世界第一。/,'Ranked #1 worldwide in $1 season(s).')
    .replace(/曾拿到 (\d+) 枚 Major MVP。/,'Major MVP awards: $1.')
    .replace(/冠军 (\d+)\s+普通 (\d+)\s+超精 (\d+)\s+Major (\d+)/,'Titles: $1 · Regular: $2 · Super-elite: $3 · Major: $4')
    .replace(/Major 参赛 (\d+)\s+决赛 (\d+)\s+冠军 (\d+)/,'Major appearances: $1 · Finals: $2 · Wins: $3')
    .replace(/(\d+) 岁出道/,'Debut at age $1').replace(/第 (\d+) 图/,'Map $1')
    ;

 return v.replace(pattern223,k=>' '+english[k]+' ').replace(/，/g,', ').replace(/。/g,'.').replace(/（/g,' (').replace(/）/g,')').replace(/ +/g,' ').trim()
}
const originals=new WeakMap();
function translateNode(root){
 if(root.nodeType===3){
  if(root.parentElement?.closest('script,style,#resume,#notice225,#about225,#feedback226,#updates228,#panel228,#language,#player,option:not(#fields option),select[name="首队"] option:not([value=""])'))return;
  const raw=originals.get(root)??root.data;
  if(!/[一-鿿]/.test(raw)&&!/^(?:NEW CAREER|CAREER|STEP)(?:　| |$)/.test(raw))return;
  originals.set(root,raw);
  const converted=tr(raw);
  if(root.data!==converted)root.data=converted;
 }else if(root.nodeType===1){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  while(walker.nextNode())translateNode(walker.currentNode)
 }
}
function localize(){
 document.documentElement.lang=locales225[language].tag;
 paintNotice();
 $('profileBox').setAttribute('aria-label',tr('当前属性'));
 translateNode(document.body);document.title=tr('CS / 职业生涯')
}
$('language').onchange=$('noticeLang').onchange=e=>{
 language=e.target.value;
 $('language').value=$('noticeLang').value=language;localStorage.setItem('cs223-language',language);
 localize();if(!busy&&state.stage)render(state)
};
new MutationObserver(events=>{for(const e of events)for(const node of e.addedNodes)translateNode(node)}).observe(document.body,{subtree:true,childList:true});
localize();

if(localStorage.getItem(pref225)!=='1')openNotice(true);
