# Swim times redesign: spec and design

Status: **draft for Ben's approval**, revised on 30 Nov 2026 with Ben's answers (section 10). Nothing here is built yet. Mockups are in [`docs/mockups/`](mockups/), and screenshots are in [`docs/mockups/screenshots/`](mockups/screenshots/).

Checked against the live sources on 30 November 2026.

## 1. Summary

The app becomes four short, phone-first tabs (Swims, PBs, QTs, Rankings) for a **list of swimmers Ben manages himself**. The list lives in the repo (`config/swimmers.json`). It starts with 3, and new swimmers are added by a code change when Ben asks. Users pick a swimmer from the switcher at the top left or in Settings, and can't add, edit or remove swimmers in the app. One season picker in the header (2027 / 2028) chooses the championship year, and each level rolls over on its own closing date.

- **Swims**: the last 3 galas, with one 44px row per race (position, race, time). Tap a row to see the gap to the Cheshire and North West standards.
- **PBs**: one row per event in stroke accordions that start collapsed. Columns are 25m PB, 50m PB, Cheshire, North West and National.
  - A PB missing on one course is shown converted and marked `≈`.
  - A "Compare as age" picker defaults to the swimmer's age.
- **QTs**: pick any age from 8 to 18+, a gender and a level, and get a bare table of times.
- **Rankings**: read from a daily Redis snapshot instead of being fetched from Swim England while you wait.
- **Loading**: every screen shows saved data at once. While newer data loads, a small **"Fetching updated times…"** pill appears. A swimmer Ben has just added, with nothing saved yet, gets the same pill over placeholder rows, never a blank page.

Rankings are slow because one cold load makes about 85 Swim England requests, each taking 1–1.8 s on their server. That came to 50 s measured, against a 60 s limit, and pressing Refresh after a gala throws the rankings cache away. The fix is to stop Refresh clearing rankings and to build a daily snapshot in the background. Expected result: Rankings opens in well under a second.

Recommendation: **evolve this repo in place** through a short series of PRs, not a new app.

## 2. Does the app compare against this year's or next year's times?

**Next year's (2027).** Both standards in the app are for championships held in 2027, which is the qualifying season open now.

| Level | What the app uses | Course | Age used | Qualifying window |
| --- | --- | --- | --- | --- |
| County | Cheshire County Championships **2027** consideration times | 25m | age at 31 Dec 2027 (Mia: 11) | since 1 Jan 2026, closing **23:59 Wed 23 Dec 2026** |
| Regional | Swim England North West Summer Regionals **2027** (SS27) | 50m | age at 31 Dec 2027 (Mia: 11) | 4 May 2026 – 31 Mar 2027 |

Where this is in the code:

- `data/qualifying-times.json` holds exactly one `county` object (`"id": "cheshire-2027"`, `"ageAtEndOfYear": 2027`) and one `regional` object (`"id": "senw-summer-2027"`). There is no other season and no selector.
- `lib/standards.ts` computes age as `standard.ageAtEndOfYear - yearOfBirth`, so Mia is compared as an 11-year-old.
- Rankings are different. `lib/config.ts` defaults `RANKINGS_AGE_AT` to `31/12/2026`, so the Rankings tab shows girls aged **10**. That is Swim England's normal 12-month age group for the same birth year.

Two problems are fixed by the season picker (section 5.7):

1. The county window has `"until": null`. The 2027 Championship Conditions (V2, 5 Nov 2026, clause 4) say entries close at **23:59 on Wednesday 23 December 2026**, so the app never tells you the county deadline has passed.
2. After 23 December the app would keep comparing against 2027 until someone edits the JSON. The 2028 county times usually come out around November, so for most of 2027 nothing will be published for 2028.

## 3. Data sources and constraints

### 3.1 Where each feature's data comes from

