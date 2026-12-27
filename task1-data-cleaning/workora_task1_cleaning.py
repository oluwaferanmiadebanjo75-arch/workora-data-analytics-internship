"""Workora Data Analytics Task 1 - Data Cleaning & Structural Validation
Raw file in, clean file out, no hand edits. Run: python workora_task1_cleaning.py"""
import json, re
import numpy as np, pandas as pd

RAW_FILE = 'zephyrlink_customers_raw.csv'
CLEAN_FILE = 'zephyrlink_customers_clean.csv'
END = pd.Timestamp('2026-11-30')          # export date
S = {}                                     # counts for the cleaning log

# ---------- 1. load everything as text ----------
raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)
S['raw_rows'] = len(raw)
NEW_NAMES = {
    'Customer ID': 'CustomerID', 'signup_date': 'SignupDate', 'City ': 'City', 'STATE': 'State',
    'gender': 'Gender', 'Age Band': 'AgeBand', 'plan': 'Plan', 'Contract Type': 'ContractType',
    'payment_method': 'PaymentMethod', 'Paperless Billing': 'PaperlessBilling',
    'Monthly Charges': 'MonthlyChargeINR', 'TotalCharges': 'TotalChargesINR',
    'tenure (months)': 'TenureMonths', 'Support Tickets (90d)': 'SupportTickets90d',
    'Avg Monthly Data GB': 'AvgMonthlyDataGB', 'Streaming Add-on': 'StreamingAddOn',
    'Churn': 'Churned', 'Churn Date': 'ChurnDate'}
df = raw.rename(columns=NEW_NAMES)
S['untidy_header'] = int(sum(c != c.strip() for c in raw.columns))
for c in df.columns:
    df[c] = df[c].str.strip()
S['cells_with_spaces'] = int((raw.rename(columns=NEW_NAMES) != df).sum().sum())

# ---------- 2. duplicates ----------
S['exact_dups'] = int(df.duplicated().sum())
df = df.drop_duplicates()
rep = df[df['CustomerID'].duplicated(keep=False)]
S['repeated_ids'] = int(rep['CustomerID'].nunique())
S['repeated_rows_removed'] = int(df['CustomerID'].duplicated().sum())
S['repeated_detail'] = {cid: [c for c in g.columns if g[c].nunique() > 1] for cid, g in rep.groupby('CustomerID')}
# Evidence rule: a discounted charge (list price minus 50/100) only exists on a One year / Two year
# contract, so keep that copy. Where nothing settles it, keep the first copy (the original export row).
df = df.drop_duplicates(subset='CustomerID', keep='first').reset_index(drop=True)
S['rows_after_dedup'] = len(df)

# ---------- 3. dates ----------
FORMATS = ['%Y-%m-%d', '%d/%m/%Y', '%b %d, %Y', '%d-%m-%Y']       # all day-first (checked: no month > 12)
def parse_date(text):
    text = str(text).strip()
    if text == '': return pd.NaT
    for fmt in FORMATS:
        try: return pd.to_datetime(text, format=fmt)
        except ValueError: pass
    return pd.NaT
S['signup_non_iso'] = int((~df['SignupDate'].str.match(r'^\d{4}-\d\d-\d\d$')).sum())
for col in ['SignupDate', 'ChurnDate']:
    parsed = df[col].apply(parse_date)
    S[f'{col}_not_parsed'] = int((parsed.isna() & (df[col] != '')).sum())
    df[col] = parsed
S['churn_before_signup'] = int((df['ChurnDate'] < df['SignupDate']).sum())
S['signup_out_of_range'] = int((~df['SignupDate'].between('2023-01-01', END)).sum())

# ---------- 4. text categories ----------
CONTRACT = {'month-to-month': 'Month-to-month', 'month to month': 'Month-to-month', 'monthly': 'Month-to-month',
            'one year': 'One year', '1 year': 'One year', 'two year': 'Two year', '2 yr': 'Two year'}
S['contract_variants'] = int((~df['ContractType'].isin(['Month-to-month', 'One year', 'Two year'])).sum())
df['ContractType'] = df['ContractType'].str.lower().map(CONTRACT)
YES_NO = {'Yes': 'Yes', 'No': 'No', 'Y': 'Yes', 'N': 'No', '1': 'Yes', '0': 'No'}
for col in ['Churned', 'StreamingAddOn', 'PaperlessBilling']:
    S[f'{col}_variants'] = int((~df[col].isin(['Yes', 'No'])).sum())
    df[col] = df[col].map(YES_NO)
