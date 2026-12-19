"""Offline review. Keeps all ties. Does not change annual scores."""
from pathlib import Path
import csv,sqlite3
from contextlib import closing

def review():
    folder=Path(__file__).resolve().parent/'cs_data'/'ratings'
    with closing(sqlite3.connect((folder/'ratings.sqlite').as_uri()+'?mode=ro',uri=True)) as db, (folder/'top20_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('年份 类别 并列排名 选手编号 昵称 能力 评级 有效图数 评分来源 当年第20位分数'.split())
        print('年份 | 第5 | 第10 | 第20 | S级 | 达到第20位的不足30图人数')
        for year in range(2016,2026):
            rows=db.execute('SELECT player_id,nickname,score,grade,maps,method FROM player_year WHERE year=? ORDER BY score DESC,maps DESC,player_id',(year,)).fetchall()
            scores=[r[2] for r in rows if r[4]>=30]
            line=scores[19]
            extra=0
            for row in rows:
                if row[2]<line: break
                eligible=row[4]>=30
                extra+=int(not eligible)
                rank=scores.index(row[2])+1 if eligible else ''
                w.writerow([year,'达标样本' if eligible else '补分观察',rank,*row,line])
            print(year,scores[4],scores[9],line,sum(x>=90 for x in scores),extra,sep=' | ')
    print('REVIEW OK | cs_data/ratings/top20_review.csv')
if __name__=='__main__':
    review()
