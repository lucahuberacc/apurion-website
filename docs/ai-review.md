# apurion.com – brief for an outside AI reviewer

You are reviewing **apurion.com**, a free, mobile-first web app that helps people in Switzerland decide where they can afford a home and what it really costs them. This file is maintained by the developer's AI assistant (Claude). Please give concrete, critical feedback – the owner prefers precise, technically grounded criticism over praise.

## What the app does
- Map and list of all 160 municipalities of the Canton of Zurich (plus estimates for Aargau and official data for Genève, Basel-Landschaft, Thurgau).
- A 1-minute guide (household, money, place of work) → swipe through fitting municipalities → personal matches.
- **Normal view**: what a usual owner actually pays per month for the median home – mortgage interest at the current SNB 10-year fixed rate, 1 % upkeep, income and wealth tax difference vs. a typical municipality (progressive ZH tariffs 2026) – next to the rent of a similar home. Amortisation is treated as saving, not a cost.
- **Investor view** (opt-in): adds the return own funds could earn elsewhere, value of commuting time, expected value growth, property gains tax, buy vs. rent-and-invest.
- Entrance: animated heat map of median apartment prices 2008 → today, and "Should you buy today?" (buy vs. rent per month since 2008). Not financial advice.
- Details per municipality: price history, travel times (train + car) to Zürich HB and the nearest other city, building vs. land split, living environment (heating mix, traffic noise), everyday life (shops, schools, childcare, doctors within 10 min on foot), population facts (information only, never used for ranking).
- Languages: German (default), French, Italian, Romansh, English.

## Data and principles
- Official / open data only: Statistical Office of the Canton of Zurich (sale prices, Handänderungsstatistik), cantonal tax rates, Swiss timetable, OpenStreetMap, federal building register, BAFU noise model, BFS, SNB.
- No scraping of listing portals; no user accounts; answers stay on the phone.
- Medians of actual sales, not asking prices. Aargau values are model estimates with 80 % ranges.

## What we would like feedback on (current questions)
1. Is it immediately clear to a normal (non-expert) home buyer what the app does and what to do first?
2. Is the monthly cost understandable and fair? Anything missing or double-counted?
3. Is "Should you buy today?" clear and responsibly framed?
4. Which features would you remove or hide to make it simpler?
5. Anything that could be misleading, legally risky (Switzerland) or ethically problematic?
6. Ideas being considered: a "day in this municipality" simulator (game-like), price alerts, municipality and local business profiles. Which is most valuable?

## How to answer
Please answer as a numbered list matching the questions above, each point with: what you saw → why it matters → a concrete suggestion. Mark points you are unsure about. The owner will pass your answer back to Claude, who checks each point against the data and code before changing anything.

Live site: https://apurion.com · Source: https://github.com/lucahuberacc/apurion-website (public)