| Need | Source | Checked 30 Nov 2026 | Use |
| --- | --- | --- | --- |
| Name, birth year, gender, club and SC/LC PBs for each swimmer in `config/swimmers.json` | `swimmingresults.org/biogs/biogs_details.php?tiref=N` | 200 OK, 0.4–0.5 s. Includes PB and calendar-year season-best columns. An unknown number returns **200 with an empty page**, not an error. | Yes (already used). |
| Full swim history with dates | `individualbest/…`, `individualalltimes/`, `showmeets/` | Cloudflare 403, an email login, and disallowed in robots.txt | No. Do not try to get past the bot check. |
| Position, race and time at a gala | SportSystems HTML on the club host (`swimwarriors.z33.web.core.windows.net`), or any SportSystems link pasted in Settings | 200 OK, currently *Warriors Percy Mason Memorial 2026*. Lists **every swimmer at the meet**, from every club. | Yes. Find the rows by the name and club from the biog, and save the last 3 galas per swimmer (5.1). |
| Rankings places | `12months/last12.php` | 200 OK, 1.0–1.8 s per page, **maximum 100 rows per request** | Yes, via the daily snapshot only (section 6). |
| Cheshire county standards | Swim Cheshire [2027 consideration times](https://results.swimcheshire.org/events/2027/Champs/documents/2027ConsiderationTimes.pdf) and [conditions](https://results.swimcheshire.org/events/2027/Champs/documents/2027CheshireCountyChampionshipConditions-V2.pdf) | Both genders, ages 10–16 and Open, 25m. 50m times converted to 25m are accepted. | Yes. Transcribe by hand into repo JSON. |
| North West regional standards | [SS27 long-course qualifying times](https://swimnorthwest.org/wp-content/uploads/2026/07/SS27_qualifying_times.pdf) | Both genders, ages 11–12 to 17+, 50m. Converted SC times accepted. | Yes. |
| National times | Swim England National Summer Meet. There are no published qualifying times: entry is by invitation from the rankings, ages 13 to 18+, 50m only, converted times not accepted. | The **2026 cut-offs** (slowest accepted entry per age and event) come from the meet's accepted-entry and start-list documents. A third-party table of the same figures exists at hertsswimcoach.uk. | Yes, always shown and marked `*` as last year's figures (5.2, 5.3). Check the transcription against Swim England's own 2026 documents. |
| NW Winter Regionals, Cheshire Junior meet | — | — | **Not added** (Ben's decision). |

Standards are always transcribed by hand into versioned JSON in the repo and reviewed in a PR. The app never reads the PDFs at runtime.

### 3.2 Swim England terms, volume and privacy

Swim England's [Terms of Use](https://www.swimming.org/swimengland/website-terms-of-use/) forbid systematically downloading and storing site content without written consent, and robots.txt disallows the biography page. **Ben's decision: carry on with the current approach.** The app stays behind the passcode, is used by one or two people, and keeps the volume low. The build must still follow these rules:

- identify the app honestly in the User-Agent;
- never try to get past Cloudflare or reCAPTCHA;
- at most 2 requests at a time;
- a 15-minute backoff after any bot check, shared through Redis;
- rankings come only from the daily snapshot plus rate-limited manual updates (about 85 requests per listed swimmer per day);
- look up only the numbers in `config/swimmers.json`. There is no free-form lookup, no in-app adding, and no enumeration of numbers.

Privacy rules:

- Keep the passcode on every page and `noindex`.
- Store only the swimmers on Ben's list. When one is removed from the config, the next cron deletes their profile, galas and rankings keys.
- Swims shows only the selected swimmer's rows, never everyone at a meet.

## 4. Information architecture

```
┌ Header (52px, sticky) ────────────────────────────────┐
│ Mia Clarke ▾                     [2027 ▾]   ↻   ⚙     │
│ SE 1820449 · Girls · age 11 in 2027                   │
└───────────────────────────────────────────────────────┘
        ( ◌ Fetching updated times… )   ← only while loading
  Tab content (Swims | PBs | QTs | Rankings)
┌ Bottom tab bar (58px, fixed) ─────────────────────────┐
│  Swims      PBs       QTs      Rankings               │
└───────────────────────────────────────────────────────┘
```

- **Routes**: `/swims` (default; `/` redirects there), `/pbs`, `/qts`, `/rankings` and `/settings` (opened from the gear).
- **State** lives in the URL first and is remembered in cookies, so a link opens the same view:
  - `?se=`: the swimmer. Cookie `st_se`. The value **must be on Ben's list**; anything else is ignored and the first swimmer on the list is used.
  - `?season=`: the season. Cookie `st_season`. Default from 5.7.
  - Tab-local settings (`?age=13`, `?g=m`, `?level=nat`, `?course=lc`) stay in the URL only.
- **Header**:
  - The swimmer name opens the swimmer picker (Ben's list only).
  - The season pill opens the season sheet.
  - ↻ refreshes galas and PBs in the background and shows the fetching pill. It never touches rankings.
  - ⚙ opens Settings.
- **No explanatory paragraphs** on any tab. The only extra text allowed is one 12px meta line and the short asterisk notes from 5.7.

## 5. Component designs

All sizes are for a 390px-wide phone. Tokens and components are in [`docs/mockups/mockups.css`](mockups/mockups.css): tabular figures in tables (12–13px), 34px table rows, 44px list rows, 12px card radius and the current teal palette.

Shared marks:

- **≈** marks a time converted between 25m and 50m with the Swim England equivalent-time algorithm (`lib/convert.ts`). It is shown in muted italic.
- **\*** on a column header or a single time means the figure is the previous year's because the new one hasn't been released. A one-line note under the table explains it.
- **Shading**: green means achieved, amber means within 2%.

### 5.1 Swims: last 3 galas

![Swims](mockups/screenshots/swims.png)

- **Gala sections**: the 3 most recent galas as accordions, newest first. The newest is open; the other two are collapsed. Each header shows the meet name, a date chip and a `25m · 8` chip (course and number of swims).
- **Row** (44px): a position badge (gold, silver and bronze for 1st–3rd), the race, the time in bold, and a `PB` tag when it equals the biog PB. DQ, DNS and DNF replace the time in muted text.
- **Expanded row**: two lines only.
  - `Cheshire 1:33.00 25m ✓ 6.19 under` or `needs 0.84`
  - `North West 1:21.99 50m (≈1:27.70) needs 5.71`
  - The standards follow the season picker and its per-level rules. An asterisk appears on a previous-year time (5.7).
- **Where galas come from**: whenever the current meet is read (when Swims opens, on ↻, and in the daily cron), the swimmer's rows are saved to `st:galas:{se}`, keyed by meet. Only the newest 3 meets are kept.
  - The club host replaces each meet with the next one, so history builds up from the first deploy. On day one only the current gala exists, and the older two fill in as she swims.
  - A SportSystems link pasted in Settings counts as a gala source too.
- **Matching**: the name from the biog (or "known as") plus a club prefix. SportSystems shortens club names ("Warrington W"), so match on the first word of the ranked club.
- **Empty states**: `No galas saved yet`. If the list is empty, `No swimmers yet. Add one in Settings.`

### 5.2 PBs

Collapsed by default:

![PBs collapsed](mockups/screenshots/pbs.png)

Freestyle and Backstroke open, compared at age 11:

![PBs open](mockups/screenshots/pbs-open.png)

The same swimmer compared as age 13:

![PBs as age 13](mockups/screenshots/pbs-age13.png)

- **Controls**:
  - a **Compare as age** picker (8 to 18+), defaulting to the swimmer's age in the selected season, with `?age=` in the URL;
  - a legend: Got it, 2%, ≈ converted.
- **Accordions**: Freestyle, Backstroke, Breaststroke, Butterfly and IM, **all collapsed by default**, with the open state remembered in `localStorage`.
  - Summary chips show `CHE 4/4` and `NW 0/5`: events achieved out of events that have a standard at this age.
- **Grid columns**: `Event | 25m | 50m | CHE | NW | NAT`.
  - **25m / 50m**: the swimmer's real PB on that course. If there isn't one, show the other course's PB converted and marked `≈` (Mia's 800 Free 50m is `≈12:19.30`). If there is no conversion (100 IM), show a dash.
  - **CHE** (25m), **NW** (50m) and **NAT** (50m) show the standard time, shaded when achieved.
- **When a standard counts as achieved**:
  - Cheshire and NW use the best of the real time on that course and the converted other-course time, because both accept conversions.
  - National uses **real 50m times only**, because the meet does not accept converted times.
  - For Cheshire, prefer the biog's calendar-year season best when its year matches the window start. For example, "2026 Short Course" is exactly the 2027 window.
- **National column**: always shown.
  - The comparison age picks the band. Below 13, the column uses the youngest national band and the header says `NAT 13*`.
  - Cells read `—` where there is no event at that age (50s at 13–14) and `via 200` where entry is only through the longer race.
- **Age offset**: the comparison age applies to the picked season. A level still on an earlier season (NW after Cheshire has rolled over) uses that age minus the gap in years, so its band matches its own season.

### 5.3 QTs (qualification times)

All levels at age 11:

![QTs all](mockups/screenshots/qts.png)

Cheshire only:

![QTs Cheshire](mockups/screenshots/qts-cheshire.png)

National at age 13:

![QTs National 13](mockups/screenshots/qts-national-13.png)

- **Controls**:
  - an age picker from **8 to 18+**, so older bands can be looked at (an 11-year-old may already be inside the 13-year-old times), defaulting to the swimmer's age;
  - `Girls | Boys`, defaulting to the swimmer's gender;
  - level `All | Cheshire | NW | National`.
- **All** shows `Event | CHE 25 | NW 50 | NAT`. A single level shows `Event | time`.
  - Rows where every column is empty are hidden.
  - National follows the same rules as PBs: `NAT 13*` below 13, plus `—` and `via 200` cells.
- There is no text other than the asterisk notes. The season comes from the header picker.

### 5.4 Rankings

![Rankings](mockups/screenshots/rankings.png)

- **Controls**: `25m | 50m` toggle and `Girls 10 · 12 months`.
- **Meta line**: `Updated today 05:02 · next update tomorrow`.
- **Rows**: event, CHE, NW, NAT places. `>300` means not in the first 300. A blank means no swim in 12 months.
  - Expanded rows show each level's place, ranked time, date, meet and a link to the Swim England list.
- **Update now** is in Settings, rate-limited to once per 30 minutes per swimmer, and shows the fetching pill (5.5).

### 5.5 Loading: "Fetching updated times…"

Saved data (Rankings):

![Rankings fetching](mockups/screenshots/rankings-fetching.png)

Saved data (Swims):

![Swims fetching](mockups/screenshots/swims-fetching.png)

A swimmer newly added to the config, with nothing saved yet:

![Rankings first load](mockups/screenshots/rankings-first-load.png)

The rule: **no page waits on Swim England or the club site.** Every page renders from what is saved in Redis, and any live fetch happens in the background.

- **Pill**: centred, sticky just under the header, about 26px tall, a light teal background with a small spinner and the text `Fetching updated times…`. It does not push content down much and never blocks taps.
  - Use `role="status"` and `aria-live="polite"`.
  - Under `prefers-reduced-motion`, the spinner becomes a static dot.
- **When it shows**:
  - Rankings: a manual **Update now**, a first load, or the daily snapshot being more than 26 hours old.
  - Swims: on ↻, or on open when the saved gala is more than 2 minutes old on a gala day (when the meet index changed today).
  - PBs: on ↻, or when the profile is more than 6 hours old.
  - A swimmer newly added to `config/swimmers.json`: on every tab until their first data arrives.
- **With saved data**: show it straight away. The meta line says how old it is (`Showing yesterday 05:02`). When the background job finishes, the page swaps in the new data and the pill disappears.
- **With no saved data** (a swimmer just added to the list): the same pill over **placeholder rows**. On Rankings, event names come from the profile as soon as it loads (about 0.5 s), with grey bars in the place cells, and the meta line says `First load for this swimmer · about a minute`. PBs and Swims do the same with their own row shapes.
- **On failure**: the pill becomes muted text for 5 s, such as `Couldn't update · showing 05:02`, or `Swim England is busy · try later` after a bot check. The saved data stays.
- **Mechanics** (for the builder):
  - The server component reads Redis only and renders.
  - If the data is stale or missing, it starts the job with `after()` from `next/server`, under a Redis lock, and renders `<FetchingPill jobKey=… />`.
  - That small client component polls `GET /api/status?job=…` every 3 s (backing off to 10 s) and calls `router.refresh()` when the job completes.
  - Don't use `loading.tsx` or full-page spinners for data refreshes.

### 5.6 Swimmer picker

![Swimmer picker](mockups/screenshots/swimmer.png)

- Opened from the swimmer name at the top left. It is a plain list of Ben's swimmers, showing name and club, gender and birth year from Swim England, with a tick on the current one.
- **There is no number field and nothing to add or remove here.** Tapping a name switches the swimmer and closes the sheet.
- Names, club, gender and birth year come from `config/swimmers.json` (5.8), so the switcher never waits on Swim England. The mockup shows the three swimmers in the starting list.

### 5.7 Season picker

![Season sheet](mockups/screenshots/season.png)

As on 5 Jan 2027 (season 2028, Cheshire 2028 not released, NW still on 2027):

![PBs in 2028](mockups/screenshots/pbs-2028.png)

- **One picker, but each level follows its own closing date.**
  - A season is a championship year Y. Each level has an *active season*: the earliest year whose closing date (Europe/London) is still in the future.
  - Cheshire's closing date is 23:59 on 23 Dec of Y−1, and NW's is 31 Mar of Y.
  - Each level uses **the lower of the picked year and its own active season**.
- **Default pick**: Cheshire's active season.
  - Today that is 2027 for everything.
  - From 24 Dec 2026 the default becomes 2028. Cheshire moves to 2028, but **North West stays on 2027 until 31 Mar 2027**, and its header shows `NW ’27`.
- **Not yet released**: if a level's year isn't published, use the previous year's times with `*` on the column header (and on single times, as in Swims) and the note `* Based on 2027 times. 2028 times not released yet.`
  - National is always last year's cut-offs, so it always carries `*` and the note `* National: 2026 cut-offs. 2027 not released yet.`
- **Age**: the swimmer's age in the picked year (2027 → 11, 2028 → 12) is the default comparison age on PBs, QTs and Swims. Rankings keep Swim England's 12-month age, which is age at 31 Dec of the current calendar year by default instead of the hard-coded `31/12/2026`.
- **Options** are the years in `data/standards/` plus the next year. The sheet lists each level's own date.

### 5.8 Settings

![Settings](mockups/screenshots/settings.png)

Settings is a list of four rows: meet results link (the existing feature), **Swimmers** (select only), rankings update (last run, **Update now**) and lock. The source notes and links to the standards PDFs move here.

Swimmers (select only):

![Settings swimmers](mockups/screenshots/settings-swimmers.png)

- **Select only.** This is the same list as the switcher (5.6), with a tick on the current swimmer. Tapping a name selects it. There is **no way to add, edit or remove a swimmer in the app**: no number field, no ✕, no admin code.
- **The list lives in the repo**, in `config/swimmers.json`, in switcher order. The first entry is the default:

  ```json
  [
    { "se": "1820449", "name": "Mia Clarke",    "club": "Warrington Warriors SC", "gender": "F", "yob": 2016 },
    { "se": "1798851", "name": "Zach Hill",     "club": "Warrington Warriors SC", "gender": "M", "yob": 2015 },
    { "se": "1742502", "name": "Logan Dearden", "club": "Warrington Warriors SC", "gender": "M", "yob": 2015 }
  ]
  ```

- **Adding a swimmer** is a code change when Ben asks: add a line with the details from their public biography, open a PR, and deploy. On the first visit, and at the next 05:00 cron, the new swimmer shows the fetching pill with placeholder rows (5.5) while their first build runs.
- **Removing a swimmer** is also a code change: delete the line. The app ignores Redis keys for numbers that aren't in the file, and the cron deletes them.
- **No hard cap.** Each swimmer adds about 85 requests and about 50 s to the daily rankings job.
- **Starting list** (Swim England tirefs, details from their public biographies, checked 30 Nov 2026):

  | Tiref | Name | Club | Gender | Born | Comparison age 2027 |
  | --- | --- | --- | --- | --- | --- |
  | 1820449 | Mia Clarke | Warrington Warriors SC | Girls | 2016 | 11 |
  | 1798851 | Zach Hill | Warrington Warriors SC | Boys | 2015 | 12 |
  | 1742502 | Logan Dearden | Warrington Warriors SC | Boys | 2015 | 12 |

  The order is the switcher order, and the first swimmer is the default.

## 6. Rankings performance

### 6.1 Measurements

Replaying a cold Rankings load for Mia, from a VM whose Cloudflare edge is `IAD`, the same as Vercel's default `iad1` region:

| | |
| --- | --- |
| Lookups | 13 SC + 12 LC events × 3 levels = **75 lists**, plus 1 biography |
| Pages fetched | **85**: county 25, region 25, national 35 |
| Concurrency | 2 at a time with a 250 ms pause (`mapPool(jobs, 2, 250, …)`) |
| Wall time | **49.8 s**. `maxDuration` is 60 s. |
| Per page | time to first byte 1.0–1.8 s; connect and TLS under 0.12 s; about 100 KB |
| Bigger pages | `RecordsToView=500` and `1000` return an empty table |
| Bundle size | Not a factor. There are no client components. |

### 6.2 Causes

1. **About 85 slow requests run while the user waits.** Most of the time is Swim England's server building each page, so changing region barely helps.
2. **Refresh throws the rankings cache away.** `refreshData` calls `updateTag("rankings-data")` and sets `mia_fresh`, even when pressed on Swims.
3. **Nothing renders until everything finishes.** The page is `force-dynamic`, awaits `loadRankings()`, and has no `loading.tsx` or Suspense. Loads that go past 60 s fail.
4. **Smaller factors**: the cell cache key includes the PB; `blockedUntil` only applies within one serverless instance; and the biog is fetched again in the rankings path.

### 6.3 Fixes

| # | Change | Expected impact |
| --- | --- | --- |
| R1 | **Separate Refresh from rankings.** ↻ updates galas and PBs only. | Rankings stay warm through gala days. |
| R2 | **Daily snapshot** (Ben approved). Vercel Cron `0 5 * * *` calls `/api/cron/rankings` (protected by `CRON_SECRET`, `maxDuration` 300). It rebuilds `st:rankings:{se}:{ageAt}` for **every swimmer on Ben's list**, one at a time, under a lock. A run does as many swimmers as fit in about 240 s (about 4), then re-calls itself with a cursor through `after()` for the rest. **Update now**, or the first visit to a swimmer with no snapshot, starts the same job for one swimmer. | Load time drops from about 50 s to one Redis read plus render, **about 0.2–0.5 s**. A failed run leaves the previous snapshot visible with its date. |
| R3 | **Saved data first, with the fetching pill** (5.5). | First paint under 0.5 s every time, including a just-added swimmer's first load (placeholder rows, then data in about a minute). |
| R4 | **Reuse the profile** (`st:profile:{se}`), and key snapshot cells by event, course and level instead of the PB. | One request fewer per build, and no cold cells after a PB. |
| R5 | **Read at most 3 national pages** (`>300`). | About 2–10 fewer requests per build. |
| R6 | **Shared backoff** in `st:blocked-until`. | No instance keeps hitting Swim England after a bot check. |
| R7 | *(Optional)* pin functions to `lhr1`. | Under 0.1 s per request. |

## 7. Data model

### 7.1 Standards (repo, not Redis)

```
data/standards/index.json
data/standards/cheshire-county-2027.json
data/standards/senw-summer-2027.json
data/standards/se-national-summer-2026.json
```

```jsonc
{
  "id": "cheshire-county-2027",
  "level": "county",            // county | regional | national
  "season": 2027,               // championship year Y
  "name": "Cheshire County Championships 2027",
  "short": "CHE",
  "kind": "consideration",      // consideration | qualifying | cutoff
  "course": "SC",
  "acceptsConverted": true,
  "ageAt": "2027-12-31",
  "closes": "2026-12-23T23:59:00+00:00",
  "window": { "from": "2026-01-01" },
  "source": { "url": "https://results.swimcheshire.org/…/2027ConsiderationTimes.pdf", "checked": "2026-11-30" },
  "bands": [
    { "label": "10", "minAge": 10, "maxAge": 10,
      "female": { "50-freestyle": "36.50" },
      "male":   { "50-freestyle": "36.50" } }
  ]
}
```

- **National file**: `kind: "cutoff"`, `course: "LC"` and `acceptsConverted: false`, with bands 13 to 18+ for both genders. A value is a time, `"-"` (no event) or `"via 200"` / `"via 100"`.
- **Fallback**: a season with no file falls back to the latest earlier file, with `fallback: true`. That flag drives the asterisk.
- **Boys' columns** must be transcribed from all three sources. They are not in the current JSON.
- **Tests**:
  - every time parses;
  - both genders are present;
  - each level/season pair appears at most once;
  - the active season is correct on either side of 23/24 Dec and 31 Mar/1 Apr (Europe/London);
  - the comparison-age offset is right.

### 7.2 Redis (Upstash REST, existing integration)

| Key | Value | Expiry | Notes |
| --- | --- | --- | --- |
| `st:results-index` | `{url, savedAt}` | none | Rename of `mia:results-index`; read the old key as a fallback |
| `st:profile:{se}` | `{profile, fetchedAt}` | 7 days (stale after 6 h) | Kept beyond 6 h so there is always something to show |
| `st:galas:{se}` | `[{meetKey, name, date, course, swims:[…], savedAt}]`, newest 3 | none | Swims history |
| `st:rankings:{se}:{ageAt}` | `{cells:[…], fetchedAt, ms, blocked}` | none, overwritten | Daily snapshot |
| `st:job:{kind}:{se}` | `{state: running\|done\|failed, startedAt, finishedAt, error}` | 600 s | Drives the fetching pill; `SET NX` acts as the lock |
| `st:rankings-manual:{se}` | `1` | 1800 s | Rate limit for Update now |
| `st:blocked-until` | epoch ms | 900 s | Shared bot-check backoff |
| `st:cron-cursor` | index into `config/swimmers.json` | 3600 s | Where a chained cron run resumes |

### 7.3 Environment

- **Add** `CRON_SECRET`. The swimmer list is `config/swimmers.json`, not env or Redis. No admin code is needed. The `1820449` default in `lib/config.ts` goes.
- **Remove** `SWIMMER_NAME`, `SWIMMER_MEMBERSHIP`, `SWIMMER_YEAR_OF_BIRTH`, `SWIMMER_GENDER` and `RANKINGS_REVALIDATE_SECONDS`.
- `SWIMMER_CLUB_MATCH` and `RANKINGS_AGE_AT` stay as optional overrides.

## 8. Notes for the builder

Keep the existing parsers and tests; they are the valuable part.

- **Swimmer**: `lib/swimmer.ts` resolves the swimmer from `?se`, then `st_se`, then the first entry in `config/swimmers.json`. A number not in the file is ignored. The `namesMatch(…, SWIMMER_NAME)` checks go; the biog's member-number check stays. Gala rows are matched on the configured name and club.
- **Swimmer list**: `config/swimmers.json` is read-only at runtime. There are no server actions or API routes that add, edit or remove swimmers. A unit test checks its shape: unique 7-digit `se` values, gender `F`/`M`, a plausible `yob`, and at least one entry.
- **Standards and season**: `lib/standards.ts` gets `standardFor(level, season, event, age, gender)`, which returns `{time, raw, fallback}`. `lib/season.ts` handles active seasons, the effective season per level and the age offset.
- **Background jobs**: `lib/jobs.ts` (start, status, lock), `app/api/status/route.ts`, `app/api/cron/rankings/route.ts`, and `vercel.json` `crons`. The cron also refreshes saved swimmers' galas.
- **Rankings**: `lib/load-rankings.ts` splits into `lib/rankings/build.ts` and `lib/rankings/store.ts`.
- **Redis**: `lib/results-store.ts` becomes `lib/store.ts`.
- **UI**: `Header`, `TabBar`, `FetchingPill` (client), `SwimmerSheet` (client), `SeasonSheet` (client), `GalaList`, `PbGrid`, `QtTable`, `RankingsTable`.
  - Use `<details>` for expanding, and links for toggles.
  - Replace `globals.css` with the tokens from `docs/mockups/mockups.css`.

**Acceptance checks** (phone at 390px):

- No tab has a paragraph of explanation.
- Swims shows 3 galas with the newest open.
- PBs opens collapsed, marks converted times `≈`, always shows NAT, and changing the comparison age changes the bands.
- QTs offers ages 8 to 18+.
- On 24 Dec 2026 the default season is 2028: CHE shows `*` with the note, and NW shows `NW ’27` until 31 Mar 2027.
- Rankings opens in under 1 s from a snapshot.
- No page waits on an external site. Every refresh shows the pill over saved data.
- A new swimmer sees the pill with placeholder rows, not a blank page.
- The switcher lists Mia Clarke, Zach Hill and Logan Dearden and has no text field. `?se=` with a number not on the list shows Mia.
- Settings → Swimmers only selects; there is nothing anywhere in the app to add, edit or remove a swimmer. After the cron run, every swimmer in `config/swimmers.json` has a snapshot from today.
- ↻ never touches rankings.
- `npm test` passes, with new tests for seasons, standards files, the snapshot store and the job lock.

## 9. Evolve in place or start a fresh app?

**Evolve in place, in a new PR series.**

- **The tested hard parts already exist**: the biog, SportSystems and rankings parsers, the course conversion, the qualifying-gap logic, the passcode gate and the Upstash wiring.
- **The changes are presentation plus a few seams**: who the swimmer is, which season, and background jobs with snapshots. None needs a different framework or host.
- **The Vercel project, passcode and Upstash setup stay as they are.**

Suggested PR order:

1. **Standards v2 + season picker + QTs tab**: data and UI only. Fixes the county deadline.
2. **Snapshots, background jobs and the fetching pill**, with rankings first. Refresh is decoupled.
3. **Swimmer list + last 3 galas**: `config/swimmers.json`, the switcher sheet and Settings → Swimmers (select only), a cron over the list, and gala history.
4. **Compact Swims, PBs and Rankings UI** from the mockups.

## 10. Ben's decisions (30 Nov 2026)

1. **Long course**: support both. Show the real 50m (or 25m) time where it exists, otherwise the converted time marked `≈`. The earlier "Cheshire long course" column is replaced by the 25m and 50m PB columns. Cheshire only publishes 25m standards.
2. **National**: always shown. QTs ages go up to 18+. PBs keep the NAT column at every age, with a comparison-age picker that defaults to the swimmer's age.
3. **Before 2028 is published**: show 2027 times with `*` and a short note.
4. **Season**: one picker, but each level follows its own closing date. NW stays on the current season until 31 Mar even after Cheshire has rolled over.
5. **Swimmers**: Ben curates the list. It starts with 1820449 (Mia Clarke), 1798851 (Zach Hill) and 1742502 (Logan Dearden). The list lives in `config/swimmers.json` in the repo, and new swimmers are added by a code or config change when Ben asks. The app has no way to add, edit or remove swimmers: the switcher and Settings only select. Because of this, no admin code is needed. The daily rankings snapshot runs for every swimmer on the list.
6. **Data approach**: carry on as now, behind the passcode, for 1–2 users, at low volume, with the daily rankings snapshot.
7. **Swims**: keep and show the last 3 galas.
8. **No NW Winter or Cheshire Junior levels.**
9. **Loading**: show saved data at once, with a small "Fetching updated times…" pill while newer data loads. A swimmer with nothing saved sees the same message with placeholder rows.

Open questions for Ben, all small:

- **Boys' standards**: Zach and Logan need the boys' columns for Cheshire 2027, NW SS27 and the National cut-offs. These get transcribed from the PDFs. Ben could spot-check them.
- **Gala history**: it starts filling in when this ships, so only the current meet shows at first. Should Ben paste older SportSystems links in Settings to backfill?

Otherwise the remaining step is Ben's approval of this spec and the mockups.

## 11. Not in scope

- Implementing any of this.
- Merging, deploying, or changing the Vercel or Upstash configuration.
- Reading Swim England pages that are behind Cloudflare or a login.
- Para standards, NW Winter and the Cheshire Junior meet.
