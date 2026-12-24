# Predicting customer churn for a Gambian mobile operator

Many people in The Gambia carry two or more SIM cards, so when customers are unhappy they rarely cancel. They simply stop using one. This project predicts which prepaid customers are about to go quiet, and works out **which of them are worth making an offer to**.

> **The customer data is synthetic.** It describes a fictional operator and contains no real customer records. The results show that the method works. They say nothing about any real company.

## Main result

![Net gain in dalasi for three ways of choosing who to contact](campaign_result.png)

Contacting the riskiest customers loses money, because many of them spend very little. Contacting customers who are **both risky and valuable** makes a gain with the same number of offers.

This assumes that an offer costs D75, that 1 in 5 leavers accept it, and that they stay for 6 more months.

## Why people switch SIMs: a small survey

I ran an anonymous online survey, and 60 people answered. Of those, 50 had stopped or almost stopped using a SIM.

| Reason (several answers allowed) | People, out of 50 |
|---|---|
| Data or calls too expensive | 20 |
| Poor network or slow internet | 17 |
| Lost SIM or phone | 11 |
| Better offers elsewhere | 8 |
| Travelled | 7 |

I used the answers to design the data. For example, 15 of the 50 left only because of travel or a lost SIM or phone, so part of the churn in the data is sudden and cannot be predicted. Individual answers are not published.

## Models

I tuned each model with 5-fold cross-validation on 80% of the customers, then tested it on the other 20%.

| Model | Cross-validation PR AUC | Test PR AUC | Test ROC AUC |
|---|---|---|---|
| Logistic regression | 0.324 | 0.334 | 0.696 |
| XGBoost | 0.331 | 0.316 | 0.688 |
| Neural network (scikit-learn) | **0.345** | 0.333 | 0.694 |
| Neural network (PyTorch, average of 5) | 0.342* | 0.333 | **0.700** |
| Guessing | 0.139 | about 0.14 | 0.500 |

<sub>* Average score of single networks, not of the 5 combined.</sub>

I don't report accuracy, because a model that says "nobody will leave" would be 86% accurate and find no one.

## What I learned

- **More complex was not clearly better.** The neural networks won in cross-validation, but logistic regression did just as well on the test customers.
- **Random starts matter.** The same network scored between 0.310 and 0.340 depending only on its starting weights, so small differences mean nothing.
- **Correcting class imbalance did not help.** Class weights, undersampling and SMOTE did not improve the ranking, and they inflated the predicted risks so much that the campaign lost money.

## The app

![The app showing a customer's risk of leaving and whether an offer is worth making](app_screenshot.png)

Describe a customer to see their risk of leaving, whether an offer is worth making, and what is behind the risk. The app uses logistic regression, because it did as well as the neural networks on the test customers and is easier to explain.

After the setup steps below, run it on your own computer:

```
.venv\Scripts\python -m pip install -r app/requirements.txt
.venv\Scripts\python -m streamlit run app/app.py
```

## Notebooks

| Notebook | What it does |
|---|---|
| [01_generate_data](01_generate_data.ipynb) | Creates 10,000 synthetic customers based on the survey findings |
| [02_churn_models](02_churn_models.ipynb) | Tunes three models and turns the best one into a dalasi decision |
| [03_neural_network_experiments](03_neural_network_experiments.ipynb) | Tests optimizers, activations, sizes and regularization in PyTorch |
| [04_class_imbalance](04_class_imbalance.ipynb) | Tests whether correcting the imbalance helps |

## Run it yourself

I used Python 3.14 on Windows.

```
git clone https://github.com/Jon997/gambia-telecom-churn.git
cd gambia-telecom-churn
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On Mac or Linux, use `.venv/bin/python` in the last line. Then open the notebooks and run **notebook 1 first**, because it creates the `customers.csv` file that the others need. Notebook 3 takes about 10 minutes.

## Limitations

- The models mostly rediscover patterns that I built into the data.
- The survey is small. Most people who answered are aged 18 to 34 and live in West Coast or Kanifing, so it does not represent the whole country.
- The offer cost, acceptance rate and months kept are assumptions, and the gain depends on them.
- All the models were compared on the same test customers, so the test scores are not from a completely fresh sample.
- A real operator should retrain on its own data, and test the offer on a random group of customers before trusting the savings.

## Next steps

- Put the app online, so that anyone can try it
- Several months of usage history per customer, to spot people fading out earlier

## Author

**Jonas Mendy**, master's student in data analytics. Released under the [MIT License](LICENSE).
