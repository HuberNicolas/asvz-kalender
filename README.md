<div align="center">

# ASVZ Kalender

**Get ASVZ classes as a calendar feed (ICS), updated automatically by GitHub Actions and Pages**

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![iCalendar](https://img.shields.io/badge/iCalendar-ICS-0A66C2)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2×_daily-2088FF?logo=githubactions&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-none-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

[Quick start](#quick-start) · [Usage](#usage) · [Calendar subscription](#calendar-subscription) · [Configuration](#configuration)

</div>

ASVZ Kalender reads the public class schedule of the ASVZ (Zurich university sports) and writes the classes you care
about into a calendar file, `asvz.ics`. It needs no login. A GitHub Actions workflow builds the file twice a day and
publishes it on GitHub Pages, so you can subscribe to it on your phone.

## Features

- 📅 **Calendar feed** in iCalendar format, for Apple Calendar, Google Calendar, Outlook and others
- 🔁 **Updates itself**: the workflow rebuilds the feed twice a day and deploys it to GitHub Pages
- 🎯 **Filters per sport**: which classes of which sport go into the feed is set in `SPORT_RULES`
- 🏟️ **Filters per sports centre**, in the code or with the `ASVZ_FACILITIES` variable
- 🏕️ **Courses, camps and events** of all sports, if their title contains one of your keywords
- 🖥️ **Terminal list** of the next days, optionally only classes with free places
- 📦 **No dependencies**: only the Python standard library

> [!NOTE]
> Written in December 2026 for my own calendar.

## Quick start

Requirements: Python 3.9 or newer. Nothing to install.

1. Clone the repository:

   ```bash
   git clone git@github.com:HuberNicolas/asvz-kalender.git
   ```

   ```bash
   cd asvz-kalender
   ```

2. Build the feed:

   ```bash
   python3 asvz_ics.py
   ```

   The file is written to `asvz.ics`. Send it to your phone (AirDrop, mail) and open it. This imports the classes
   once, without updates. For a feed that updates itself, see [Calendar subscription](#calendar-subscription).

## Usage

```text
python3 asvz_ics.py [-o OUT] [--list [DAYS]] [--free]
```

| Argument | Default | Meaning |
|---|---|---|
| `-o`, `--out` | `asvz.ics` | Output file |
| `--list` | off | Also print the classes of the next `DAYS` days in the terminal (`7` if no number is given) |
| `--free` | off | In the list, show only classes with free places |

Examples:

```bash
# Feed and the next 7 days in the terminal
python3 asvz_ics.py --list

# Feed and the next 14 days, only classes with free places
python3 asvz_ics.py --list 14 --free
```

## Calendar subscription

The workflow [`.github/workflows/asvz.yml`](.github/workflows/asvz.yml) runs at 04:17 and 12:17 UTC and deploys the
feed to GitHub Pages. My feed is at `https://hubernicolas.github.io/asvz-kalender/asvz.ics`.

To run your own feed with your own filters:

1. Fork the repository or copy the files, including the `.github` folder, into a **public** repository.
2. Settings → Pages → Source: **GitHub Actions**.
3. Actions → "Update ASVZ calendar" → **Run workflow**.
4. The feed is now at `https://<your-username>.github.io/<repository>/asvz.ics`.
5. iPhone: Settings → Calendar → Accounts → Add Account → Other → **Add Subscribed Calendar** → paste the URL.

The number of free places in each event is a snapshot from the last run.

## Configuration

The settings are at the top of [`asvz_ics.py`](asvz_ics.py), under `--- Settings ---`:

| Setting | Default | Meaning |
|---|---|---|
| `FACILITIES` | `[]` (all) | Only these sports centres, as substrings, for example `["Irchel", "Hönggerberg"]` |
| `CYCLING_CLASS`, `FPT` | `False` | Indoor cycling and Functional Performance Training |
| `YOGA_REGULAR`, `MEDITATION_GUIDED` | `False` | Regular yoga classes and the guided meditation; yoga courses and specials are always in |
| `KONDI_ONLY_EVENING` | `True` | Kondi only from 17:00 or on weekends |
| `ADVICE_ONLY_FREE` | `True` | Fitness advice only with a free slot |
| `TEST_OFFERS` | `False` | Tests such as BIA, often with a fee |
| `SKIP_CANCELLED` | `True` | Leave out cancelled classes |
| `SPECIAL_KEYWORDS` | `lauf`, `velo`, `schwimm`, … | Courses, camps and events of any sport go in if their title or sport contains one of these words; German, because the ASVZ titles are German |
| `SPORT_RULES` | – | Which classes of each sport go in |

To filter sports centres without changing the code, set `ASVZ_FACILITIES`, for example
`ASVZ_FACILITIES=Polyterrasse,Irchel`:

- locally in `.env` (`cp .env.example .env`; `.env` is in `.gitignore`),
- for the workflow as a repository variable: Settings → Secrets and variables → Actions → Variables.

The feed needs no credentials and the workflow uses no secrets. The feed URL on GitHub Pages is public: anyone with
the link sees which classes you filter, but nothing about you.

## Known issues

- The script uses an unofficial endpoint of the ASVZ website. A change there can break it. Do not query it more than
  a few times a day.

## License

The code is licensed under the [MIT License](LICENSE).

## Author

Nicolas Huber · [GitHub](https://github.com/HuberNicolas) · nicolas.huber.dev@gmail.com
