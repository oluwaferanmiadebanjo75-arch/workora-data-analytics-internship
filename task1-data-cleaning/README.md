# Task 1: Data Cleaning & Structural Validation

Workora Data Analytics Internship
Oluwaferanmi Daniel Adebanjo

Cleans a raw export of 4,038 customer records from Zephyrlink Fibre
(a fictional broadband company) into a reliable dataset of 4,000 rows,
one per customer.

## What was fixed
- 30 exact duplicate rows removed
- 8 repeated customer IDs resolved
- 4 date formats standardised to YYYY-MM-DD
- City, state, contract, payment and Yes/No labels standardised
- Text-formatted money values converted to numbers
- Impossible values corrected or flagged (tenure -1 and 999,
  charges 100x too big, 9,999 GB usage placeholders)
- Missing values kept, filled or flagged, each with a reason

## Files
- zephyrlink_customers_raw.csv: original data, untouched
- zephyrlink_customers_clean.csv: cleaned dataset
- Workora_Task1_Cleaning.ipynb: notebook, raw file to clean file
- workora_task1_cleaning.py: same code as a script
- Workora_Task1_Cleaning_Log.pdf: every problem and decision

## Reproduce
pip install pandas numpy
python workora_task1_cleaning.py

Tools: Python, pandas, NumPy