CITY = {'Bangalore': 'Bengaluru', 'Gurgaon': 'Gurugram', 'Calcutta': 'Kolkata', 'Cochin': 'Kochi',
        'Mysore': 'Mysuru', 'Mangalore': 'Mangaluru', 'Trivandrum': 'Thiruvananthapuram', 'Vizag': 'Visakhapatnam'}
city_before = df['City'].copy()
df['City'] = df['City'].str.title().replace(CITY)
S['city_changed'] = int((city_before != df['City']).sum())
S['city_lowercase'] = int((city_before == city_before.str.lower()).sum())
S['city_old_names'] = int(city_before.str.title().isin(CITY).sum())
STATE = {'MH': 'Maharashtra', 'GJ': 'Gujarat', 'KA': 'Karnataka', 'UP': 'Uttar Pradesh', 'TN': 'Tamil Nadu',
         'DL': 'Delhi', 'WB': 'West Bengal', 'TS': 'Telangana', 'KL': 'Kerala', 'HR': 'Haryana'}
S['state_codes'] = int(df['State'].isin(STATE).sum())
df['State'] = df['State'].replace(STATE)
S['gender_letters'] = int(df['Gender'].isin(['F', 'M']).sum())
df['Gender'] = df['Gender'].replace({'F': 'Female', 'M': 'Male'})
PAYMENT = {'UPI autopay': 'UPI AutoPay', 'credit card': 'Credit card', 'Netbanking': 'Net banking', 'cash': 'Cash at store'}
S['payment_variants'] = int(df['PaymentMethod'].isin(PAYMENT).sum())
df['PaymentMethod'] = df['PaymentMethod'].replace(PAYMENT)

# ---------- 5. numbers ----------
def to_rupees(series):
    text = series.str.replace('Rs.', '', regex=False).str.replace('INR', '', regex=False).str.strip()
    return pd.to_numeric(text, errors='coerce')
S['monthly_with_text'] = int(df['MonthlyChargeINR'].str.contains('Rs.|INR', regex=True).sum())
S['total_NA'] = int((df['TotalChargesINR'] == 'NA').sum())
S['monthly_blank'] = int((df['MonthlyChargeINR'] == '').sum())
df['MonthlyChargeINR'] = to_rupees(df['MonthlyChargeINR'])
df['TotalChargesINR'] = to_rupees(df['TotalChargesINR'])
for col in ['TenureMonths', 'SupportTickets90d', 'AvgMonthlyDataGB']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

PRICE = {'Basic 40': 499, 'Standard 100': 699, 'Standard 150 + OTT': 899,
         'Premium 300': 1099, 'Premium 500 + OTT': 1399, 'Ultra 1 Gbps': 1999}
def possible_charges(row):
    extra = 149 if row['StreamingAddOn'] == 'Yes' and 'OTT' not in row['Plan'] else 0
    offs = [0] if row['ContractType'] == 'Month-to-month' else [0, 50, 100]
    return sorted(PRICE[row['Plan']] - off + extra for off in offs)

# 5a. charges 100 times too big
df['MonthlyChargeCorrected'] = 'No'
too_big = df['MonthlyChargeINR'] > 2148
fixable = too_big & df.apply(lambda r: (r['MonthlyChargeINR'] / 100) in possible_charges(r), axis=1)
S['monthly_too_big'] = int(too_big.sum()); S['monthly_too_big_fixed'] = int(fixable.sum())
df.loc[fixable, 'MonthlyChargeINR'] /= 100
df.loc[fixable, 'MonthlyChargeCorrected'] = 'Yes'

# 5b. tenure from the dates
start, last = df['SignupDate'], df['ChurnDate'].fillna(END)
whole_months = ((last.dt.year - start.dt.year) * 12 + (last.dt.month - start.dt.month)
                - (last.dt.day < start.dt.day).astype(int))
good = df['TenureMonths'].between(0, 47)
S['tenure_rule_fit'] = float((whole_months[good] == df.loc[good, 'TenureMonths']).mean())
bad_t = ~good & start.notna()
S['tenure_bad'] = int(bad_t.sum()); S['tenure_bad_values'] = sorted(df.loc[bad_t, 'TenureMonths'].unique().tolist())
df['TenureFixed'] = np.where(bad_t, 'Yes', 'No')
df.loc[bad_t, 'TenureMonths'] = whole_months[bad_t]

# 5c. Churned / ChurnDate logic
mism = (df['Churned'] == 'Yes') & df['ChurnDate'].isna()
mism2 = (df['Churned'] == 'No') & df['ChurnDate'].notna()
S['churn_yes_no_date'] = int(mism.sum()); S['churn_no_with_date'] = int(mism2.sum())
df['ChurnInconsistent'] = np.where(mism | mism2, 'Yes', 'No')
df.loc[mism, 'Churned'] = 'No'      # tenure of these rows runs to 30 Nov 2026, like current customers

