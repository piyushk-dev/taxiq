# How the spending model was evaluated

Written by `scripts/evaluate_spending.py`. Run it again after `scripts/train_models.py` to update this page.

The model forecasts next month's spending without rent, EMIs and SIPs. These repeat at a fixed amount, so the app carries them over.
It learnt from generated Indian households ([scripts/households.py](../scripts/households.py)).
1,200 households were used to train the trees, 300 to set the width of the range, and 500 to test.
The test households were never seen in training.
Each test household gives 12 forecasts, from 1 to 12 months of statement: 6,000 forecasts in all.

The error is the total of the misses divided by the total spent (weighted absolute percentage error). Lower is better.

## 1. Compared with simpler methods

| Method | All forecasts | 3 months of statement or less | Festival months |
| --- | ---: | ---: | ---: |
| Last month | 26.7% | 27.2% | 26.4% |
| Mean of the months | 22.4% | 23.7% | 22.2% |
| Weighted average, newest month counts most | 23.0% | 24.3% | 22.9% |
| Linear regression on the same features | 19.0% | 19.3% | 21.0% |
| Gradient-boosted trees (TaxIQ) | 16.7% | 17.7% | 16.7% |

The linear regression reads the same features as the trees and uses the same loss (median). It was fitted on 40,000 training rows.

Where the trees gain most over the weighted average, by category:

| Category | Share of spending | Weighted average | Trees | Share of the total gain |
| --- | ---: | ---: | ---: | ---: |
| education | 4.4% | 173.3% | 57.6% | 37% |
| insurance | 3.2% | 204.6% | 99.0% | 25% |
| card | 11.1% | 28.4% | 9.4% | 15% |
| health | 4.9% | 90.8% | 67.5% | 8% |
| shopping | 9.4% | 64.0% | 57.3% | 5% |
| people | 5.5% | 88.1% | 78.1% | 4% |
| bills | 7.9% | 14.2% | 11.1% | 2% |
| travel | 4.6% | 58.7% | 54.7% | 1% |
| cash | 6.5% | 45.4% | 42.8% | 1% |
| other | 3.4% | 59.6% | 56.1% | 1% |
| food | 9.2% | 23.6% | 23.0% | 0% |
| groceries | 22.0% | 10.9% | 10.8% | 0% |
| subscriptions | 1.8% | 3.1% | 2.7% | 0% |
| fuel | 5.9% | 13.7% | 13.6% | 0% |

## 2. Ablation: what each group of features adds

The trees were trained again without one group of features. With all features the error is 16.7%.

| Features left out | Error | Change, in points |
| --- | ---: | ---: |
| Month and Diwali weeks | 17.5% | +0.8 |
| Last three months against the average | 16.6% | -0.1 |
| Same month last year | 16.7% | -0.0 |
| How much the category moves | 16.6% | -0.1 |
| Last month's jump in spending and card spending | 17.3% | +0.6 |
| Number of months in the statement | 16.7% | +0.0 |

## 3. Stress test: households that differ from the training households

The trees were trained on the usual households. Here they are tested on 500 new households each, generated with one pattern changed.
This shows what happens if real families do not follow a pattern we built in.

| Test households | Trees | Weighted average | Months inside the 8 in 10 range |
| --- | ---: | ---: | ---: |
| Same patterns as training | 17.1% | 23.1% | 81.5% |
| No Diwali rise | 17.9% | 23.0% | 82.0% |
| Diwali rise twice as big | 17.7% | 23.9% | 81.1% |
| No credit cards | 19.2% | 24.5% | 79.6% |
| Every household has a credit card | 15.4% | 21.7% | 83.2% |
| No school fees | 15.3% | 19.2% | 84.8% |
| No seasons: no Diwali, fees, summer bills or holidays | 15.6% | 19.3% | 84.5% |
| Spending 1.5 times as jumpy | 20.4% | 25.2% | 77.4% |

## 4. Learning curve

| Training households | Error |
| --- | ---: |
| 50 | 17.5% |
| 150 | 17.1% |
| 300 | 16.7% |
| 600 | 16.7% |
| 1,200 | 16.7% |

## What this shows, and what it does not

- The trees beat every simpler method: 16.7% against 23.0% for the weighted average.
- Most of the gain comes from education, insurance, card.
- The stress test shows how the model behaves when a pattern we built in is missing or larger in the test households.
- All of these tests use generated households. They do not show that real families follow these patterns.
  `scripts/check_statement.py` runs the same forecast on real statements.
