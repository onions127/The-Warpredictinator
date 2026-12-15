# Indicator discovery study: Claude run

Date: 2026-12-15. Prompt: [prompt.md](prompt.md). Machine-readable list: [claude-report.json](claude-report.json) (55 indicators: 48 hard, 7 soft, 41 backfillable to 2015).

Method: web search over the literature, think-tank and wire reporting, and Wikipedia's 2026 war pages (read partly through a summariser). Every claim below carries a URL. Items marked **unverified** could not be confirmed from a second source in this run. They are kept, not dropped.

**Main caveat:** the label file has about 10 independent episodes before 2026. Nearly everything below is episode evidence (anecdote with dates), not a statistical result. Treat every indicator as a hypothesis for the backtest.

---

## A. What the early-warning field says

| System / work | What drives its forecasts | Relevance here |
|---|---|---|
| ViEWS (Uppsala/PRIO) | Conflict history (lags, decay functions) dominates. A ViEWS slide gives it the top importance (0.877), ahead of neighbour conflict and news topics. Ensembles beat strong baselines. [slides](https://www.gdsd.statistik.uni-muenchen.de/2023_neu/presentations_speaker/hegre_gdsd_2023_corrected.pdf) · [JPR 2019](https://journals.sagepub.com/doi/10.1177/0022343319823860) · [JPR 2020](https://oecd-opsi.org/wp-content/uploads/2022/09/Hegre-et-al-2020-Journal-of-Peace-Research.pdf) | Confirms that our `days since last strike` backbone is right. Gains must come from things that shift risk within a dyad. |
| ACLED CAST | LightGBM (Tweedie) mostly on ACLED's own event history. Forecasts 4-week windows up to 6 months ahead and tends to under-forecast surges. [method](https://acleddata.com/methodology/cast-methodology) | Same lesson. ACLED's EULA restricts AI/ML use, so it is a poor training source for us. [EULA](https://acleddata.com/eula) |
| ICEWS (Ward et al.) | Event data plus structural covariates. A 3-month out-of-sample forecast was about as accurate as the in-sample fit. [Ward 2013](https://strathprints.strath.ac.uk/57198/1/Ward_etal_ISR_2013_toward_a_new_generation_of_conflict_prediction.pdf) | The one interstate test (a TU Delft MSc thesis, 2023) found event data weak for onset but useful for occurrence and escalation. [thesis](https://repository.tudelft.nl/file/File_82551fc9-af4f-4fde-8857-9cedb68958e1) This matches our setting, which is mostly recurrence and escalation. |
| News-based warning | Chadefaux: war-related news counts rise sharply before wars, with long leads for interstate wars. [JPR 2014](https://ideas.repec.org/a/sae/joupea/v51y2014i1p5-18.html) Mueller & Rauh: topic shares forecast violence. [APSR 2018](https://www.econ.cam.ac.uk/research/pub-abstracts?pub=1441) | Supports GDELT counts (already used) and suggests GKG theme shares as the next text feature. |
| PITF (Goldstone et al.) | Sparse 2-year model in which regime type dominates. [GMU](https://scip.gmu.edu/a-global-model-for-forecasting-political-instability/) | Structural; not useful at 7–90 days for two fixed dyads. |
| Geopolitical Risk index (Caldara–Iacoviello) | Newspaper share of war and threat articles. A daily series is published, updated on Mondays. [site](https://www.matteoiacoviello.com/gpr.htm) Its effect on oil is mixed. [ECB](https://www.ecb.europa.eu/pub/economic-bulletin/focus/2024/html/ecb.ebbox202308_02~ed883ebf56.en.html) EIA flags day-on-day spikes. [EIA](https://www.eia.gov/finance/markets/reports_presentations/2025/Guillermo_EIAWS_2025.pdf) | A cheap, backfillable, independently built news-salience series. |
| Prediction markets | Polymarket priced an Israeli strike near certainty just before 13 Jun 2025, and "before July" moved from 25% to 53% days earlier. [1](https://wearethemighty.com/military-news/gamblers-on-polymarket-predicted-the-latest-israel-iran-conflict) [2](https://www.yahoo.com/news/betting-market-sees-over-50-202049435.html) No systematic accuracy study found. | Keep as a benchmark only (plan decision). |
| Practitioner hindsight (Jun 2025) | Analysts list "weeks of visible indicators: IAEA censure, U.S. military repositioning". [Just Security](https://www.justsecurity.org/114548/the-israeli-strike-on-iran-the-u-s-saw-coming-but-couldnt-stop/) | Matches the case-study pattern below. Note the hindsight bias. |

**What transfers to a two-dyad, daily, rare-event problem:** conflict history, plus a small set of **trigger** and **commitment** variables (killings, vows, deadlines, IAEA findings, departures), plus news intensity. **What does not transfer:** structural country covariates (constant for us) and large ML ensembles (too few events).

---

## B. Indicators

The full list with every field is in [claude-report.json](claude-report.json). Summary by category:

- **Military posture (10):** ordered departures, travel advisories, carrier count (USNI), expedited carrier/bomber events, THAAD/Patriot, ADS-B tanker/airlift, airline suspensions, airspace/NOTAM/CZIB, IRGC exercises, Home Front Command guidance.
- **Nuclear (5):** IAEA board week (calendar), IAEA resolutions, 60% stockpile, inspector-access restrictions, legal deadlines (JCPOA/snapback).
- **Rhetoric (5):** open retaliation vow, US deadline days left, public "imminent" warnings, GDELT CAMEO 138, monthly leader-rhetoric score (soft).
- **Diplomacy (5):** talks breakdown, scheduled round (sign unclear), mediator activity, UNSC sessions, ceasefire/MoU expiry.
- **Proxies (6):** senior figure killed, Israel→Lebanon escalation, Israeli strikes on Iranian assets in Syria, militia attacks on US forces, US strikes on proxies, Houthis.
- **Economy/markets (7):** rial, OVX, shekel/TA-35, gold, Hormuz transits, war-risk premium (soft), prediction markets (benchmark).
- **Information (7):** GPR daily, GKG military-theme share, CAMEO 15, CAMEO 17, Google Trends, plus the two existing features (Wikipedia pageviews, strike-history decay) for incremental tests.
- **Domestic politics (4), public opinion (2), alliance calendar (4):** mostly weak or speculative. Kept so they can be ruled out explicitly.

### Data-source checks done in this run

| Source | Finding |
|---|---|
| GDELT GKG 2.0 | From Feb 2015, with themes and tone; raw files or BigQuery. [GDELT blog](https://blog.gdeltproject.org/introducing-gkg-2-0-the-next-generation-of-the-gdelt-global-knowledge-graph/) Much heavier backfill than the events files. |
| USNI Fleet Tracker | Archive confirmed from Nov 2017 ("USNI News-CNA Fleet and Marine Tracker"). [Nov 2017](https://news.usni.org/2017/11/20/usni-news-cna-fleet-marine-tracker-nov-20-2017) **2015–2017 not verified**, so `backfillable_2015 = false`. |
| State Dept advisories | 1–4 level system since 10 Jan 2018. [GlobalSecurity](https://www.globalsecurity.org/security/library/news/2018/01/sec-180110-state01.htm) No official archive of past levels; would need Wayback. |
| Rial (bonbast) | Daily GitHub archive of bonbast rates. [repo](https://github.com/SamadiPour/rial-exchange-rates-archive) The bonbast CLI covers 2012-10-09 onward. [pypi](https://pypi.org/project/bonbast/0.5.3) Licence not checked. Alternative: alanchand archive since 2008. [alanchand](https://alanchand.com/en/currencies-price/archive/usd?page=84) |
| Hormuz transits | IMF PortWatch daily from Jan 2019 via ArcGIS; lag of days to ~10 days with revisions. A CSV mirror exists. [straits.live](https://straits.live/data) |
| OpenSky history | Trino access free for research on application; not for bulk global pulls. [docs](https://openskynetwork.github.io/opensky-api/trino.html) |
| NOTAMs | **No free historical NOTAM archive found.** EASA CZIBs and safeairspace.net give a coarse history. [EASA](https://www.easa.europa.eu/en/domains/air-operations/czibs/czib-2026-04-r3) · [safeairspace](https://safeairspace.net/Iran/) |
| Google Trends | Official API in gated alpha with about a 5-year window. [Google](https://developers.google.com/search/blog/2025/07/trends-api) Not backfillable to 2015 through an approved route. |
| ACLED | EULA updated 8 Jul 2025; commercial use needs a licence; AI/ML use strictly limited. [EULA](https://acleddata.com/eula) · [usage terms](https://acleddata.com/contentusage) **Do not train on ACLED** without a licence. |
| GPR daily | Free XLS, weekly Monday update. [site](https://www.matteoiacoviello.com/gpr.htm) The country page (incl. Iran/Israel, monthly) showed a last update of Apr 2025, so it may be stale. [country](https://www.matteoiacoviello.com/gpr_country.htm) |
| War-risk insurance | No free series. Gulf AWRP was ~0.05% of hull value before 13 Jun 2025. [S&P](https://www.spglobal.com/energy/en/news-research/latest-news/shipping/061925-insurance-rates-jump-in-middle-east-conflict-zones-amid-iran-israel-attacks) It reached 7.5–10% in Jul 2026. [S&P](https://www.spglobal.com/energy/en/news-research/latest-news/shipping/072226-middle-east-shipping-insurance-costs-rise-on-hormuz-risks-marsh) |
| Israeli polls | INSS polls (Jun 2025, Mar 2026) were taken *after* strikes began. [i24](https://www.i24news.tv/en/news/israel/society/artc-81-of-israelis-back-iran-strikes-inss-poll-finds) · [INSS](https://www.inss.org.il/publication/survey-june-2025) They are coincident, not leading. |
| Airline suspensions | Press factboxes only; no structured archive. Apr 2024 [JPost](https://www.pressreader.com/israel/jerusalem-post/20240417/281878713417264) · Aug 2024 [Gulf Business](https://gulfbusiness.com/en/2024/industry/list-airlines-suspending-flights-middle-east) |

---

## C. Case studies

"Verified" means confirmed by at least one independent news source in this run, beyond Wikipedia.

| Episode (label) | 1–8 weeks before | Days before / coincident | Not moving / notes |
|---|---|---|---|
| **2018-05-10 IRN–ISR** | 10 Feb Iranian drone shot down. **9 Apr Israeli T-4 strike killed Iranian personnel; Iran vowed revenge.** **8 May US left the JCPOA.** [WINEP](https://www.washingtoninstitute.org/policy-analysis/irans-miscalculated-escalation-golan) · [TWZ](https://www.twz.com/20759/rockets-fly-over-the-golan-heights-as-a-larger-conflict-between-israel-and-iran-looms) | Rockets 9–10 May; Israel hit ~70 targets. [PBS](https://www.pbs.org/newshour/world/israel-hits-dozens-of-iranian-targets-in-syria-after-barrage) | Syrian theatre; regime of the shadow war. |
| **2019-06-20 RQ-4** | **5 May Lincoln CSG and bomber task force sent over threat indications** [Iran Primer](https://iranprimer.usip.org/node/5906); **15 May ordered departure Baghdad/Erbil** [NBC](https://www.nbcnews.com/politics/politics-news/state-department-orders-non-emergency-personnel-leave-iraq-posts-n1005806); May Fujairah tanker sabotage [TWZ](https://www.twz.com/27969/oil-tankers-supposedly-sabotaged-in-the-persian-gulf-as-u-s-carrier-group-approaches.md) | — | The June tanker attacks (Gulf of Oman) are not covered in this run. |
| **2020-01-08 IRN–USA** | 27 Dec K-1 attack; 29 Dec US strikes on Kataib Hezbollah; 31 Dec embassy storming; **3 Jan Soleimani killed**. [NPR](https://www.npr.org/2020/01/04/793364307/timeline-how-the-u-s-came-to-strike-and-kill-a-top-iranian-general) | 5-day lead from the killing. | A proxy → US strike → killing → direct-strike chain. |
| 2024-01-28 Tower 22 (proxy-major) | ~165 militia attacks on US forces since 17 Oct 2023. [FDD](https://www.fdd.org/analysis/2024/04/24/iran-backed-iraqi-militias-resume-attacks-on-u-s-forces/) · [Iran Primer](https://iranprimer.usip.org/blog/2024/feb/01/timeline-proxy-attacks-iraq-syria-and-jordan) | — | US struck proxies (2 Feb), **not Iran**, and a ~75-day lull followed. Proxy volume alone did not lead to a direct strike. |
| **2024-04-13 / 04-19** | **1 Apr Damascus consulate strike killed IRGC generals**; 3 Apr Austin complained of no warning. [Iran Primer](https://iranprimer.usip.org/blog/2024/apr/15/us-irans-unprecedented-attack-israel) | 10–12 Apr public "imminent" warnings; Biden "sooner rather than later". [ToI](https://www.timesofisrael.com/biden-predicts-iran-attack-on-israel-sooner-than-later-renews-warning-dont/) · [Bloomberg](https://www.bnnbloomberg.ca/israel-bracing-for-potential-direct-attack-from-iran-in-days-1.2058429). Airlines suspended TLV/Tehran/Beirut flights around the attack. | Iran signalled via Arab states that US forces would be hit if the US joined. |
| **2024-10-01** | 31 Jul Haniyeh; **27 Sep Nasrallah killed; 30 Sep Israeli ground entry into Lebanon.** [Axios](https://www.axios.com/2024/10/01/iran-missile-attack-israel) | US "imminent" warning on the morning of the attack; the IDF said that day it saw no imminent threat. [Salon](https://salon.com/2024/10/01/iran-launches-missile-at-israel-following-invasion-of-lebanon) | |
| **2024-10-26** | 14 Oct reports that Israel would hit military targets only, before the 5 Nov US election; 18 Oct leak of US documents on Israeli preparations. [Wikiwand](https://www.wikiwand.com/en/articles/October_2024_Israeli_strikes_on_Iran) · [Boston Globe](https://www.bostonglobe.com/2024/10/26/world/israels-first-open-attack-iran-targets-missile-sites-apparently-spares-oil-nuclear-ones/) | | The US election shaped target choice. A retaliation "owed" after 1 Oct was an open state for 25 days. |
| **2025-06-13 / 06-22 / 06-23** | Mar: Trump letter with a 2-month deadline [Bloomberg](https://www.bloomberg.com/news/articles/2025-03-19/trump-letter-gave-iran-two-month-deadline-for-nuclear-deal); late Mar–Apr B-2s at Diego Garcia [SCMP](https://www.scmp.com/news/world/united-states-canada/article/3305939/us-moves-b-2-bombers-indian-ocean-military-base-message-iran); 12 Apr Oman talks began; Vinson in CENTCOM from April [USNI](https://news.usni.org/2025/06/09/usni-news-fleet-and-marine-tracker-june-9-2025) | **11 Jun ordered departure Baghdad, authorized departure Bahrain/Kuwait, DoD family departures** [PBS](https://www.pbs.org/newshour/world/u-s-prepares-to-move-nonessential-personnel-from-baghdad-embassy-due-to-potential-regional-unrest); **12 Jun IAEA non-compliance finding (19–3–11)** [Al Jazeera](https://www.aljazeera.com/news/2025/6/12/un-nuclear-watchdog-says-iran-non-compliant-of-nuclear-safeguards); Polymarket ~99% [link](https://wearethemighty.com/military-news/gamblers-on-polymarket-predicted-the-latest-israel-iran-conflict) | The sixth negotiating round was reportedly due 15 Jun (**unverified in this run**). The rial was not clearly signalling. Pre-strike war-risk premium was flat at ~0.05%. |
| **2026-02-28 war** | Late Dec 2025–Jan protests and currency collapse; **23 Jan "armada" (Lincoln)** and airline cancellations; 10–11 Feb Netanyahu makes the case in the Situation Room; 13–14 Feb Ford ordered in; talks 6 Feb (Muscat), 17 and 26 Feb (Geneva) [Al Jazeera](https://www.aljazeera.com/news/2026/2/28/us-israel-bomb-iran-a-timeline-of-talks-and-threats-leading-up-to-attacks) · [Reuters via US News](https://www.usnews.com/news/world/articles/2026-02-20/analysis-us-and-iran-slide-towards-conflict-as-military-buildup-eclipses-talks) | **20 Feb 10-day deadline**; 24 Feb State of the Union warning; 27 Feb Omani "breakthrough" and embassy staff told to leave (the last **unverified**, Wikipedia only) [Prelude](https://en.wikipedia.org/wiki/Prelude_to_the_2026_Iran_war) | The prelude page warns of possibly AI-written sections. A buildup described as the largest since 2003. [Wikipedia](https://en.wikipedia.org/wiki/2026_United_States_military_buildup_in_the_Middle_East) |

### 2026 post-ceasefire exchanges (IRN–USA unless noted)

| Label date | What came before | Status |
|---|---|---|
| 19 Apr | 11 Apr Islamabad talks collapse; 13 Apr US blockade; 19 Apr US interception of M/V Touska, then Iranian drones launched at US warships. [Business Today](https://www.businesstoday.in/world/story/iran-launches-drone-attacks-on-us-ships-after-america-seized-iranian-vessel-near-hormuz-report-526402-2026-04-20) · [Times of Oman](https://timesofoman.com//article/170822-iranian-forces-launch-drones-toward-us-warships-after-attack-on-commercial-ship) | Verified (drone launch per Iranian media; no damage reported) |
| 4 May | US operation to reopen Hormuz; Iran claims a missile hit a US warship, which CENTCOM denies. [LWJ](https://www.longwarjournal.org/archives/2026/05/iran-claims-strike-on-us-warship-as-us-attempts-to-reopen-strait-of-hormuz.php) | Verified as claimed/disputed |
| 7 May | Iranian attack on US destroyers; US strikes. [Stripes](https://www.stripes.com/theaters/middle_east/2026-05-07/us-forces-iran-missiles-drones-21606879.html) | Verified |
| 25 May | US "defensive" strikes on mine-laying boats and launch sites; Qatar mediation from 22 May. [Dawn](https://www.dawn.com/news/amp/2003132) | Verified |
| 27–28 May | US strike near Bandar Abbas; IRGC missile at Ali Al Salem; US calls it a ceasefire violation. [PBS](https://pbs.org/newshour/world/us-military-accuses-iran-of-ceasefire-violation-after-kuwait-comes-under-missile-attack) · [Washington Times](https://www.washingtontimes.com/news/2026/may/28/us-military-confirms-iran-launched-attacks-kuwait-test-ceasefire/) | Verified |
| 3 and 6 Jun (Bahrain) | 1 Jun Iran ends talks; US strike on a blockade-running tanker; missiles at Bahrain/Kuwait. Iran claims Fifth Fleet HQ hits; CENTCOM denies. [PBS](https://www.pbs.org/newshour/world/u-s-iran-exchange-of-fire-in-gulf-tests-fragile-ceasefire) · [Dawn](https://www.dawn.com/news/2005606) · [CENTCOM](https://www.centcom.mil/MEDIA/PUBLIC-RELEASES/Article/4510668/centcom-forces-defeat-missiles-drones-launched-by-iran/) | Verified (damage claims disputed) |
| 7–8 Jun IRN–ISR | **Israeli strikes on Beirut** → IRGC missiles at Ramat David ("crossed all red lines"), the first fire on Israel since the April ceasefire; Israeli strikes on Iran. [Al Jazeera](https://www.aljazeera.com/news/2026/6/7/iran-fires-missiles-at-israel-after-beirut-attack-crossed-all-red-lines) · [ToI](https://www.timesofisrael.com/idf-confirms-damage-to-airbase-during-iranian-missile-attack-this-week/) | Verified |
| 9–11 Jun | IAEA Board resolution 10 Jun (21–3–10) [Al Jazeera](https://www.aljazeera.com/news/2026/6/12/un-watchdog-demands-iran-provide-information-on-nuclear-stockpile); Iranian strikes on neighbours after US strikes [Washington Times](https://m.washingtontimes.com/news/2026/jun/10/iran-launches-new-attacks-regional-neighbors-retaliation-us-strikes/); 49 Tomahawks (Wikipedia summary) | Partly verified (the Tomahawk count is not) |
| 17 Jun | Islamabad Memorandum, 60-day term (Wikipedia) | Context |
| 26–28 Jun | Exchanges; Iran attacks Kuwait and Bahrain after US strikes. [Al Jazeera](https://aljazeera.com/news/2026/6/28/iran-attacks-kuwait-and-bahrain-in-response-to-us-strikes) | Verified |
| 8–24 Jul | 7 Jul attack on the Qatari LNG tanker (attribution disputed); 8 Jul Trump declares the agreement "over"; 17 Jul three US killed at Muwaffaq Salti (Wikipedia) | **Unverified** beyond Wikipedia |
| 29 Jul | Label says US retaliation for a foiled attack on a Jordan base; Wikipedia summary mentions Saudi strikes on Iraqi militias. | **Unverified** |
| 17 Aug | MoU expiry; Trump demands "surrender". [Al Jazeera](https://www.aljazeera.com/news/2026/8/17/trump-demands-iran-put-up-the-white-flag-of-surrender-as-mou-expires) | Verified (context) |
| 30 Aug–5 Sep | **First US strike in about a month**: launchers on Larak; Iranian ballistic missiles at US forces in Jordan. [Al Jazeera](https://www.aljazeera.com/news/2026/8/30/us-strikes-irans-lark-island-in-first-attack-in-weeks) · [Fox/KTVU](https://www.ktvu.com/news/us-forces-launch-first-attack-iran-month) | Verified; the "missiles at US carrier" part is **unverified** |
| 9 Sep | 8 Sep US sank Iranian tankers → Iranian missiles at Muwaffaq Salti damaged A-10/F-15Es; **same day, IAEA Board referred Iran to the UNSC (23–3–8)**. [Air & Space Forces](https://www.airandspaceforces.com/iran-damages-a-10-f-15s-with-missile-attack-on-air-base-in-jordan/) · [The Aviationist](https://theaviationist.com/2026/09/10/iranian-strike-damages-u-s-aircraft-muwaffaq-salti-ab/) · [ACA](https://www.armscontrol.org/act/2026-10/news/iaea-reports-iran-un-security-council) | Verified (the attack is dated 8 or 9 Sep depending on source) |
| 2–9 Nov | 8 Oct Trump pledges no strikes before the 3 Nov midterms; 28 Oct Qatari plan rejected; 3 Nov Iran rejects the US counterproposal; US strikes on Qeshm. [Wikipedia](https://en.wikipedia.org/wiki/2026_Iran_war) | **Unverified** beyond Wikipedia |
| 13–18 Nov, 21 Nov | IRGC drone strikes on US radars in Bahrain; drones at Ali Al Salem; strikes on Riffa/Awali. [Wikipedia](https://en.wikipedia.org/wiki/2026_Iran_war) | **Unverified** beyond Wikipedia |
| 14 Dec | IRGC claims a strike on a US drone centre at Ali Al Salem, in retaliation for an alleged US strike on Hengam the night before. [Wikipedia](https://en.wikipedia.org/wiki/2026_Iran_war) | **Unverified** beyond Wikipedia |

**What separated quiet weeks from exchange weeks in 2026:** exchanges followed (a) collapsed or rejected negotiating positions, (b) coercive acts at sea (blockade enforcement, ship seizures or sinkings), (c) Israeli escalation in Lebanon (IRN–ISR), and (d) IAEA board decisions. Quiet stretches (about 8 Apr–4 May, August, about 8 Oct–1 Nov) had active mediation (Pakistan, then Oman/Qatar) or an explicit US political pause. Source: the timelines above.

### False alarms

- **Aug 2024:** Iran vowed revenge for Haniyeh (31 Jul). US officials and airlines acted as if an attack was imminent. Nothing direct came for 2 months, reportedly held back by the Gaza ceasefire talks. [RSIS](https://www.rsis.edu.sg/rsis-publication/rsis/the-calculus-behind-irans-delayed-response-to-israeli-provocation/) · [RFE/RL](https://www.rferl.org/a/iran-delay-israel-attack-hamas/33078726.html) · [Gulf Business](https://gulfbusiness.com/en/2024/industry/list-airlines-suspending-flights-middle-east)
- **Mar–Apr 2025:** the B-2 deployment and the 2-month letter came about 10 weeks before the war. That is a miss at 30 days but a hit at 90 days.
- **Oct 2023–Feb 2024:** heavy proxy attacks on US forces, including the lethal Tower 22 attack, brought no direct US–Iran strike.
- **Jun 2024 and Nov 2024 IAEA censures** and the **Aug–Sep 2025 snapback** period passed without direct strikes. Board weeks alone are not enough.

---

## D. Synthesis

### Top 10 to test first

Ranked by evidence × lead time × backfill to 2015 × build cost.

| # | Indicator | Why first |
|---|---|---|
| 1 | `senior_figure_killed_14d` (with `retaliation_vow_open`) | Present before 4 of the 5 independent pre-2025 episodes (2018, 2020, Apr 2024, Oct 2024; not 2019), with a 4–14 day lead. Cheap to hand-code (~20 events since 2015). It is the clearest causal mechanism. |
| 2 | `us_ordered_departure_14d` | A costly signal; preceded 2019, Jun 2025 and (unverified) Feb 2026. A handful of events since 2015; easy to code. |
| 3 | `us_deadline_days_left` + `agreement_expiry_days_left` | Explain timing in 2025 and 2026 (2-month letter, 10-day deadline, MoU expiry). Known in advance, so no look-ahead. Mostly zero before 2025, so it is a regime feature. |
| 4 | `iaea_board_week` + `iaea_resolution_against_iran` | Calendar dates known in advance. Coincided with Jun 2025, Jun 2026 and Sep 2026; false alarms in 2024 give the test some power. |
| 5 | `talks_breakdown_14d` | The dominant pattern in the 2026 exchanges. Needs careful timestamps to avoid same-day leakage. |
| 6 | `israel_lebanon_escalation` (GDELT ISR→LBN CAMEO 18–20 z) | Iran's two IRN–ISR strikes after the ceasefire era (Oct 2024, Jun 2026) followed Lebanon escalations. Uses the existing GDELT pipeline. |
| 7 | `gdelt_cameo_15_force_posture` and `gdelt_cameo_17_coerce` | Free increments to the existing GDELT parser. CAMEO 17 (seizures, blockades) captures the 2026 maritime trigger. |
| 8 | `gpr_daily_index` | Independent, free, daily since 1985; a news-salience control from the literature. |
| 9 | `us_carriers_centcom` + `carrier_or_bomber_surge_event` | Strong anecdotes but many false alarms. The weekly count is backfillable only from Nov 2017, so start with the hand-coded surge events. |
| 10 | `rial_free_market_return` | The only market series local to Iran, with daily history since 2012. Expected to be mostly coincident, so test it as a P7 and regime signal. |

Deliberately **not** in the top 10:
- **Hormuz transits, war-risk premiums, airspace closures and Israeli polls:** they move with or after the strike, and some lack history.
- **Google Trends:** no approved backfill route.
- **ACLED-based features:** licence.
- **Domestic-politics and calendar features:** no evidence.

### Regime dependence

- **Quiet "shadow war" regime (2015–2023):** direct strikes were rare (2018, 2019, 2020), and every one followed a killing or a coercive US step. Proxy volume and Israeli strikes in Syria were background noise.
- **Open-exchange regime (2024–2025):** triggers (killings, Lebanon escalation) and nuclear diplomacy (IAEA, deadlines) dominate.
- **Active-war or ceasefire regime (2026):** maritime coercion, talks collapsing and agreement expiry dominate. Mediation explains the lulls.

Recommendation: interact the new triggers with the existing regime flag, or fit them only on post-2024 data and accept the wide uncertainty.

### Pitfalls

1. **Few events:** about 10 independent pre-2026 episodes, and the 2026 labels are clustered and serially dependent. Use event-level (not day-level) cross-validation, keep models tiny, and prefer pre-registered signs (the `direction` field) over fitted ones.
2. **Look-ahead:**
   - IAEA board dates are known in advance; resolution content is not.
   - IAEA quarterly reports reach the public through leaks before the board.
   - Wikipedia timelines are written after the fact, so code dates from contemporaneous reporting.
   - Attribution of killings sometimes comes later.
   - GDELT 1.0 daily files post the next morning (an existing as-of rule).
3. **Structural breaks:** the end of the shadow war (Apr 2024), Assad's fall (Dec 2024), the 2026 war and blockade. Features like Syria strikes or proxy counts change meaning across regimes.
4. **Hindsight bias in hand-coding:** soft rubrics must be scored live, month by month, never backfilled. Hard event codings should use a written codebook and a second coder for borderline cases.
5. **Licences:**
   - ACLED (no ML use without a licence).
   - FRED (no caching, already avoided).
   - USNI (store counts only).
   - Polymarket display terms (unverified).
   - OpenSky (research use on application).
6. **Data gaps:** GDELT's June 2025 outage (already treated as unknown); Iranian internet blackouts suppress protest data.

### What I could not verify

- USNI tracker issues before Nov 2017.
- A free historical NOTAM archive (none found).
- The licence of the bonbast GitHub archive.
- Whether the Iran/Israel country GPR series is still updated.
- That a sixth round of talks was due 15 Jun 2025.
- Wikipedia-only 2026 details: 27 Feb embassy departure, Tomahawk count, 8–29 Jul events, Nov–Dec exchanges, and the "US carrier" target in early September.
