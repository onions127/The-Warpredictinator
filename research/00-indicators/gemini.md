# Indicator discovery study: Gemini Deep Research run

Source: Gemini Deep Research, run on [prompt.md](prompt.md) and pasted in by Stav on 2026-12-15. Parts A, C and D are kept below as returned. Part B (48 indicators) is identical to the JSON and is stored only in [gemini.json](gemini.json).

Reviewer note (Claude, 2026-12-15): almost all of Gemini's citations point to homepages (e.g. reuters.com, crisisgroup.org, polymarket.com), not to sources for specific claims. Its "strong" ratings and several episode claims are unverified. See [shortlist.md](shortlist.md) for which claims were checked.

---

## Part A — What the early-warning field already knows

Predicting interstate crises is the hardest corner of quantitative conflict forecasting, specifically the rare, abrupt shift from shadow conflict to direct state-on-state military strikes within a 7- to 90-day horizon. Mainstream automated early-warning systems are built mostly to forecast domestic instability, civil-war escalation or sub-national political violence, usually at the country-month or grid-cell-month level. Adapting them to a daily, two-dyad, rare-event binary outcome means separating the findings that transfer from those that fail under severe class imbalance and structural breaks.

### 1. Established conflict-forecasting systems and empirical findings

**ViEWS / VIEWS (Uppsala University / PRIO):** VIEWS is the current academic gold standard for transparent, operational conflict prediction. It forecasts fatalities from state-based, non-state and one-sided armed conflict at the country-month and PRIO-GRID-month levels (https://viewsforecasting.org/). Its evaluations show that the strongest predictors at 1- to 3-month horizons are spatial and temporal conflict history: autoregressive lags of fatalities, recent low-level clashes, and spillover from neighbouring units (https://journals.sagepub.com/doi/10.1177/0022343319823860). Structural indicators (GDP, infant mortality, regime type) set a baseline risk but do not move fast enough to matter at sub-quarter horizons. Recent versions have tested NLP on news articles (e.g. conflict topic models) to catch short-term escalation before fatalities register, with modest gains over fatality history alone.

**ACLED CAST:** ACLED's Conflict Alert System (CAST) forecasts sub-national political violence up to six months ahead (https://acleddata.com/conflict-alert-system/). Like VIEWS, it relies mainly on autoregressive event counts, seasonal patterns, and spatial clustering of demonstrations, riots and battles. For the IRN–ISR and IRN–USA dyads, ACLED tracks proxy events comprehensively (Houthi maritime strikes, Hezbollah artillery, Iraqi militia drone attacks). That makes it a useful leading indicator of proxy-driven friction, even though the outcome here excludes proxy actions.

**Political Instability Task Force (PITF):** PITF showed that minimal macro-structural models could predict state failure and civil war onset over a 2-year window with over 80% accuracy. Its variables were regime type (anocracies), infant mortality and armed conflict in neighbouring states ([suspicious link removed]). But PITF uses annual panels, so its variables are effectively static at daily or 90-day resolution and useless for forecasting sudden interstate strikes.

**ICEWS / W-ICEWS and GDELT-based forecasting:** ICEWS and GDELT code news reports automatically into the CAMEO event taxonomy (https://www.lockheedmartin.com/en-us/products/integrated-crisis-early-warning-system.html). Event-data models (e.g. Ward et al., Schrodt) show that spikes in verbal conflict (CAMEO 11–14: disapprove, reject, threaten, protest) and military posturing (CAMEO 15: exhibit force posture) routinely precede kinetic onset by days to a few weeks (https://journals.sagepub.com/doi/10.1177/0022002713509052). GDELT suffers from heavy duplication, media-attention bias and false-positive coding (e.g. historical retrospectives coded as current events). Normalising with dyadic z-scores, as the baseline already does, is essential. Adding CAMEO 15 ("exhibit force posture") and CAMEO 16 ("reduce relations") gives more specific signals of interstate mobilisation than the generic CAMEO 18–20 assault codes.

**Crisis Group CrisisWatch:** Crisis Group's monthly CrisisWatch uses domain experts to issue "Deteriorated" alerts and "Conflict Risk" forecasts (https://www.crisisgroup.org/crisiswatch). Evaluations comparing expert trackers with automated models find that experts are better at reading non-kinetic red-line crossings (diplomatic walkouts, enrichment milestones) that machine-coded news treats as noise. Experts also raise many false alarms during tense standoffs and give no calibrated probabilities.

**Interstate crisis escalation (ICB and MID):** Research using the International Crisis Behavior (ICB) project and the Militarized Interstate Disputes (MID) dataset finds that crises most often escalate to war through interactive spirals: territorial or existential stakes, mutual military mobilisation, and failed coercive diplomacy (https://sites.duke.edu/icbdata/). Fearon's audience-cost theory and Schelling's work on costly signalling hold that leaders' public threats predict more when backed by irreversible, expensive physical moves, such as deploying carrier strike groups, evacuating embassies, or explicit retaliation vows after high-profile losses ([suspicious link removed]).

**Good Judgment Project and market signals:** In geopolitical forecasting tournaments (IARPA ACE / Good Judgment Project), top superforecasters beat statistical baselines on complex, rare interstate questions. They anchor on base rates, break problems into causal paths (capability × intent × trigger), and update strongly on costly logistics (US tanker deployments, airspace closures) rather than on inflammatory rhetoric (https://journals.sagepub.com/doi/10.1177/1745691615577794). Financial signals (Brent futures, implied volatility (OVX), and prediction markets such as Polymarket, Kalshi and Metaculus) quickly aggregate scattered OSINT and rumours. Global demand noise (OPEC+ quotas, Chinese demand) muddies them. Even so, specific cross-asset divergences give clean price discovery about acute Middle East conflict risk: sharp jumps in the Brent–WTI spread, OVX and Gulf war-risk insurance premiums at the same time as falling Israeli TA-35 prices.

### 2. Dyad-specific analysis: Iran, Israel and the United States

The strategic logic of both dyads broke structurally in 2024, so pre-2024 base rates alone are obsolete.

* **End of the "shadow war" and Iran's retaliation doctrine:** Before April 2024, Iran followed "strategic patience" (sabr-e rahbordi). It outsourced retaliation against Israel and the United States to its "Axis of Resistance" proxies (Hezbollah, Houthis, Iraqi militias) and avoided overt strikes from Iranian soil. Israel's strike on the Iranian consular annex in Damascus on 1 April 2024 broke that equilibrium. Tehran then declared a "new equation" (mo'adeleh-ye jadid): any direct Israeli attack on Iranian sovereign assets or senior commanders would bring direct retaliation from Iranian territory (https://www.chathamhouse.org/2024/04/irans-attack-israel-shows-new-era-direct-confrontation).
* **Israeli strike decision-making:** Israeli doctrine rests on the Begin Doctrine (stopping regional adversaries from getting nuclear weapons). It depends on perceived windows of opportunity, degraded Iranian air defences, and alignment with US political and military backing (https://www.inss.org.il/). After Hezbollah's leadership and rocket arsenal were badly degraded in late 2024, Israel moved from containment to directly degrading Iran's nuclear and missile infrastructure. That shift led to the June 2025 Twelve-Day War and the wider joint US–Israeli campaign in early 2026.
* **US force-posture signalling:** The US Department of Defense relies on overt, highly visible deployments as its main tools of deterrence and compellence: carrier strike groups (CVNs), amphibious ready groups (ARGs), B-52/B-2 bombers to Diego Garcia or CENTCOM bases, and THAAD/Patriot batteries. For IRN–USA, massing these assets signals two things at once. It shows acute US threat perception (reacting to intelligence of an imminent Iranian strike), and it puts in place the logistics a major US offensive needs.

### 3. Transferability to a daily, two-dyad, rare-event problem

**What transfers:**

* **Autoregressive escalation and reciprocity:** Once an exchange starts (as in the June 2025 war and the recurring 2026 post-ceasefire cycles), recent strikes are the strongest predictor of further strikes within 7–30 days.
* **Costly military signals:** Physical deployments (carriers, tankers, air-defence batteries, NOTAMs, embassy drawdowns) transfer very well. They are hard to bluff and come days to weeks before strikes.
* **Proxy catalyst triggers:** In this theatre, lethal proxy attacks or high-profile Israeli strikes on senior IRGC commanders are sharp, measurable triggers that sharply raise 7- to 30-day direct strike probabilities.

**What does not transfer:**

* **Annual structural indicators:** GDP growth, polity scores and demographics do not vary daily and cannot separate quiet weeks from crisis weeks.
* **Raw news volume or sentiment:** Relying only on raw GDELT counts or media tone produces cascades of false positives during diplomatic stalemates or non-kinetic crises (e.g. domestic protests or routine IAEA board meetings).
* **Static pre-2024 base rates:** A model trained on pre-2024 probabilities without regime switching or post-2024 interaction terms will consistently underpredict escalation in the 2024–2026 era of direct confrontation.

---

## Part B — Candidate indicators

See [gemini.json](gemini.json): 48 indicators across all 10 categories.

---

## Part C — Case studies and false alarms

The episodes show a clear split in lead times. Logistical and posture indicators and catalyst killings often come 3–21 days before strikes. Airspace closures and financial panic peak within 0–72 hours.

1. **2018-05-10 (IRN–ISR: Quds Force rockets on the Golan; Israeli Operation House of Cards in Syria)**
   * 1–8 weeks before: Israeli airstrikes escalated on Iran's T-4 airbase in Syria (9 April 2018, killing 7 IRGC personnel), followed by explicit IRGC threats of retaliation (https://www.reuters.com/). On 8 May, President Trump announced US withdrawal from the JCPOA, sharply raising regional risk.
   * Coincident: The IDF opened Golan bomb shelters and issued emergency Home Front alerts on 8–9 May. Rockets hit on 10 May, followed at once by large Israeli strikes on ~50 Iranian targets in Syria.
   * Did not move: Oil volatility (OVX) and US naval posture in the Gulf stayed muted, since the clash stayed in Syria.
2. **2019-06-20 (IRN–USA: IRGC shoots down a US RQ-4 Global Hawk over Hormuz)**
   * 1–8 weeks before: On 5 May 2019 the US sent the USS Abraham Lincoln CSG and a B-52 task force to CENTCOM, citing "troubling and escalatory indications" (https://www.defense.gov/). On 12 May and 13 June, six commercial tankers were hit by limpet mines near Fujairah and in the Gulf of Oman, pushing Gulf war-risk insurance and TD3C tanker rates sharply higher.
   * Coincident: OVX and Brent spiked on 20 June on news of the shoot-down and Trump's aborted retaliatory strike.
   * Did not move: Israeli markets (TA-35, USD/ILS) and IDF readiness.
3. **2020-01-08 (IRN–USA: Iranian ballistic missiles on Al Asad and Erbil)**
   * 1–8 weeks before: Kata'ib Hezbollah rocket attacks in Iraq escalated, ending in a 27 Dec 2019 attack that killed a US contractor. US strikes on KH (29 Dec) led to the storming of the US Embassy in Baghdad on 31 Dec. On 3 Jan 2020 the US killed Quds Force commander Qasem Soleimani. Khamenei immediately vowed "harsh revenge" (enteqam-e sakht), an unmistakable rhetorical trigger, while US embassies raised security (https://english.khamenei.ir/).
   * Coincident: Airspace NOTAMs, an oil spike and flight diversions came hours before the 8 Jan salvo.
   * Did not move: US nuclear-diplomacy indicators (already dormant after 2018).
4. **2024-01-28 (IRN–USA: Tower 22 drone attack, proxy-major)**
   * 1–8 weeks before: Over 150 militia attacks on US bases in Iraq and Syria between Oct 2023 and Jan 2024 drove a steep rise in ACLED militia-attack counts. US forces made limited retaliatory strikes in Iraq and Syria.
   * Coincident: The deaths of 3 US soldiers at Tower 22 in Jordan pushed US rhetoric to its peak and led to major US strikes on IRGC-linked targets in Iraq and Syria on 2 Feb.
   * Did not move: Direct IRN–USA sovereign indicators (Hormuz transits, Iranian airspace) did not close; the proxy boundary held.
5. **2024-04-13/14 and 2024-04-19 (IRN–ISR: True Promise I and the Israeli strike near Isfahan)**
   * 1–8 weeks before: On 1 April 2024 Israel bombed the Iranian consular annex in Damascus, killing Brig. Gen. Mohammad Reza Zahedi. Within 48 hours Khamenei explicitly promised direct punishment. Between 5 and 12 April, US intelligence warnings leaked to the press, Lufthansa suspended Tehran flights (10 April), and US destroyers repositioned in the Eastern Mediterranean (https://news.usni.org/).
   * Coincident: Jordan, Iraq, Israel and Iran closed civilian airspace by emergency NOTAMs hours before the ~300-munition launch on 13 April. Google Trends in Tel Aviv and Tehran spiked massively.
   * Did not move: Oil (Brent/OVX) reacted modestly and faded once the interception rate was clear.
6. **2024-10-01 and 2024-10-26 (IRN–ISR: True Promise II and "Days of Repentance")**
   * 1–8 weeks before: Israel escalated sharply in Lebanon in mid-September (pager attacks; Hassan Nasrallah killed 27 Sep). The US sent more troops and adjusted embassies; airlines halted TLV flights. Before Israel's 26 Oct strike, the US deployed a THAAD battery to Israel (announced 13 Oct), a clear and costly posture signal (https://www.defense.gov/).
   * Coincident: Emergency NOTAMs and leaked US warnings came hours before True Promise II on 1 Oct. Brent and OVX spiked on 1–3 Oct on fears of Israeli strikes on Kharg Island oil terminals.
   * Did not move: The rial steadied somewhat after 26 Oct, once it was clear Israel had avoided oil and nuclear targets.
7. **2025-06-13 to 06-24 (Twelve-Day War: IRN–ISR, US strikes on Fordow/Natanz/Isfahan, Al Udeid)**
   * 1–8 weeks before: IAEA quarterly reports in May 2025 documented alarming growth in the 60% stockpile, leading to the IAEA Board censure on 12 June. US–Iran talks in Oman stalled in May 2025. On 11–12 June the State Department ordered non-emergency staff out of Baghdad and authorised departures in Bahrain and Kuwait, while USAF tankers and B-2 bombers surged into CENTCOM and Diego Garcia (https://www.reuters.com/).
   * Coincident: Mass NOTAM closures across the Levant and the Gulf, an OVX explosion (a >25% one-day jump) and Polymarket saturation came on 13 June (Israel's opening strike) and 22 June (the US B-2 strike).
   * Did not move: Hezbollah retaliation was very muted compared with 2024, given its degradation in late 2024.
8. **2026-02-28 to 04-07 (2026 war: Israel and the US vs Iran until the 7 April ceasefire)**
   * 1–8 weeks before: Post-2025 diplomatic frameworks broke down. The US massed carriers and ARGs again in the Arabian Sea (tracked by USNI in Jan–Feb 2026), USAF heavy airlift surged, and US and Israeli cabinets issued explicit warnings. The free-market rial hit new lows in February 2026.
   * Coincident: Total regional airspace closures, Gulf AIS tanker rerouting and drops in IMF PortWatch, and a sharp widening of the Brent–WTI spread.
   * Did not move: Traditional UNSC preventive diplomacy was bypassed entirely.
9. **2026 post-ceasefire IRN–USA and IRN–ISR exchanges (19 Apr to 14 Dec)**
   * Across the flare-ups (19 Apr Hormuz drones; 4/7 May US strikes on Bandar Abbas and Qeshm; 3/6 Jun Bahrain; 7–8 Jun Ramat David; 8–24 Jul MoU collapse; 30 Aug–5 Sep; 2–9 Nov; 14 Dec), structural indicators (nuclear stockpiles, US elections) were static. Four fast-moving signals reliably separated exchange weeks from quiet weeks:
     1. Diplomatic breakdowns: the 8–24 Jul MoU collapse immediately preceded a multi-week return to strikes.
     2. Hormuz AIS transits and war-risk rates: drops in commercial shipping (IMF PortWatch) and marine NOTAMs consistently flagged naval exchanges in May and November 2026.
     3. Rhetoric and ceasefire integrity: explicit accusations of ceasefire breach by CENTCOM or IRGC Navy commanders came 24–72 hours before strikes.
     4. GDELT CAMEO 15 and Telegram volume: high-frequency posturing chatter spiked before the 7–8 Jun IRN–ISR exchange and the autumn skirmishes.

### Notable false alarms (spikes with no direct strike within 30 days)

* **August 2024 (after the Haniyeh and Shukr killings):** Israel killed Hamas leader Ismail Haniyeh in Tehran (31 Jul) and Hezbollah commander Fuad Shukr in Beirut (30 Jul). Khamenei vowed revenge, airlines suspended flights, the US deployed a second CSG and a guided-missile submarine, and Polymarket and OVX priced a >60% chance of an August strike. No direct strike came within 30 days. Iran waited until 1 October (True Promise II), held back by strong US deterrent posture and the Gaza ceasefire talks.
* **Spring 2025 ("two months" letter ultimatum):** Trump's March 2025 letter set a two-month deadline for a nuclear deal. It spiked GDELT rhetoric, Google Trends and rial volatility, but led to indirect talks in Oman rather than strikes in April or May. The strikes waited until 13 June, after talks collapsed.
* **2026 post-ceasefire lulls (e.g. late April, mid-October 2026):** Intermittent Iranian naval drills and verbal threats spiked Telegram OSINT channels and GDELT CAMEO 13/15 scores without ending the quiet, until clear ceasefire violations or diplomatic walkouts occurred.

---

## Part D — Synthesis and implementation roadmap

### 1. Top 15 indicators to test first

Ranked by evidence strength × lead time × free data back to 2015 × ease of implementation.

1. `senior_irgc_proxy_commander_killing`: the most precise trigger for direct Iranian retaliation (3–14 day lead).
2. `gdelt_cameo_15_force_posture`: a direct upgrade to the existing GDELT pipeline; no new infrastructure, backfills to 2015.
3. `oil_ovx_implied_volatility`: the cleanest market tail-risk gauge; free daily API (`^OVX`) back to 2015.
4. `usni_carriers_centcom`: a costly, high-signal US posture indicator; weekly back to 2015.
5. `us_thaad_patriot_deployments`: very specific to imminent high-intensity missile exchanges.
6. `embassy_drawdowns_evacuations`: the strongest non-military proxy for US intelligence (2–10 day lead).
7. `israeli_shekel_ta35_divergence`: captures Israeli market pricing of local war risk; free daily `yfinance` back to 2015.
8. `khamenei_irgc_operational_vow`: separates Iranian operational directives from routine threats.
9. `israeli_pm_dm_operational_signaling`: captures Israeli cabinet commitment before offensive operations.
10. `iran_rial_free_market_rate`: quickly reflects Iranian domestic and elite capital flight before strikes.
11. `us_bomber_deployments_diego_garcia`: a key prerequisite for US deep strikes on nuclear infrastructure.
12. `us_election_proximity_war_powers`: a strong negative moderator on US/Israeli offensive timing; a trivial deterministic feature.
13. `iaea_60_90_uranium_stockpile`: an essential slow-moving baseline for preventive-strike vulnerability.
14. `brent_wti_spread`: isolates Gulf maritime supply risk from global oil demand.
15. `google_trends_war_iran_multilingual`: captures local civilian panic across the US, Israel and Iran days before strikes.

### 2. Regime dependence: quiet periods vs active war

* **Quiet or pre-escalation regimes** (e.g. 2018–2023, early 2025, Jan 2026): slow structural and posture variables dominate. Nuclear milestones (`iaea_60_90_uranium_stockpile`), carrier and bomber deployments (`usni_carriers_centcom`, `us_bomber_deployments_diego_garcia`), embassy evacuations and catalyst killings (`senior_irgc_proxy_commander_killing`) give 1- to 8-week lead times before fighting starts.
* **Active-war and post-ceasefire regimes** (e.g. June 2025, Apr–Dec 2026): slow variables saturate (carriers already deployed, embassies already evacuated, stockpiles fixed). Forecasting then depends almost entirely on fast operational and diplomatic triggers: ceasefire integrity (`ceasefire_expiry_violation_status`), Hormuz shipping flows (`hormuz_ais_tanker_transits`), airline and NOTAM disruption, and the decay of recent strike events.

### 3. Methodological pitfalls

1. **Look-ahead bias in periodic reports:** IAEA quarterly reports cover enrichment up to an internal cutoff date (e.g. 17 May) but reach member states and the press 10–14 days later. Index these features by public release date, never by cutoff date. Likewise, GDELT backfill queries should filter on `DATEADDED` rather than `SQLDATE` where precision matters.
2. **Overfitting on a small sample (~10 independent episodes):** With roughly 10 distinct escalation clusters in an 11-year daily panel (~4,000 days), adding 40+ features to an unregularised or tree-based model will badly overfit. Use strong L2 (ridge) or elastic-net regularisation, group correlated variables into composite indices (e.g. a single "military posture score" and "market stress score"), and evaluate only with expanding-window walk-forward cross-validation.
3. **The 2024 structural break:** The April 2024 shift from proxy shadow war to direct strikes changed the baseline hazard rate. Models trained evenly on 2015–2026 without a post-2024 regime dummy or recency weighting will badly underestimate 2024–2026 strike probabilities.
4. **Data that only exists after 2023:** High-signal modern feeds such as Polymarket (`prediction_markets_strike_prob`), IMF PortWatch (`hormuz_ais_tanker_transits`) and Telegram OSINT have no history back to 2015. Do not fill them with zeros before they start in a 2015–2026 backtest. Use them in a separate live-era ensemble trained on post-2023 data, or as calibration benchmarks outside the model.
