# Budgie-SQL

A work-in-progress desktop application for importing bank transactions and supporting personal budgeting with data only stored on a local SQL. 

This project started as a way to simplify my monthly budget management while I learn to code in Python.
# Status
-POC app completed
  - Rebase code and GUI updates

## Requirements

- Python 3
- Tkinter, included with most standard Python installations
- SQLite, included in Python's standard library

On some Linux distributions, Tkinter must be installed separately through the system package manager.

## Run

From the project directory, run:

```bash
python GUI.py
```

Choose a CSV file and map its transaction code, billing address/entity, total expense, and date columns. A category column is not required. Categories are inferred from prior transactions, in this order: an exact entity-and-transaction-code match, the most common category for that entity, then an unambiguous category for that transaction code. If no unambiguous history is available, the transaction is marked **Uncategorized**.

Valid rows import immediately. Invalid expense values appear in a review window with the row's date, entity, transaction code, amount, and reason. Correct and import rows there; unresolved rows are excluded, and corrections do not modify the source CSV. Re-importing the same source file skips duplicate transaction rows. Expense amounts are stored as integer cents.

## Reports and Budgeting

Choose **Open budget reports** to open the dashboard. **Month starts on day** sets the recurring start of each reporting period. For example, day 25 groups transactions from the 25th through the 24th of the next month; months without that day start on their last day. **Monthly** shows category totals for one selected period, with a chart highlighting the largest categories. **Yearly** is a table of category totals across all twelve periods that start in the selected year, with monthly and annual totals. Negative totals such as refunds are included. **Projected** estimates average monthly net spending per category across periods with dated transactions, counting periods without category activity as zero.

**Budget** estimates monthly expenditure using debit transactions only (stored as negative amounts); deposits and credits are excluded. Suggested targets can include a 0%, 5%, 10%, or 15% cushion. You can edit targets, add manual categories and monthly costs without transaction history, or mark categories as ignored. Ignored categories remain visible but are excluded from budget totals and charts. Custom targets and ignore flags persist in the database, and changing the cushion does not overwrite custom targets. These are planning aids, not financial advice.

In **Transactions**, search visible record details or select a column heading to sort. You can edit transactions and protect manually assigned categories from bulk entity updates. **Apply to entity** updates only unprotected transactions with the same billing address, after confirmation, and reports how many protected rows were left unchanged.

## Data and Privacy

Transaction data, categories, budget targets, and ignore flags are stored locally in `~/.ultimate_budget_modeller/budget_data.sqlite3` under the current user's home directory. The application processes CSV imports locally and does not upload the CSV or database. Corrections do not change the source CSV.

Bank exports and the local database can contain sensitive personal and financial information. Do not commit bank CSV files, SQLite databases, or screenshots containing transaction data. The repository's `.gitignore` excludes common CSV exports, database files, and Python cache files.

## Project Files

- `GUI.py` creates the Tkinter interface, column-mapping workflow, reports, and transaction editor.
- `Functions.py` reads CSV files, stores transactions and budget settings in SQLite, and performs reporting and update queries.

## License

This project is distributed under the GNU General Public License v3.0. See [LICENSE](LICENSE).
