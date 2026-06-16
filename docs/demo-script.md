# RLArena — Demo Script & Recording Guide

A 60–90 second walkthrough that shows the platform end-to-end. Use it to record the README
demo GIF and the screenshots.

## Setup

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
docker compose up --build
```

Wait until:
- `http://localhost:8000/health` returns `{"status":"ok",...}`
- `http://localhost:8000/docs` loads the OpenAPI UI
- `http://localhost:5173` loads the dashboard (top-right badge shows **API online**)

## Recommended run settings (for recording)

Use a short run so the agent visibly improves within the clip:

| Setting | Value |
|---------|-------|
| Board size | **8** (fastest) or **12** (nicer-looking board) |
| Episodes | **50** (quick demo) |
| Seed | **42** |
| Reward shaping | **on** |

> 50 episodes keeps the clip short. For a stronger final agent in a longer recording,
> bump episodes to 150–300 — the code is unchanged, it just trains longer.

## Demo recording flow

Record these steps in order:

1. **Open the dashboard** → `http://localhost:5173`. Show the hero title, the three stat
   cards (Completed / Best score / Active), and the Recent Runs table. **[dashboard.png]**
2. **Launch a small run.** In **Launch training run**, set Board size **8** (or 12),
   Episodes **50**, Seed **42**, Reward shaping **on**, then click
   **▶ Launch Training Run**.
3. **Show live metrics and the Snake board.** The Live Run panel appears — capture the
   Snake board updating and the reward / mean-reward / loss / epsilon / episode-length
   charts streaming in. Watch epsilon decay and mean reward trend up. **[live-run.png]**
4. **Open the completed run.** When the status badge flips to **Completed**, click the run
   (or **Details**) to open the run detail page; show the config summary and full metrics
   charts. **[run-detail.png]**
5. **Show the replay.** In **Best episode replay**, press **▶ Play**, scrub the slider, and
   change speed (2× / 4×). **[replay.png]**
6. **Open the leaderboard.** Go to **Leaderboard**; show the completed run ranked by eval
   score, with rank medals, algorithm, seed, and episodes. **[leaderboard.png]**

The full clip of steps 1–6 becomes **[demo.gif]**.

## Screenshot checklist

Save each capture to `docs/assets/` with these exact filenames, then embed them in the
README:

- [ ] `docs/assets/dashboard.png` — landing dashboard (stat cards + run launcher)
- [ ] `docs/assets/live-run.png` — live charts + Snake board mid-training
- [ ] `docs/assets/run-detail.png` — run detail page (config + full charts)
- [ ] `docs/assets/replay.png` — best-episode replay viewer
- [ ] `docs/assets/leaderboard.png` — leaderboard ranking
- [ ] `docs/assets/demo.gif` — 60–90s end-to-end walkthrough (steps 1–6)

## Recording tips

- Record at ~1280×800 for crisp captures; trim the GIF to < 15 MB so GitHub displays it.
- Suggested tools: ScreenToGif (Windows), Kap or LICEcap (macOS), Peek (Linux).
- For PNGs, use your OS screenshot tool; crop to the app content (hide the browser chrome).

## Quick CPU sanity check (no UI)

To confirm training works without recording anything:

```bash
docker compose run --rm backend python -m app.rl.training.smoke --episodes 50 --board-size 8 --seed 42
```

This prints the random-policy baseline and the trained agent's eval score, and exits
non-zero if the agent fails to beat a random policy.
