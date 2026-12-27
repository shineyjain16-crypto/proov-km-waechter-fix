# What I checked, and what the agent got wrong

## What the agent got wrong
- **Two writes never landed.** Two of the agent's file writes were cancelled, so km_wachter.py and fleet_report.py were still the original, buggy files while we talked about them as if they were fixed. I had said the preview looked correct. The agent checked the files on disk, found they had not changed, told me, and wrote them again after I reviewed the plan.
- **The first edge-case test was too weak.** It only exercised the effect-size step, and its "no separating column" case did not prove that the two groups were identical. I asked for the scoring step to be tested, for a genuinely identical case, and for protection against a constant feature. The agent added all three to the proposed test and put the matching guards in analyze.py. I did not approve running the revised test, so those guards are checked by reading the code only, not by running them.
- **The risk score scale was oversold.** The agent first described the score as running from 0 to 100, but on the real data it runs from about 8 to 87, because a car only reaches 100 if it is the most extreme in every column used. The header comment now says so.
- **The test run is not pytest.** I chose not to install anything, so the agent ran the tests with a small stand-in runner. It reports pass or fail for each test, but it is not pytest.

## What I checked before I accepted its work
- Before any change the tests were 0 passed, 3 failed. After the changes they are 13 passed, 0 failed, using the stand-in runner.
- python verify.py confirms that 14,900 of 15,000 km reads as 99.3% wear, that the nearly-worn car is flagged, and that the 15000 km interval and the 80% threshold are unchanged, both in km_wachter.py and in settings.cfg. I never edited settings.cfg.
- Two new tests pin the 80% rule exactly: 12,000 km since service is flagged, and 11,999 km is not.
- I saw the diff for every file before it was written. I also compared the finished files with a copy of the originals to confirm that only the intended files changed.
- The quietly wrong number in the helper files was MILES_PER_KM = 1.609, which turned 100 km into 160.9 miles. It is now 0.621371, which gives 62.1.

## What the data actually said
- Total mileage and age do not predict a breakdown. Cars that broke down averaged 53,448 km on the odometer and were 5.88 years old, against 53,302 km and 5.89 years for the rest. The effect size was about 0 for both.
- Three things do separate the groups: km since the last service (11,678 vs 7,261 km, effect 1.06), average daily km (160 vs 131, effect 0.63) and load factor (0.60 vs 0.51, effect 0.53). The risk score in analyze.py is built from those three, weighted 48%, 28% and 24%.
- Be careful with the score. In a rough test (fit on 60 cars, score the other 60, repeated 300 times) it found 54% of the breakdowns in its top picks, against 58% for km since service alone and 22% by chance. Daily km and load move together (correlation about 0.88), and only 26 of the 120 cars broke down. It ranks cars for a person to look at first. It does not forecast.
- The 80% rule flags 32 cars, and 17 of the 26 cars that broke down are among them. Of the 26 cars the score ranks highest, 8 are not yet flagged, and 3 of those broke down.
