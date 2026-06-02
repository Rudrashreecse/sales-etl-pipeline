# 📊 Sales ETL Pipeline & Analytics System

A production-grade **ETL (Extract → Transform → Load)** data pipeline built with Python and MySQL. Ingests raw sales CSV data, cleans and validates it, loads it into a normalized relational database, and generates analytics reports and visualizations.

---

## 🏗️ Project Architecture

```
sales-etl-pipeline/
│
├── data/
│   ├── raw/                   # Input CSV files
│   └── processed/             # Rejected records output
│
├── etl/
│   ├── extract.py             # Stage 1: Read CSV → DataFrame
│   ├── transform.py           # Stage 2: Clean, validate, enrich
│   ├── load.py                # Stage 3: Insert into MySQL
│   └── pipeline.py            # Orchestrator (runs all 3 stages)
│
├── database/
│   ├── schema.sql             # Tables, views, stored procedures
│   └── db_connection.py       # MySQL connection pool manager
│
├── reports/
│   └── analytics.py           # SQL-powered analytics reports
│
├── dashboard/
│   └── visualize.py           # Matplotlib charts
│
├── tests/
│   ├── test_extract.py
│   └── test_transform.py
│
├── main.py                    # Entry point
├── requirements.txt
└── .env.example
```

---

## 🔄 ETL Flow

```
CSV File  ──▶  [EXTRACT]  ──▶  Raw DataFrame
                                    │
                               [TRANSFORM]
                            • Remove duplicates
                            • Validate emails
                            • Check quantity > 0
                            • Fill missing prices
                            • Parse dates
                            • Add derived columns
                                    │
                          Clean DF     Rejected CSV
                             │
                          [LOAD]
                       Dim Tables + Fact Table (MySQL)
                             │
                       [AUDIT LOG]
```

---

## 🗄️ Database Schema (Star Schema)

```
dim_customers ──┐
dim_products  ──┤──▶ fact_sales ◀── etl_audit_log
dim_salespersons┤
dim_regions   ──┘
```

**Views included:**
- `vw_monthly_sales` — Revenue grouped by month, category, region
- `vw_salesperson_performance` — Individual performance metrics
- `vw_top_products` — Best sellers by revenue

**Stored Procedures:**
- `sp_sales_report(start_date, end_date)` — Filtered full report
- `sp_revenue_by_region()` — Region-wise revenue

---

## ⚙️ Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/sales-etl-pipeline.git
cd sales-etl-pipeline
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure MySQL credentials
```bash
cp .env.example .env
# Edit .env with your MySQL credentials
```

### 5. Set up the database
```bash
mysql -u root -p < database/schema.sql
```

### 6. Run the full pipeline
```bash
python main.py all
```

---

## 🚀 Usage

| Command | Description |
|---|---|
| `python main.py all` | Run ETL + Reports + Charts |
| `python main.py etl` | Run ETL pipeline only |
| `python main.py report` | Generate analytics reports only |
| `python main.py dashboard` | Generate charts only |
| `pytest tests/` | Run all unit tests |

---

## 📈 Reports Generated

| Report | Output |
|---|---|
| Revenue Summary (KPIs) | Console |
| Monthly Revenue Trend | CSV + Line Chart |
| Revenue by Region | CSV + Bar Chart |
| Top Products | CSV + Bar Chart |
| Salesperson Leaderboard | CSV + Bar Chart (RANK window fn) |
| Category Breakdown | CSV + Pie Chart (window fn %) |
| Customer Lifetime Value | CSV |

---

## ✅ Data Quality Rules (Transform Stage)

| Rule | Action |
|---|---|
| Duplicate `order_id` | Keep first, reject rest |
| Missing `customer_name` | Reject row |
| Invalid email format | Reject row |
| `quantity` ≤ 0 | Reject row |
| Missing `unit_price` | Fill with category median |
| Invalid `order_date` | Reject row |
| Invalid `status` | Reject row |

Rejected rows are saved to `data/processed/rejected_records.csv` for review.

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

Tests cover:
- Email validation logic
- Clean rows pass through without rejection
- Each rejection rule fires correctly
- Derived columns (total_amount, order_month)
- Missing price imputation
- Stats dictionary completeness

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Data Processing | Pandas |
| Database | MySQL 8.0 |
| DB Connector | mysql-connector-python |
| Visualization | Matplotlib |
| Testing | pytest |
| SQL Features | JOINs, CTEs, Window Functions, Stored Procedures, Views, Triggers |

---

## 💡 Key Concepts Demonstrated

- **ETL Pipeline Architecture** — modular Extract / Transform / Load stages
- **Star Schema Design** — dimension tables + fact table
- **Data Quality Validation** — rules-based cleaning with audit trail
- **SQL Window Functions** — `RANK()`, `ROW_NUMBER()`, `SUM() OVER ()`
- **Connection Pooling** — reusable DB connections
- **Idempotent Loads** — safe to re-run without creating duplicates
- **Unit Testing** — pytest with edge cases for each stage
- **Logging** — structured logs to file and console

---

## 📬 Contact

**Your Name** — [LinkedIn](https://linkedin.com/in/yourprofile) | [GitHub](https://github.com/yourusername)
