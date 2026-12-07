# Tip Time

A Discord bot for a speedrunning community of about 20 players. Its main feature runs **"Round the World"** races: a team picks a set of games, races through them back to back, and the bot tracks the split time for each game and keeps a leaderboard of the fastest completed runs. It also runs a coin-based betting system, animated horse races, and a strike tracker.

Built with Python, py-cord and MongoDB. In use since May 2023.

## Features

**Round the World races**
- Start a run with `$start`, then pick 1-10 games and up to two teammates (or go solo) from Discord dropdown menus
- Each game gets its own button; the bot records start and finish times for every game as the team plays
- Finished runs are saved with total time and in-game time
- `$leaderboard` shows the fastest completed runs, with team, team size, total time and in-game time

**Betting and coins**
- Every player starts with 500 coins
- Create a bet with custom outcomes through a Discord form (`$createbet`), place coins on an outcome, and check open bets and balances

**Community extras**
- Animated horse races with custom emoji (`$horserace`)
- A strike tracker for friendly accountability
- Admin-only commands for managing games and coins

## Commands

All commands use the `$` prefix.

| Command | What it does |
|---|---|
| `$start` | Start a Round the World run (choose games and teammates) |
| `$leaderboard` | Show the fastest completed runs |
| `$games` | List the games available for runs |
| `$addgame <name>` / `$deletegame <name>` | Add or remove a game |
| `$addme` | Register yourself with the bot |
| `$createbet` | Create a new bet with custom outcomes |
| `$bets` | List open bets |
| `$balance` | Check your coin balance |
| `$givecoins @user <amount>` | Admin: give coins to a user |
| `$horserace <name> <name> ...` | Start an animated horse race between the names given |
| `$strike @user [n]` / `$unstrike @user [n]` / `$strikes? [@user]` | Add, remove or check strikes |

## Tech stack

- **Python 3** with **py-cord** (Discord API), using async commands and interactive UI components (buttons, select menus, modals)
- **MongoDB** (pymongo) for users, runs, games, bets and coins
- **aiohttp** health check endpoint (`/health`) for hosting in production
- **pytest**, pytest-asyncio and **mongomock** for automated tests against an in-memory database

## Project structure

| File | Purpose |
|---|---|
| `server.py` | Entry point: starts the bot, plus a health check server in production |
| `bot_commands.py` | Command handlers |
| `views.py` | Discord UI components: game and teammate pickers, per-game buttons, bet form |
| `db.py` | MongoDB access for users, runs, games, bets and coins |
| `formatting.py` | Time formatting and leaderboard tables |
| `horse_race.py` | Horse race logic |
| `tests/` | Unit and integration tests (104 tests) |

## Running it locally

1. Create and activate a virtual environment:
   ```bash
   python -m venv env
   source env/bin/activate   # Windows: env\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root:
   ```
   MODE=development
   DISCORD_TOKEN=<your Discord bot token>
   MONGO_CONNECTION_URL=<your MongoDB connection string>
   ```
   Create a bot and token in the [Discord Developer Portal](https://discord.com/developers/applications). A free MongoDB Atlas cluster works for the database.
4. Start the bot:
   ```bash
   python server.py
   ```

## Testing

```bash
pytest                                   # run all tests
pytest --cov=. --cov-report=html         # with a coverage report
```

The tests use mongomock, so they don't need a real database or a Discord connection. See [`tests/README.md`](tests/README.md) for testing patterns.

## How it's maintained

Players report bugs and request features directly in Discord. I reproduce the issue, fix it on a feature branch, and merge through a pull request once the tests pass. I use Claude Code to help refine, optimize and add features, and I review every change before it's merged.

## Credits

Built and maintained by [Joseph Gutierrez](https://www.linkedin.com/in/joseph-gutierrez-107a21159), with contributions from Angelo Jay Delacruz and Mark Vincent Go.