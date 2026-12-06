<img width="900" alt="AirportRent application interface" src="https://github.com/user-attachments/assets/b1333b3c-0427-4eaa-a01f-44cb7b869ea9" />

<img width="700" alt="AirportRent booking and pricing results" src="https://github.com/user-attachments/assets/69dc4e1e-2c4d-48e9-ac62-a30298e63a97" />

# CSV Data Quality Auditor — Python Portfolio Project

A small, runnable **personal portfolio demonstration** built with Python, Pandas, NumPy and Matplotlib. It checks a transaction CSV for common data problems and creates an HTML report, a chart, a machine-readable summary and a list of problematic rows.

**Sample data are synthetic.** No real customer information is included. This project is not a client commission or a production-certified tool.

## What the tool does

- Checks required CSV columns and blank fields
- Identifies duplicate order IDs
- Validates date format, order status and numeric values
- Checks that order totals match quantity × unit price (2-cent tolerance)
- Flags unusually high completed-order values using a 3×IQR rule
- Exports `output/report.html`, `output/flagged_rows.csv`, `output/summary.json` and `output/quality_issues.png`
- Never modifies the input CSV

**Revenue metric:** Includes *only completed orders without any data quality flags*. This is a conservative demonstration metric, not an accounting statement.

## Run

Python 3.10+ recommended.

```bash
python -m pip install -r requirements.txt
python generate_sample.py
python audit.py --input data/sample_orders.csv --output output
```

Open `output/report.html` in any browser. The generated chart must be in the same folder as the HTML file.

To audit a new CSV, use the same nine column names as `data/sample_orders.csv` and run:

```bash
python audit.py --input path/to/orders.csv --output output
```

To run the tests:

```bash
python -m unittest discover -s tests -v
```

## Technologies and competencies

Python, Pandas, NumPy, Matplotlib, CSV validation, data transformation, automation, reproducible reporting and unit testing.

## Notes on scope

- This is a demo using a fixed order-data schema, not a generic universal data-cleaning product.
- The high-value threshold is a statistical heuristic and is not proof of fraud.
- For live client work, rules should be confirmed with the business owner and sensitive data must be handled securely.
- This project was prepared with AI assistance and should be reviewed and customized by the portfolio owner before publication.
