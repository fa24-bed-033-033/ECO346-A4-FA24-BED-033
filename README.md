# ECO346 Assignment 4 — Food insecurity across Pakistan's districts

**Registration:** FA24-BED-033 · **Language:** Python (geopandas, mapclassify, matplotlib)
**Focus district:** N = 33, k = ((33 − 1) mod 126) + 1 = **33** → 33rd row of `pslm2019_district_codes.csv` = **Attock (201), Punjab**

All files are read directly from `https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/`.
Run from the repository root: `python code/a4_food_insecurity.py` (packages in `requirements.txt`).
The script prints every number below and saves them in `code/results.txt`. Figures are SVG files in `figures/`.

**Definitions used.** A household is food insecure if `fies_raw ≥ 4`. The 617 households with a missing `fies_raw` are left out of every share. Shares are weighted with `hhweight`. "Households" means all rows of the household file for that district (this matches `n_households` in the codes file).
**Projection for all maps:** Asia South Albers Equal Area Conic (ESRI:102028).

---

## Question 1 — District shares and the join

**1.1** The share and household count for all 126 districts are in [`code/q1_district_shares.csv`](code/q1_district_shares.csv). District shares run from 0.7% (Khyber) to 58.8% (Awaran), with a median of 12.3%.

**1.2** Joined on `dist_code`: **126 of 133 map units receive a value.** The 7 units without one are the 5 unsurveyed Balochistan districts (Panjgur, Jhal Magsi, Chagai, Zhob, Musakhel), Azad Jammu and Kashmir, and Gilgit-Baltistan.

**Districts with fewer than 50 households: 7.** They are Sherani (26), Duki (37), Shaheed Sikandar Abad (37), Lasbela (43), Kohlu (44), Awaran (46) and Gwadar (49), all in Balochistan.

---

## Question 2 — Two classifications, two stories

**2.1** Map: [`figures/q2_quantile_vs_fisher_jenks.svg`](figures/q2_quantile_vs_fisher_jenks.svg)

![Q2](figures/q2_quantile_vs_fisher_jenks.svg)

Break values (% food insecure; the lowest class starts at the minimum, 0.66):

| Scheme | Upper bounds of classes 1–5 | Districts per class |
|---|---|---|
| Quantile | 6.37, 9.72, 14.33, 21.06, 58.78 | 26, 25, 25, 25, 25 |
| Fisher–Jenks | 7.49, 14.80, 23.03, 31.97, 58.78 | 34, 44, 31, 12, 5 |

**2.2** *(75 words)* Quantile breaks put about 25 districts in every class, so the darkest class runs from 21% all the way to 59%. A district at 22% gets the same dark red as Awaran at 59%, and much of the country looks severe. Fisher–Jenks breaks follow natural gaps in the data, so only 5 districts above 32% get the darkest colour. For a reader who wants to find severe food insecurity, I would publish the Fisher–Jenks map.

---

## Question 3 — Province against district

**3.1** Weighted provincial shares:

| Province | Food-insecure households |
|---|---|
| Khyber Pakhtunkhwa | 9.0% |
| Punjab (with Islamabad) | 12.7% |
| Sindh | 13.8% |
| Balochistan | 20.9% |

(Pakistan, surveyed areas only: 12.9%)

**3.2** Map (one common scale, the Fisher–Jenks breaks): [`figures/q3_province_vs_district.svg`](figures/q3_province_vs_district.svg)

![Q3](figures/q3_province_vs_district.svg)

**3.3** *(69 words)* The province map gives every district in a province the same colour, so it hides the large gaps inside each province. Punjab looks mild at 12.7%, but Layyah has 41.0% of households food insecure while Gujrat has only 2.0%. Balochistan's 20.9% hides both Awaran at 58.8% and Gwadar at 2.1%. A reader of the province map would never guess that Layyah is one of the worst districts in Pakistan.

---

## Question 4 — Focus district: Attock

**4.1**

| Item | Value |
|---|---|
| Share food insecure | **2.7%** (2.73) |
| Households in file | **209** (207 answered FIES) |
| Class, quantile | **1** of 5 |
| Class, Fisher–Jenks | **1** of 5 |

**4.2** *(72 words)* Yes. Attock has 209 households, far above the 50-household warning level, and its rough 95% range is only 0.4% to 5.1%. Even the top of that range stays below the first break in both schemes, so its class would not change. A reader should be told that this is a survey estimate with a margin of about 2.4 points, and that Attock is much better off than Punjab as a whole (12.7%).

---

## Question 5 — Critique and redesign

**Three weaknesses of the quantile map** (checked against the map-critique points from Chapter 7):

1. **Classification.** Equal-count classes make the top class run from 21.3% to 58.8%. Very different districts get one colour, while districts only a point apart, like 9.7% and 9.8%, are split into different colours.
2. **Sample size and uncertainty are hidden.** 7 districts have fewer than 50 households, and the median 95% range is 11.1 points wide, wider than most classes. Awaran (46 households, range 39% to 78%) is coloured with the same confidence as Lahore (706 households, 10.7% to 16.9%).
3. **Area bias.** Large, thinly populated Balochistan districts take up most of the ink. Crowded districts such as Lahore and the Karachi districts are almost too small to see, so the eye is pulled by land area rather than by people.

**Redesign** (fixes weakness 2, the most serious): a ranked dot plot of all 126 districts with 95% ranges. It shows household counts, marks districts under 50 households, colours dots by province, and adds the national line. [`figures/q5_redesign_ranked_intervals.svg`](figures/q5_redesign_ranked_intervals.svg)

![Q5](figures/q5_redesign_ranked_intervals.svg)

*(130 words)* The redesign shows how sure we can be about each district. Only 27 districts are clearly above the national share of 12.9%, and 35 are clearly below it. For the other 64, the range crosses the national line, so the survey cannot say whether they are better or worse than average. The quantile map hides this by colouring every district as if its value were exact. The chart also shows that Awaran's very high 58.8% comes from just 46 households, with a range from 39% to 78%, while Lahore's estimate is tight. It also ranks districts exactly, with no class breaks. What it gives up is geography. A reader can no longer see where districts are, which ones are neighbours, or the cluster of high values in Balochistan and Sindh.

*How the ranges are computed:* approximate 95% interval = share ± 1.96 × √(p(1−p)/n_eff), where n_eff is the Kish effective sample size from the household weights. This ignores clustering by PSU, so the true ranges are, if anything, wider.

---

*AI assistance: drafted with Claude; all code, numbers and text reviewed by the student.*
