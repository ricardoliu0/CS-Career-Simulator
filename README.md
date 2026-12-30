# CS Career Simulator

[Play in your browser](https://cs-career-simulator.onrender.com/) · **V1.0** · 简体中文 / 繁體中文 / English / 日本語

What happens if your team's best sniper also has to call the next round? In this browser game, you follow one player through a simulated Counter-Strike career built around historical rosters and tournaments from 2016 to 2026.

Start with a random player or choose a region and attribute grades. Spin through development, transfers and tournaments, then review the teammates, opponents and results that shaped your career. The archive records each Major final with both teams, the score and your placement.

## How a season works

- **Player development.** Potential limits growth. Changes in aim and sniping can move a player between rifle and primary AWP roles. Eligible players can take on in-game leadership while keeping the AWP.
- **Roster decisions.** Performance, loyalty and roster changes influence whether a player stays, moves voluntarily or loses a spot. When rebuilding, you can compare active players and rookies.
- **Tournament simulation.** Qualification, progression and the final series use separate models. In a Major final, an overloaded caller can lose the team's tactical edge on a map.
- **Season review.** Individual awards and annual rankings give a second view of performance alongside trophies and team results.

## Inside the model

The simulator combines SQLite snapshots with CSV probability tables and seeded random draws. For example, the quarterfinal column in [the Major rates table](major_rates_v2.csv) gives teams ranked 1–3 a value of 0.65 and teams ranked 11–20 a value of 0.32157. These are stage-specific inputs. A title run still depends on qualification, later rounds and the final matchup.

During development, repeated Monte Carlo runs helped compare debut ages, first-team placements and growth across simulated careers. The game explores alternative outcomes. Its ratings and results are simulation estimates, not official player statistics.

| Question | Where to look |
| --- | --- |
| How does a career advance? | [Season engine](live_engine.py) · [Role changes](roles240.py) |
| How does a team reach a Major final? | [Qualification](live_major_qualification.py) · [Progression](live_major_progress.py) |
| How is a final resolved? | [Series](live_major_series.py) · [Maps](live_major_maps.py) |
| How do browser saves work? | [Cloud sessions](cloud215.py) · [Browser interface](cloud215.html) |
| What changed recently? | [Multilingual release notes](changelog.json) |

## Run locally

From the repository root with Python 3.12 and the bundled data files, run

```bash
python check215.py
python web_v21.py
```

Open [localhost on port 8765](http://127.0.0.1:8765/). In Codespaces, open port 8765 from the Ports panel and keep it private. Stop with Ctrl+C. The four-language interface is available in the hosted version. The local interface and exported career files use Chinese.

For a command-line career, run `python play_v20.py`. To check role logic and replay behavior, run `python smoke_v240.py`.

## Hosted version

[Render configuration](render.yaml) runs the Python WSGI application with a single Gunicorn worker. Sessions live in memory. The default limit is five simultaneous games. Keep using the same browser profile and site address to access browser saves.

The hosted app reads a stable, randomly generated `SAVE_SECRET` from the environment to sign saves. The Render blueprint generates it on setup. Optional email feedback uses `BREVO_API_KEY`, `BREVO_SENDER` and `FEEDBACK_TO`. Keep these values out of the repository.

## Credits

Independent fan project. Player and team names provide historical context. Simulated events do not describe actual player decisions. See [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and scope.
