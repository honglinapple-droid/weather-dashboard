import pandas as pd

# Load the file
df = pd.read_csv('online_orders.csv')

# 1. Total amount for all rows
total_amount_all = df['AMOUNT'].sum()
print(f"Total amount for all rows: {total_amount_all}")

# 2. Total amount for New York rows
df_ny = df[df['CITY'] == 'New York'].copy()
total_amount_ny = df_ny['AMOUNT'].sum()
print(f"Total amount for New York rows: {total_amount_ny}")

# 3. Running total for New York rows
df_ny['Running_Total'] = df_ny['AMOUNT'].cumsum()
print("Running total for New York rows:")
print(df_ny[['CITY', 'AMOUNT', 'Running_Total']])
