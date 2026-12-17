# Defer live deployment · Combined
The simulation supplied 500,000 deliveries. We retained 466,447 observations. The final window covers 98,000 decisions from 14 February through 5 March, including 1,996 unresolved outcomes.

We selected 9,791 inspections and missed 17,783 known stops. There were 5,555 false alerts. Measured cost was 1,815,866 units versus 2,010,446 for constant training risk with ID tie breaks. All slots cost one unit. Unresolved outcomes could add up to 178,225 units to model cost.

Average precision was 0.354 and Brier error was 0.164. Expected downtime missed by 1.45 hours on average versus 1.53 for the training mean. The nominal 90% band covered 88.9% of usable outcomes.

Validation cost changes versus sensors in units (negative is better) were {'Combined': -3970, 'History': -1660, 'Patch': -415, 'Sensors': 0, 'Notes': 95, 'Deep': 3615}. See validation.csv for batch timings. Small differences may be sampling noise. Patch summaries discard spatial detail and yesterday's readings cover only one lag.

Run in shadow mode first. Verify site codes, unresolved labels and daily workload with planners. The same assets can recur across periods. These simulated results cannot establish real plant accuracy or stops prevented.