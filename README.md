# 🔒 Oracle Data Masking Utility

> Replace sensitive production data in Oracle tables with realistic fake data — safe for dev, test, and sharing. Auto-detects PII columns by name, or let you specify your own masking rules.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![Oracle](https://img.shields.io/badge/Oracle-DB-red?style=flat-square&logo=oracle)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## ✨ What it does

- **Auto-detects** sensitive columns by name (emails, SSNs, phone numbers, names, salaries, etc.)
- **15 masking strategies** — fake names, fake emails, redaction, hashing, partial masking, nullification, and more
- **Exports** masked data to CSV or JSON for safe sharing with dev/test teams
- **In-place mode** — writes masked data directly back to Oracle (useful for cloning prod → dev)
- Works with any Oracle schema, any table

---

## 📸 Demo output

```
🔍 Auto-detecting sensitive columns...

   FIRST_NAME           → fake_name
   LAST_NAME            → fake_name
   EMAIL                → fake_email
   PHONE_NUMBER         → fake_phone
   SALARY               → random_number
   SSN                  → fake_ssn

🔒 Applying masks...

  Column           ORIGINAL                       MASKED
  ---------------- ------------------------------ ------------------------------
  EMPLOYEE_ID      101                            101
  FIRST_NAME       Sarah                          Oscar Foley               ←
  LAST_NAME        Connor                         Darren Gibson             ←
  EMAIL            sarah.connor@skynet.com        linda55@example.org       ←
  PHONE_NUMBER     555-123-4567                   842-809-8436x776          ←
  SALARY           95000                          10001                     ←
  SSN              123-45-6789                    078-54-5876               ←
  HIRE_DATE        2018-03-12                     2018-03-12
```

---

## 🚀 Quick start

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Run the demo (no Oracle needed)**
```bash
python demo/run_demo.py
```

**3. Run against your Oracle DB**
```bash
python main.py \
  --host localhost \
  --service ORCL \
  --user hr \
  --password secret \
  --schema HR \
  --table EMPLOYEES
```

---

## ⚙️ Options

| Flag | Description |
|------|-------------|
| `--host` | Oracle DB hostname |
| `--port` | Oracle port (default: 1521) |
| `--service` | Oracle service name |
| `--user` | Database username |
| `--password` | Database password |
| `--schema` | Schema name |
| `--table` | Table to mask |
| `--columns` | Manual column:strategy pairs (e.g. `EMAIL:fake_email SSN:fake_ssn`) |
| `--format` | Output format: `csv` (default), `json`, or `inplace` |
| `--output` | Output file path |
| `--limit` | Max rows to process |
| `--dry-run` | Preview what would be masked without changing anything |
| `--list-strategies` | Show all available masking strategies |

---

## 🎭 Masking strategies

| Strategy | What it does |
|----------|-------------|
| `fake_name` | Realistic fake full name |
| `fake_email` | Realistic fake email |
| `fake_phone` | Realistic fake phone number |
| `fake_address` | Realistic fake street address |
| `fake_company` | Realistic fake company name |
| `fake_ssn` | Fake SSN (US format) |
| `fake_credit_card` | Fake but valid-format credit card number |
| `fake_date` | Random date of birth |
| `fake_username` | Realistic fake username |
| `redact` | Replace with `***` asterisks |
| `hash` | One-way SHA-256 hash — preserves uniqueness |
| `partial` | Show first/last 2 chars, mask middle (`Jo******th`) |
| `nullify` | Set to NULL |
| `random_number` | Random number of similar magnitude |
| `random_string` | Random string of same length |

---

## 📋 Examples

```bash
# Preview what would be masked (dry run)
python main.py --host localhost --service ORCL --user hr --password secret \
  --schema HR --table EMPLOYEES --dry-run

# Manually specify columns and strategies
python main.py --host localhost --service ORCL --user hr --password secret \
  --schema HR --table CUSTOMERS \
  --columns EMAIL:fake_email CREDIT_CARD:fake_credit_card ADDRESS:fake_address

# Export as JSON
python main.py --host localhost --service ORCL --user hr --password secret \
  --schema HR --table EMPLOYEES --format json --output safe_data.json

# Mask only first 100 rows
python main.py --host localhost --service ORCL --user hr --password secret \
  --schema HR --table EMPLOYEES --limit 100
```

---

## 🗂️ Project structure

```
oracle-data-masker/
├── main.py                    # CLI entrypoint
├── src/
│   ├── masker.py              # Masking strategies engine
│   └── connector.py           # Oracle connection + read/write
├── demo/
│   ├── run_demo.py            # Demo with no live DB needed
│   ├── employees_masked.csv   # Sample masked output
│   └── employees_masked.json  # Sample masked output
├── requirements.txt
└── README.md
```

---

## 📄 License

MIT
