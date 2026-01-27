#!/usr/bin/env python3
"""
Test script to validate the fixes for income/expense calculations.
Uses the sample CSV provided in the repository.
"""

import pandas as pd
from pathlib import Path
from app.services.parser.factory import parse_file
from app.services.analytics import analyze

# Use the sample CSV from the repository
sample_csv_path = Path(__file__).parent.parent / "data" / "expenses_sample.csv"

try:
    with open(sample_csv_path, "rb") as f:
        content = f.read()
    
    print("=" * 80)
    print("FILE LOADED FROM:", sample_csv_path)
    print("=" * 80)
    
    # Parse the file
    df = parse_file("expenses_sample.csv", content, bank="caixabank")
    
    print(f"\n PARSING RESULTS:")
    print(f"   Total rows parsed: {len(df)}")
    
    # Count incomes and expenses
    incomes = df[df['amount'] > 0]
    expenses = df[df['amount'] < 0]
    
    print(f"\n   Income transactions: {len(incomes)}")
    print(f"   Expense transactions: {len(expenses)}")
    
    print(f"\nFirst 15 transactions:")
    print(df.head(15)[['date', 'description', 'amount']])
    
    print("\n" + "=" * 80)
    print("ANALYZING EXPENSES...")
    print("=" * 80)
    
    # Analyze
    result = analyze(df, lang="es", bank="caixabank")
    
    print(f"\n TOTALS:")
    print(f"   Total Expenses: {result['totals']['total_spend']}€")
    print(f"   Total Incomes: {result['totals']['total_incomes']}€")
    print(f"   Balance: {result['totals']['balance']}€")
    print(f"   Avg Transaction: {result['totals']['avg_transaction']}€")
    print(f"   Median Transaction: {result['totals']['median_transaction']}€")
    
    print(f"\n BREAKDOWN BY CATEGORY:")
    for cat in result['category_breakdown']:
        print(f"   {cat['category']:.<20} {cat['amount']:>10.2f}€  ({cat['share']*100:>5.1f}%)")
    
    print(f"\n MONTHLY SUMMARY (first 12 months):")
    for month in result['monthly_balance'][:12]:
        print(f"   {month['month']}: Incomes {month['incomes']:>9.2f}€ | Expenses {month['expenses']:>9.2f}€ | Balance {month['balance']:>9.2f}€")
    
    if result['anomalies']:
        print(f"\n  ANOMALIES DETECTED ({len(result['anomalies'])} total):")
        for anom in result['anomalies'][:10]:
            print(f"   - {anom}")
    else:
        print(f"\n  ANOMALIES: None detected")
    
    if result['recommendations']:
        print(f"\n💡 RECOMMENDATIONS ({len(result['recommendations'])} total):")
        for rec in result['recommendations']:
            print(f"   - {rec}")
    else:
        print(f"\n RECOMMENDATIONS: None")
    
    print("\n" + "=" * 80)
    print(" TEST COMPLETED SUCCESSFULLY")
    print("=" * 80)

except FileNotFoundError:
    print(f" Sample file not found: {sample_csv_path}")
    print(f"\nMake sure expenses_sample.csv exists in the project root.")
    print(f"This file should contain sample bank transactions for testing.")

except Exception as e:
    print(f" Error during analysis: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
