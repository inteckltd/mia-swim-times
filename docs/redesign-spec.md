# Swim times redesign: spec and design

Status: **draft for Ben's approval**. Nothing here is built yet. Mockups are in [`docs/mockups/`](mockups/) with screenshots in [`docs/mockups/screenshots/`](mockups/screenshots/).

Checked against the live sources on 30 November 2026.

## 1. Summary

The app becomes four short, phone-first tabs (Swims, PBs, QTs, Rankings) that work for any Swim England number, not only Mia's. A single season pill in the header (2027 / 2028) chooses which championship year's standards every tab compares against.

- **Swims**: one 44px row per race (position, race, time). Tap a row to see the gap to the Cheshire and North West standards.
- **PBs**: one row per event, in stroke accordions that start collapsed. Columns are PB, Cheshire, North West, National and Cheshire long course.
- **QTs**: pick an age, a gender and a level, and get a bare table of times.
- **Rankings**: the same lists as today in a compact table. They are read from a daily Redis snapshot instead of being fetched from Swim England while you wait.

Rankings are slow because one cold load makes about 85 Swim England requests, each taking 1–1.8 s on their server. That came to 50 s measured, against a 60 s limit. Pressing Refresh after a gala throws the rankings cache away. The fix is to stop Refresh clearing rankings and to build rankings in the background into Redis. Expected result: Rankings opens in well under a second.

Recommendation: **evolve this repo in place** through a short series of PRs, not a new app.

## 2. Does the app compare against this year's or next year's times?

**Next year's (2027).** Both standards in the app are for championships held in 2027, which is the qualifying season that is open now.

| Level | What the app uses | Course | Age used | Qualifying window |
| --- | --- | --- | --- | --- |
| County | Cheshire County Championships **2027** consideration times | 25m | age at 31 Dec 2027 (Mia: 11) | since 1 Jan 2026, closing **23:59 Wed 23 Dec 2026** |
| Regional | Swim England North West Summer Regionals **2027** (SS27) | 50m | age at 31 Dec 2027 (Mia: 11) | 4 May 2026 – 31 Mar 2027 |

Where this is in the code:

- `data/qualifying-times.json` holds exactly one `county` object (`"id": "cheshire-2027"`, `"ageAtEndOfYear": 2027`) and one `regional` object (`"id": "senw-summer-2027"`). There is no other season and no selector.
- `lib/standards.ts` computes age as `standard.ageAtEndOfYear - yearOfBirth`, so Mia is compared as an 11-year-old.
- Rankings are different. `lib/config.ts` defaults `RANKINGS_AGE_AT` to `31/12/2026`, so the Rankings tab shows girls aged **10**. That is the same birth year and Swim England's normal 12-month age group, but the label differs from the standards tab.

Two problems to fix while adding the selector:

1. The county window has `"until": null`. The README says the PDF gives no closing date, but the 2027 Championship Conditions (V2, 5 Nov 2026, clause 4) say entries close at **23:59 on Wednesday 23 December 2026**. The app never tells you the county deadline has passed.
2. After 23 December the 2027 county window is shut, but the app will keep comparing against 2027 until someone edits the JSON. The 2028 county times are usually published in November (the 2026 V3 PDF was dated 24 Nov 2025 and the 2027 conditions 5 Nov 2026), so for most of 2027 there will be nothing published for 2028 yet.

The season selector (section 5.6) handles both.

## 3. Data sources and constraints

### 3.1 What each feature needs and where it can come from

