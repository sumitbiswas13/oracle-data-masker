"""
Demo script — masks a sample employee dataset without a live Oracle connection.
Run with: python demo/run_demo.py
"""

import sys
import os
import json
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.masker import ColumnMaskConfig, MaskStrategy, mask_row, auto_detect_strategies

# Simulated production data (what you'd pull from Oracle)
SAMPLE_EMPLOYEES = [
    {"EMPLOYEE_ID": 101, "FIRST_NAME": "Sarah",   "LAST_NAME": "Connor",   "EMAIL": "sarah.connor@skynet.com",   "PHONE_NUMBER": "555-123-4567", "SALARY": 95000, "SSN": "123-45-6789", "HIRE_DATE": "2018-03-12"},
    {"EMPLOYEE_ID": 102, "FIRST_NAME": "John",    "LAST_NAME": "Doe",      "EMAIL": "john.doe@company.com",      "PHONE_NUMBER": "555-987-6543", "SALARY": 82000, "SSN": "987-65-4321", "HIRE_DATE": "2019-07-01"},
    {"EMPLOYEE_ID": 103, "FIRST_NAME": "Maria",   "LAST_NAME": "Garcia",   "EMAIL": "m.garcia@company.com",      "PHONE_NUMBER": "555-246-8101", "SALARY": 110000,"SSN": "456-78-9012", "HIRE_DATE": "2020-01-15"},
    {"EMPLOYEE_ID": 104, "FIRST_NAME": "James",   "LAST_NAME": "Wilson",   "EMAIL": "jwilson@company.com",       "PHONE_NUMBER": "555-369-1214", "SALARY": 76000, "SSN": "321-54-9876", "HIRE_DATE": "2021-11-03"},
    {"EMPLOYEE_ID": 105, "FIRST_NAME": "Aisha",   "LAST_NAME": "Patel",    "EMAIL": "aisha.patel@company.com",   "PHONE_NUMBER": "555-159-2637", "SALARY": 125000,"SSN": "654-32-1098", "HIRE_DATE": "2017-06-20"},
]

columns = list(SAMPLE_EMPLOYEES[0].keys())

# Auto-detect sensitive columns
print("=" * 60)
print("  Oracle Data Masking Utility — Demo")
print("=" * 60)
print("\n🔍 Auto-detecting sensitive columns...\n")
detected = auto_detect_strategies(columns)
for c in detected:
    print(f"   {c.column_name:<20} → {c.strategy.value}")

# Apply masking
print("\n🔒 Applying masks...\n")
masked_rows = [mask_row(row, detected) for row in SAMPLE_EMPLOYEES]

# Print before/after comparison
print(f"  {'Column':<16} {'ORIGINAL':<30} {'MASKED':<30}")
print(f"  {'-'*16} {'-'*30} {'-'*30}")
sample_orig = SAMPLE_EMPLOYEES[0]
sample_masked = masked_rows[0]
for col in columns:
    orig_val = str(sample_orig[col])
    masked_val = str(sample_masked[col])
    changed = " ←" if orig_val != masked_val else ""
    print(f"  {col:<16} {orig_val:<30} {masked_val:<30}{changed}")

# Save outputs
out_dir = os.path.dirname(os.path.abspath(__file__))

csv_path = os.path.join(out_dir, "employees_masked.csv")
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(masked_rows)

json_path = os.path.join(out_dir, "employees_masked.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(masked_rows, f, indent=2, default=str)

print(f"\n✅ CSV  saved → demo/employees_masked.csv")
print(f"✅ JSON saved → demo/employees_masked.json")
print(f"\n🚀 All done! {len(masked_rows)} rows masked, {len(detected)} sensitive columns replaced.\n")
