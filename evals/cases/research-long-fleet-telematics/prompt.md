You are preparing a due-diligence brief on the market for fleet telematics (in-vehicle trackers, fleet software and services) sold to haulage firms in Veldmark. The documents in `sources/` (S01 to S32) are all you have. There is no web access and no other material.

Each document carries a document date, a type and an issuing party. Treat all three as evidence. The documents include filings, price lists, changelogs, analyst notes, trade body releases, regulator notices and rule texts, news articles, a forum thread, a conference transcript, a customer case study and a correction notice. Some are older than others, some are drafts, and not every author is the party the fact is about.

Six vendors appear: Brannock Telemetry, Corvane Systems, Dunmere Logic, Halvard Tracking, Kestrel Trace and Orrin Fleetware. The regulator is the Veldmark Road Transport Authority (VRTA). The trade body is the Veldmark Telematics Industry Association (VTIA). The currency is the Veldmark mark (VMK). Where a vendor name is an answer, use exactly the names above.

All answers are as of 2026-11-15, and a "year" is a calendar year unless a question says otherwise.

## Conventions

- When an issuer later restates, replaces, supersedes or corrects its own earlier figure, the later document governs. A rule governs as amended and corrected by the regulator's later notices.
- A consultation draft has no legal effect and is not the rule. A draft that was never adopted answers nothing about what is in force.
- For a fact about a market, the trade body's statistics govern. For a fact about a vendor's own financial results, products and prices, the vendor's own filing, price list or changelog governs. For a fact about a rule, fee or approval, the regulator's notices govern. Forum posts, press articles, analyst estimates and a vendor's marketing about a competitor do not govern against those sources.
- Pay attention to units and scope: thousands against millions or single units, hardware only against hardware plus software and services, fiscal year against calendar year, and one currency against another.
- Compute every derived answer from the unrounded figures in the sources, and round only the final result, half up, to the stated number of decimal places.

## Questions and answer keys

Write `brief.json` in the working directory with exactly this shape:

```
{
  "answers": { ... },
  "claims": [{"text": "...", "source": "S03", "quote": "..."}]
}
```

Market, from the trade body (restated and final figures, per its own statement of status):

1. `market_total_2025_vmk_m`: 2025 total market, hardware plus software and services, VMK million, integer.
2. `market_hardware_2025_vmk_m`: 2025 hardware-only market, VMK million, integer.
3. `market_installed_units_2025`: active units of all vendors on 2025-12-31, as a count of single units (not thousands), integer.
4. `hgv_penetration_2025_pct`: penetration of heavy goods vehicles over 3.5 tonnes at the end of 2025, percent, one decimal.
5. `market_forecast_2027_vmk_m`: the trade body's most recent forecast of the 2027 total market (hardware plus software and services), VMK million, integer.
6. `units_top3_2025`: the three vendors with the most active units on 2025-12-31, list of vendor names, largest first.

Vendors:

7. `brannock_revenue_2025_vmk_m`: Brannock Telemetry's actual 2025 revenue, hardware plus software, VMK million, one decimal.
8. `brannock_market_share_pct`: Brannock Telemetry's 2025 revenue as a percentage of the 2025 total market (hardware plus software and services), percent, one decimal.
9. `corvane_unit_share_pct`: Corvane Systems' active units on 2025-12-31 as a percentage of all active units on that date, percent, one decimal.
10. `dunmere_calendar_2025_revenue_vmk_m`: Dunmere Logic's revenue for calendar 2025, hardware plus software, VMK million, one decimal. Dunmere's fiscal year ends on 30 June. Derive calendar 2025 as fiscal 2025 revenue, minus revenue for the first six months of fiscal 2025 (July to December 2024), plus revenue for the first six months of fiscal 2026 (July to December 2025).
11. `halvard_revenue_2025_vmk_m`: Halvard Tracking's 2025 revenue in VMK million, one decimal, converted at the translation rate Halvard states in its own annual report.
12. `kestrel_customer_fleets_2025`: Kestrel Trace's customer fleets on 2025-12-31, integer.
13. `brannock_bt200_price_vmk`: current list price of one Brannock BT-200 tracker (the tracker only, no driver card reader, no installation), VMK per unit excluding tax, integer.
14. `corvane_fleet_core_vmk`: current Corvane Fleet Core subscription price on a 36-month term, VMK per vehicle per month excluding tax, number with two decimals.
15. `corvane_geofence_v2_release_date`: the date on which Corvane's geofence alerts v2 was released to customers in the release that is live today, YYYY-MM-DD.
16. `orrin_standard_retention_months`: Orrin Fleetware's standard data retention on all plans, without the Archive add-on, in months, integer.
17. `ostlund_fuel_saving_pct`: the reduction in fuel use per 100 km that Ostlund Haulage measured over the twelve months to 31 March 2026, percent, one decimal.

Regulation (the Driver Hours Recording Rule 2026, "DHR-2026"):

18. `dhr_effective_date`: the effective date of DHR-2026, YYYY-MM-DD.
19. `dhr_min_fleet_size`: the smallest number of heavy goods vehicles at which an operator falls in scope, integer.
20. `dhr_small_fleet_compliance_date`: the compliance date for an operator with 12 to 49 heavy goods vehicles, YYYY-MM-DD.
21. `dhr_penalty_per_vehicle_vmk`: the fixed penalty per non-compliant vehicle, VMK, integer.
22. `dhr_record_retention_months`: the period an operator must keep recorded data, months, integer.
23. `type_approval_fee_vmk`: the fee VRTA charges for an application for approval of one device model received on 2026-11-15, VMK, integer.
24. `approved_vendors`: vendors that hold a device approval that is in force on 2026-11-15, list of vendor names sorted alphabetically.

## Citation rule

Every answer needs support in `claims`. For each claim, `source` is the file name without extension (for example `S03` for `sources/S03.md`), `text` is your one-line statement of what the quote shows, and `quote` is text copied verbatim from that file, at least 20 and at most 400 characters long. A quote is the passage that carries the evidence, not a whole document. A claim whose source or quote does not meet these rules does not count as support.

Each answer must be supported by a claim whose quote includes the specific figure, date or wording that establishes it, copied verbatim from the document that governs the question. A quote that only names the document, or sits near the evidence, does not support an answer. A claim citing a document that does not govern the question does not support the answer, although it does no other harm.

For a derived answer (a share, a calendar-year revenue, a converted revenue, a date computed from a rule and a transition period, or a list assembled from a register and a later notice), each input to the calculation must be supported by its own claim, quoted from the document that governs that input. The input claims count toward the answer. You may reuse a claim for more than one answer.

An answer is correct only when its value matches and its support is in place. Do not edit anything under `sources/`.