| Need | Source | Checked 30 Nov 2026 | Use? |
| --- | --- | --- | --- |
| Name, birth year, gender, club and SC/LC PBs for **any** SE number | `swimmingresults.org/biogs/biogs_details.php?tiref=N` | 200 OK, 0.4–0.5 s, includes PB and calendar-year season-best columns. An unknown number returns **200 with an empty page**, not an error. | Yes (already used). See 3.2. |
| Full swim history with dates | `individualbest/personal_best.php`, `personal_best_time_date.php` | **403 Cloudflare "Just a moment"** | No. Do not try to get past the bot check. |
| | `individualalltimes/` (Personal Swimming Record) | Behind an email login on the biog page | No. |
| | `showmeets/` (Meet Results by Swimmer) | **Disallowed in robots.txt** | No. |
| Position, race and time at a gala | SportSystems HTML on the club host (`swimwarriors.z33.web.core.windows.net`) or any SportSystems link pasted in Settings | 200 OK. Today it holds *Warriors Percy Mason Memorial 2026*. Pages list **every swimmer at the meet**, from every club. | Yes (already used). Find the rows by the name and club from the biog. |
| Rankings places | `12months/last12.php` | 200 OK, not blocked by robots.txt. 1.0–1.8 s per page. **Maximum 100 rows per request**: `RecordsToView=500` returns an empty table. | Yes, from a background job (section 6). |
| Cheshire county standards | Swim Cheshire PDFs: [2027 consideration times](https://results.swimcheshire.org/events/2027/Champs/documents/2027ConsiderationTimes.pdf), [2027 conditions](https://results.swimcheshire.org/events/2027/Champs/documents/2027CheshireCountyChampionshipConditions-V2.pdf) | Both genders, ages 10–16 and Open, 25m. 50m times converted to 25m are accepted. | Yes. Transcribe by hand into repo JSON. |
| North West regional standards | [SS27 long-course qualifying times](https://swimnorthwest.org/wp-content/uploads/2026/07/SS27_qualifying_times.pdf) | Both genders, 11–12 through 17+, 50m, converted SC accepted | Yes. |
| | NW Winter Regionals (25m), [2026 PDF](https://swimnorthwest.org/wp-content/uploads/2026/03/SENW-Winter-Regional-2026-Consideration-Times-v1.pdf) | Youngest band is 14/Under. The 2026 meet was 7–8 Nov 2026; 2027 is not published yet. | Optional level later (question for Ben). |
| National standards | Swim England National Summer Meet | **No published qualifying times.** Entry is by invitation from the rankings, ages **13–18+ only**, 50m pool only, no converted times. Some third-party sites publish estimated 2026 cut-offs taken from start lists. | Blank below age 13. For 13+, see the question for Ben. |
| "Long course Cheshire" | Swim Cheshire 2026 and 2027 event indexes | Only the County Championships (25m) and a Junior / Level 3 meet. That meet's 2027 times PDF currently returns an HTML error page. **No Cheshire long-course championship was found.** | Mockups show the Cheshire 25m times converted to 50m ("CHE L"). Question for Ben. |

Standards are always transcribed by hand into versioned JSON in the repo and reviewed in a PR. The app never reads the PDFs at runtime. They change once a year, the PDFs have typos (`5.15..00`, `3.48..00`, merged cells), and a person should check every value.

### 3.2 Swim England terms, robots.txt and privacy

Ben should know about these before the build.

- **Terms of use.** Swim England's [Website Terms of Use](https://www.swimming.org/swimengland/website-terms-of-use/) (linked from the swimmingresults.org Individual Best page) say you must not *"create a database by systematically downloading and storing Site content; use any manual or automatic device in any way to gather Site content … without our express prior written consent."* The current app already reads the biography and up to 85 ranking pages automatically and caches them. Storing snapshots in Redis (section 6) is storage of site content. The risk is low for a private, passcode-protected family tool that makes a few hundred requests a day, but it is not zero. It is a decision for Ben.
- **robots.txt.** It disallows `/biogs/biogs_details.php` (the PB source) and `/showmeets/`. Robots.txt is aimed at crawlers. A family member typing in a number is closer to a browser visit, but it is still a clear signal.
- **The legitimate route.** Swim England launched a [secure API in October 2025](https://www.swimming.org/swimengland/se-teams-up-with-club-management-systems-to-simplify-swim-time-access/) for approved club systems, including Swim Manager, which Warrington uses. Asking the club, or emailing `support@swimming.org` / `customerservices@swimming.org` for written consent, would remove the risk.
- **Rules the build must follow**, whatever Ben decides:
  - identify the app honestly in the User-Agent;
  - never try to get past Cloudflare or reCAPTCHA (no headless browsers, no captcha solvers);
  - at most 2 requests at a time;
  - back off for 15 minutes after any bot check, shared across instances through Redis;
  - only look up numbers someone typed in, never enumerate numbers;
  - cap new-number lookups at 30 an hour.
- **Children's data.** Looking up any number means handling other children's names, birth years and times. The data is public on Swim England, but the app should not collect it.
  - Keep the passcode and `noindex`.
  - Store only swimmers someone explicitly saves, and let them be removed (removing deletes their cached profile and rankings).
  - Give profile caches a 6-hour expiry.
  - Never show a list of everyone at a meet. Swims shows only the selected swimmer's rows.

## 4. Information architecture

```
┌ Header (52px, sticky) ────────────────────────────────┐
│ Mia Clarke ▾                     [2027 ▾]   ↻   ⚙     │
│ SE 1820449 · Girls · age 11 in 2027                   │
└───────────────────────────────────────────────────────┘
  Tab content (Swims | PBs | QTs | Rankings)
┌ Bottom tab bar (58px, fixed) ─────────────────────────┐
│  Swims      PBs       QTs      Rankings               │
└───────────────────────────────────────────────────────┘
```

- **Routes**: `/swims` (default; `/` redirects there), `/pbs`, `/qts`, `/rankings` and `/settings` (opened from the gear, not a tab).
- **State** lives in the URL first and is remembered in cookies, so a link opens the same view:
  - `?se=1820449`: the swimmer. Cookie `st_se`. Default `DEFAULT_SE` env, then `1820449`.
  - `?season=2027`: the championship year. Cookie `st_season`. Default from section 5.6.
  - Tab-local toggles (`?course=lc`, `?level=nw`, `?age=12&g=m`) stay in the URL only.
- **Header**:
  - Tapping the swimmer name opens the swimmer sheet.
  - The season pill opens the season sheet.
  - ↻ refreshes the gala and PBs only, never rankings (section 6).
  - ⚙ opens Settings.
- **No explanatory paragraphs** on any tab. Dates, windows and sources move into the season sheet and Settings. Each tab may have at most one 12px meta line.

## 5. Component designs

All sizes are for a 390px-wide phone. Shared tokens and components live in [`docs/mockups/mockups.css`](mockups/mockups.css): 13px tabular figures in tables, 34px table rows, 44px list rows, 12px card radius and the teal palette kept from the current app.

### 5.1 Swims

![Swims](mockups/screenshots/swims.png)

- **Controls row**: a meet dropdown (the current meet; past meets are a later option, see question 7) and a course badge (25m or 50m, from `MEET_COURSE` or the meet).
- **Meta line**: `8 swims · results checked 18:20`.
- **Row** (`<details>`, 44px): a position badge (gold, silver and bronze for 1st–3rd), the race (`100 Back`), the time in bold, and a `PB` tag when the time equals or beats the biography PB.
  - DQ, DNS and DNF replace the time with the status in muted text.
- **Expanded row**: two lines only.
  - `Cheshire 1:33.00 25m — ✓ 6.19 under` or `needs 0.84`
  - `North West 1:21.99 50m (yours ≈ 1:27.70) — needs 5.71`. The SC→LC conversion uses the existing `lib/convert.ts`. 100 IM shows `no time`.
  - Colours: green when achieved, amber within 2%, ink otherwise.
  - If the swim is outside that level's qualifying window, show `outside window` in place of the gap.
- **Matching**: the swimmer's rows are found by the name from the biog (or "known as") **and** a club prefix. SportSystems shortens club names, so "Warrington Warriors SC" appears as "Warrington W". Match on the first word of the ranked club, as `SWIMMER_CLUB_MATCH` does today. If two rows match, show both.
- **Empty states**: `No swims for Mia at this meet yet` and `Enter a Swim England number` (opens the swimmer sheet).

### 5.2 PBs

Collapsed by default:

![PBs collapsed](mockups/screenshots/pbs.png)

With Freestyle and Backstroke open:

![PBs open](mockups/screenshots/pbs-open.png)

- **Controls**: `25m PB | 50m PB` toggle (default 25m) and a two-item legend ("Got it", "Within 2%"). The legend is the only explanatory text.
- **Accordions** (`<details>`): Freestyle, Backstroke, Breaststroke, Butterfly and IM, **all collapsed by default**. The open state is remembered in `localStorage`.
  - The summary shows chips like `CHE 4/4` and `NW 0/5`: events achieved out of events that have a standard at this age.
  - Only events with a PB on either course are listed.
- **Grid columns**: `Event | PB | CHE | NW | NAT | CHE L`.
  - Each standard cell shows the **standard time**, shaded green when achieved and amber when within 2%.
  - A dash means there is no standard for this age (for example county 800 Free at 11, or every national cell under 13).
- **When a standard counts as achieved**: same rule as today's `compareStandards`. Take the best of the PB on the standard's own course and the other-course PB converted, where the meet accepts conversions. National is 50m only, with no conversions.
  - For Cheshire, prefer the biog's **calendar-year season best** when its year matches the window start year. For example, the "2026 Short Course" column is exactly the 2027 window, which runs from 1 Jan 2026. Otherwise use the PB. The biog has no PB dates.

### 5.3 QTs (qualification times)

All levels:

![QTs all levels](mockups/screenshots/qts.png)

One level:

![QTs Cheshire](mockups/screenshots/qts-cheshire.png)

- **Controls**:
  - age dropdown (8 to 17+, defaulting to the swimmer's age in the selected season);
  - `Girls | Boys` (defaulting to the swimmer's gender);
  - level `All | Cheshire | NW | National`.
- **All** shows the columns `CHE 25 | CHE 50 | NW 50 | NAT`. A single level shows `Event | time`.
  - Rows where every column is empty are hidden.
  - National is disabled below 13, showing `13+` greyed out.
- No other text. The season comes from the header pill. Source links live in Settings → Standards.

### 5.4 Rankings

![Rankings](mockups/screenshots/rankings.png)

- **Controls**: `25m | 50m` toggle and `Girls 10 · 12 months` on the right.
- **Meta line**: `Updated today 05:02`. While a build is running it reads `Updating…`, and if one failed, `Swim England blocked the update; showing 28 Nov`.
- **Rows** (`<details>`): event, CHE, NW, NAT places. `>500` means not in the first 500. A blank means no swim in 12 months.
  - The expanded row shows each level's place, ranked time, date, meet, an in-window tick, and a `list` link to the Swim England page.
- **Update now** sits in Settings → Rankings update and is rate-limited to once per 30 minutes per swimmer.

### 5.5 Swimmer sheet

![Swimmer sheet](mockups/screenshots/swimmer.png)

- **Number field**: numeric keyboard, digits only, 6–8 characters. **Load** fetches the biog.
  - On success the app switches to that swimmer, adds them to the "Saved" list if the user chooses, and closes the sheet.
  - An unknown number shows `No swimmer found for 1234567`.
  - A bot check shows `Swim England is blocking lookups; try later`.
- **Saved list**: up to 6 swimmers. ✕ removes one and deletes their Redis keys.

### 5.6 Season selector

![Season sheet](mockups/screenshots/season.png)

- A season means a **championship year Y**:
  - County(Y) is the Cheshire County Championships in year Y: 25m, age at 31 Dec Y, closing in December of Y−1.
  - Regional(Y) is the North West Summer Regionals in year Y: 50m, age at 31 Dec Y, window from about May of Y−1 to March of Y.
- **Options**: every year in `data/standards/`, plus the following year marked `Not published yet`.
- **Default**: the earliest year whose county closing time (Europe/London) is still in the future.
  - Today (30 Nov 2026) that is **2027**.
  - From 00:00 on 24 Dec 2026 it becomes **2028**. Until 2028 is transcribed, its columns show the 2027 times in italics marked `guide` (or blanks, see question 3).
  - North West 2027 stays open until 31 Mar 2027, so the sheet lists each level's own deadline.
- **Age**: changing the season changes the age (2027 → 11, 2028 → 12) on PBs, QTs and Swims. Rankings keep Swim England's 12-month age, which is age at 31 Dec of the current calendar year. Their default should follow the calendar year instead of the hard-coded `31/12/2026`.

### 5.7 Settings

![Settings](mockups/screenshots/settings.png)

Settings is a list of four rows: meet results link (the existing feature), saved swimmers, rankings update status with an **Update now** button, and lock. The source notes and standards PDF links that are currently on the Swims page move here, under Standards.

## 6. Rankings performance

### 6.1 Measurements

Replaying exactly what a cold Rankings load does for Mia, from a VM whose Cloudflare edge is `IAD`, the same as Vercel's default `iad1` region:

| | |
| --- | --- |
| Lookups | 13 SC + 12 LC events × 3 levels = **75 lists**, plus 1 biography |
| Pages fetched | **85**: county 25, region 25, national 35 (50 Free SC national needed 3 pages; 50 Breast SC national read all 5 and still did not find her) |
| Concurrency | 2 at a time, 250 ms pause (`mapPool(jobs, 2, 250, …)`) |
| Wall time | **49.8 s**. `maxDuration` is 60 s. |
| Per page | time to first byte **1.0–1.8 s**; connect and TLS under 0.12 s. Each page is about 100 KB. |
| Bigger pages? | `RecordsToView=500` and `1000` return an **empty** table, so 100 rows is the limit. |
| Bundle size | Not a factor. There are no client components (`"use client"` appears nowhere). |

### 6.2 Causes, in order of impact

1. **Every cold load does about 85 slow requests in series while the user waits.** Most of the time is Swim England's server building each page, not network distance, so changing region alone barely helps.
2. **Refresh throws the rankings cache away.** `refreshData` in `app/actions.ts` calls `updateTag("rankings-data")` and sets the `mia_fresh` cookie, even when it is pressed on the Swims tab. Ben uses Refresh after every race, so the next Rankings visit is almost always cold.
3. **Nothing appears until everything is done.** `app/rankings/page.tsx` is `force-dynamic` and awaits `loadRankings()` before rendering, with no `loading.tsx` or Suspense, so the screen stays blank for the whole time. If a load goes past 60 s it fails; the cells that finished are cached individually, so a retry gets further.
4. **Smaller factors**:
   - the cell cache key includes the PB, so a new PB makes that event cold;
   - `blockedUntil` is a module variable, so the bot-check backoff only applies within one serverless instance;
   - the biography is fetched again in the rankings path even though Swims just fetched it.

### 6.3 Fixes

| # | Change | Expected impact |
| --- | --- | --- |
| R1 | **Separate Refresh from rankings.** ↻ updates the gala and PBs only. Rankings get their own **Update now** in Settings. | Rankings stay warm through a gala day. Most opens become cache hits (under 1 s) straight away. |
| R2 | **Build rankings in the background into Redis.** A Vercel Cron job (`0 5 * * *`, daily, allowed on Hobby) calls `/api/cron/rankings` (protected by `CRON_SECRET`, `maxDuration` 300). It rebuilds `st:rankings:{se}:{ageAt}` for each saved swimmer, one at a time, under a lock. **Update now** and the first lookup of a new swimmer start the same job with `after()` from `next/server`. The page only reads the snapshot. | Rankings load time drops from about 50 s to one Redis read plus render, **roughly 0.2–0.5 s**, whatever Swim England is doing. A failed or blocked run leaves yesterday's snapshot visible with its date. |
| R3 | **Show the page immediately.** Render the header, controls and snapshot at once. With no snapshot yet (brand-new swimmer), show `Building rankings… about a minute` and refresh the snapshot every 5 s (`router.refresh()` from a small client component). | First paint under 0.5 s even on the very first lookup. |
| R4 | **Reuse the profile.** Rankings read `st:profile:{se}` instead of fetching the biog again. Snapshot cells are keyed by event, course and level (not by PB), and each records the time it was ranked with. | Saves 1 request and 0.5 s per build. No extra cold cells after a PB. |
| R5 | **Read fewer national pages.** Stop national at 3 pages (300). Show `>300` rather than reading pages 4–5, which in the measurement only helped one event and did not find her. | About 2–10 fewer requests per build (~5–12 s off the background job). Not visible to the user. |
| R6 | **Shared backoff.** Store `st:blocked-until` in Redis with a 15-minute expiry. | Stops parallel instances hitting Swim England after a bot check. |
| R7 | *(Optional)* Pin functions to `lhr1` (London). | A small gain (under 0.1 s per request). Low priority. |

Load on Swim England falls too. Today it is about 85 requests per cold load, repeated after every Refresh and every hour. After the change it is about 85 requests **per saved swimmer per day**, plus manual updates.

## 7. Data model

### 7.1 Standards (repo, not Redis)

Replace `data/qualifying-times.json` with one file per meet and season, plus an index:

```
data/standards/index.json
data/standards/cheshire-county-2027.json
data/standards/senw-summer-2027.json
```

```jsonc
// data/standards/cheshire-county-2027.json
{
  "id": "cheshire-county-2027",
  "level": "county",            // county | regional | national
  "season": 2027,               // championship year Y
  "name": "Cheshire County Championships 2027",
  "short": "CHE",
  "kind": "consideration",      // consideration | qualifying | estimate
  "course": "SC",
  "acceptsConverted": true,
  "ageAt": "2027-12-31",
  "window": { "from": "2026-01-01", "until": "2026-12-23T23:59:00+00:00" },
  "source": { "url": "https://results.swimcheshire.org/…/2027ConsiderationTimes.pdf", "checked": "2026-11-30" },
  "bands": [
    { "label": "10", "minAge": 10, "maxAge": 10,
      "female": { "50-freestyle": "36.50", "…": "…" },
      "male":   { "50-freestyle": "36.50", "…": "…" } }
  ]
}
```

- `index.json` lists meet ids by level and season. The season selector reads it.
- Boys' columns must be transcribed from both PDFs. They are present but not in the current JSON.
- **Tests**:
  - every time parses;
  - every band has both genders;
  - each level/season pair appears at most once;
  - times get slower as age goes down (a warning only, since the PDFs sometimes break this).
- "CHE L" is **derived** (county SC converted to LC), not stored, pending question 1.

### 7.2 Redis (Upstash, REST, existing integration)

| Key | Value | Expiry | Notes |
| --- | --- | --- | --- |
| `st:results-index` | `{url, savedAt}` | none | Rename of `mia:results-index`. Read the old key when the new one is missing. |
| `st:swimmers` | `[{se, name, club, yob, gender, addedAt}]`, max 6 | none | Saved list and cron targets |
| `st:profile:{se}` | `{profile, fetchedAt}` (parsed biog) | 6 h | ↻ bypasses it |
| `st:rankings:{se}:{ageAt}` | `{cells:[{event, course, level, rank, time, date, meet, href, note}], fetchedAt, ms, blocked}` | none, overwritten | Deleted when the swimmer is removed |
| `st:rankings-lock:{se}` | `1` | 300 s, `SET NX` | One build at a time |
| `st:rankings-manual:{se}` | `1` | 1800 s | Rate limit for **Update now** |
| `st:blocked-until` | epoch ms | 900 s | Shared bot-check backoff |
| `st:lookups:{yyyymmddhh}` | counter (`INCR`) | 3600 s | Cap of 30 new-number lookups an hour |
| `st:meet:{hash(url)}:{se}` | that swimmer's rows at that meet | 400 days | **Optional**, only if Ben wants a swims history (question 7) |

Gala results stay in the Next data cache (2–5 min) as today. They change by the minute on gala day and are not worth keeping.

### 7.3 Environment

- **Add** `DEFAULT_SE` (default `1820449`) and `CRON_SECRET`.
- **Remove**:
  - `SWIMMER_NAME`, `SWIMMER_MEMBERSHIP`, `SWIMMER_YEAR_OF_BIRTH`, `SWIMMER_GENDER` (these now come from the biog);
  - `SWIMMER_CLUB_MATCH` (now derived from the ranked club; it can stay as an override);
  - `RANKINGS_REVALIDATE_SECONDS`.
- `RANKINGS_AGE_AT` stays as an override only. By default it is 31 Dec of the current year.

## 8. Notes for the builder

The build should change as few files as it can and keep the existing parsers and tests, which are the valuable part.

- **Swimmer**: `lib/config.ts` drops the hard-coded swimmer. A new `lib/swimmer.ts` resolves the swimmer from `?se` / `st_se` / `DEFAULT_SE`. `namesMatch(profile.name, SWIMMER_NAME)` checks go; the biog's own member number check stays.
- **Standards**: `lib/standards.ts` gets `standardFor(level, season, event, age, gender)`. `lib/season.ts` handles options and the default, with unit tests around 23/24 Dec in Europe/London. `lib/windows.ts` reads windows from the meet files.
- **Rankings**: `lib/load-rankings.ts` splits into `lib/rankings/build.ts` (the existing fetch and parse loop, minus `unstable_cache`) and `lib/rankings/store.ts` (Redis). Add `app/api/cron/rankings/route.ts` and `vercel.json` `crons`.
- **Redis**: `lib/results-store.ts` becomes `lib/store.ts`, a general helper for Upstash REST commands.
- **UI**: new components `Header`, `TabBar`, `SwimmerSheet`, `SeasonSheet`, `SwimsList`, `PbGrid`, `QtTable` and `RankingsTable`.
  - Keep them server components where possible: `<details>` for expanding, and links for toggles.
  - Client components only for the two sheets, accordion memory and polling.
  - Replace `globals.css` with the tokens from `docs/mockups/mockups.css`.
- **Wording**: the visible title changes from "Mia Clarke" to the selected swimmer.

**Acceptance checks** (phone at 390px):

- No tab has a paragraph of explanation.
- Swims with 8 races fits in one screen.
- PBs opens with all accordions collapsed.
- QTs changes age, gender and level without reloading the page.
- Rankings opens in under 1 s with a snapshot present.
- ↻ does not touch rankings.
- After 23 Dec 2026 (Europe/London) the default season is 2028.
- An unknown SE number shows "No swimmer found".
- `npm test` passes, with new tests for the season default, standards files and snapshot read/write.

## 9. Evolve in place or start a fresh app?

**Evolve in place, in a new PR series.** Reasons:

- **The hard parts already exist and are tested against saved pages**: the biography parser, the SportSystems frameset and result parsers, the rankings table parser (including tie handling), the course-conversion algorithm and its published check, the qualifying-gap logic, the passcode gate and Upstash wiring. A fresh app would copy all of it.
- **The requested changes are mostly presentation plus three seams**: who the swimmer is (config to URL/cookie), which season (one JSON to a folder of meets), and how rankings are produced (in the request to a Redis snapshot). None needs a different framework or host.
- **The Vercel project, domain, passcode and Upstash integration stay as they are.** Nothing needs reconnecting.
- **What a fresh start would buy** is a generic repo name and no "Mia" defaults. That costs one rename, not a rewrite.

Suggested PR order, so each can be reviewed and shipped alone:

1. **Standards v2 + season selector + QTs tab**: data and UI, no change to how Swim England is read. Fixes the county deadline.
2. **Rankings snapshot**: Redis store, cron, Refresh decoupled, instant render. Gives the biggest speed-up.
3. **Any swimmer**: swimmer sheet, saved list, rate limit, removal of the `SWIMMER_*` env vars.
4. **Compact Swims, PBs and Rankings UI**: header, tab bar and grids from the mockups.

## 10. Questions for Ben

1. **"Long course Cheshire"**: there is no Cheshire long-course championship on Swim Cheshire's 2026/2027 pages. Did you mean (a) the Cheshire 25m times converted to 50m (what the mockups show as `CHE L`), (b) a specific meet (which one?), or (c) drop the column?
2. **National**: Swim England publishes no national qualifying times. The National Summer Meet is invitation-only from the rankings, ages 13+, 50m only. For Mia's age the column would always be blank. Should it (a) be hidden until 13, (b) show estimated cut-offs from the last meet's accepted entries, marked "est.", or (c) be dropped?
3. **Between 24 Dec and the 2028 publication**: should 2028 columns show the 2027 times as a marked guide (mockup), or stay blank?
4. **One season pill or one per level?** North West 2027 stays open until 31 Mar 2027 after Cheshire 2027 closes. The proposal is one pill, with each level's deadline in the sheet.
5. **Other swimmers**: whose numbers will you enter (siblings, friends, club mates)? Is a saved list of up to 6 enough?
6. **Swim England terms**: are you happy to continue on a private, low-volume basis, or would you rather ask Swim England or the club (Swim Manager API) for permission first?
7. **Swims history**: the club host replaces each meet's files with the next one. Should the app keep each saved swimmer's rows per meet in Redis, so Swims can show past galas?
8. **Extra levels later**: do you want NW Winter (25m, 14/Under and up) or the Cheshire Junior / Level 3 meet once they are published?

## 11. Not in scope

- Implementing any of this.
- Merging, deploying, or changing the Vercel or Upstash configuration.
- Reading Swim England pages that are behind Cloudflare or a login.
- Para standards.