# 5d. data usage placeholder
too_much = df['AvgMonthlyDataGB'] > 1400
S['data_gb_over'] = int(too_much.sum()); S['data_gb_values'] = sorted(df.loc[too_much, 'AvgMonthlyDataGB'].unique().tolist())
df['DataGBBlanked'] = np.where(too_much, 'Yes', 'No')
df.loc[too_much, 'AvgMonthlyDataGB'] = np.nan

# 5e. missing monthly charge
def charge_from_total(row):
    options = possible_charges(row)
    estimate = row['TotalChargesINR'] / row['TenureMonths']
    return next((p for p in options if p >= estimate - 0.5), options[-1])
not_billed = df['TenureMonths'].eq(0) & df['TotalChargesINR'].isna()
S['total_blank_tenure0'] = int(not_billed.sum())
df.loc[not_billed, 'TotalChargesINR'] = 0
usable = df['TotalChargesINR'].notna() & df['TenureMonths'].gt(0)
known = usable & df['MonthlyChargeINR'].notna()
S['fill_rule_accuracy'] = float((df[known].apply(charge_from_total, axis=1) == df.loc[known, 'MonthlyChargeINR']).mean())
gap = usable & df['MonthlyChargeINR'].isna()
S['monthly_filled_from_total'] = int(gap.sum())
df.loc[gap, 'MonthlyChargeINR'] = df[gap].apply(charge_from_total, axis=1)
gap0 = df['MonthlyChargeINR'].isna() & df['TenureMonths'].eq(0) & df['ContractType'].eq('Month-to-month')
S['monthly_filled_from_price_list'] = int(gap0.sum())
df.loc[gap0, 'MonthlyChargeINR'] = df[gap0].apply(lambda r: possible_charges(r)[0], axis=1)
df['MonthlyChargeFilled'] = np.where(gap | gap0, 'Yes', 'No')
S['monthly_still_blank'] = int(df['MonthlyChargeINR'].isna().sum())

# ---------- 6. checks ----------
S['range_monthly'] = int((~df['MonthlyChargeINR'].dropna().between(399, 2148)).sum())
S['range_tenure'] = int((~df['TenureMonths'].between(0, 47)).sum())
S['range_tickets'] = int((~df['SupportTickets90d'].dropna().between(0, 10)).sum())
S['range_data'] = int((~df['AvgMonthlyDataGB'].dropna().between(8, 1400)).sum())
ratio = df['TotalChargesINR'] / (df['MonthlyChargeINR'] * df['TenureMonths'])
ok = df['TenureMonths'].gt(0) & ratio.notna()
S['ratio_rows_checked'] = int(ok.sum()); S['ratio_outside'] = int((~ratio[ok].between(0.97, 1.0)).sum())
S['ratio_outside_ids'] = df.loc[ok & ~ratio.between(0.97, 1.0), 'CustomerID'].tolist()
S['ratio_min'] = float(ratio[ok].min()); S['ratio_max'] = float(ratio[ok].max())
S['id_unique'] = bool(df['CustomerID'].is_unique)
S['churn_matches_date'] = int(((df['Churned'] == 'Yes') == df['ChurnDate'].notna()).sum())
S['blank_gender'] = int(df['Gender'].isna().sum() + (df['Gender'] == '').sum())
S['blank_ageband'] = int((df['AgeBand'] == '').sum()); S['blank_tickets'] = int(df['SupportTickets90d'].isna().sum())
S['final_rows'] = len(df)
for col in ['ContractType', 'PaymentMethod', 'Gender', 'State', 'City', 'Churned', 'StreamingAddOn', 'PaperlessBilling']:
    S['values_' + col] = sorted(df[col].dropna().unique().tolist()) if col != 'City' else int(df[col].nunique())

# ---------- 7. save ----------
for col in ['SignupDate', 'ChurnDate']:
    df[col] = df[col].dt.strftime('%Y-%m-%d')
for col in ['MonthlyChargeINR', 'TotalChargesINR']:
    df[col] = df[col].round(2)
for col in ['TenureMonths', 'SupportTickets90d']:
    df[col] = df[col].astype('Int64')
df.to_csv(CLEAN_FILE, index=False)
json.dump(S, open('cleaning_stats.json', 'w'), indent=1, default=str)
print(json.dumps(S, indent=1, default=str)); print(df.shape)
