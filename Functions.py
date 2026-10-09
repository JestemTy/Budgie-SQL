import calendar
import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime
from pathlib import Path
from tkinter import filedialog

DATABASE_PATH = Path.home() / ".ultimate_budget_modeller" / "budget_data.sqlite3"


def load_bank_data(parent):
    return filedialog.askopenfilename(
        parent=parent,
        title="Select a bank data file",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
    )


def _read_csv_rows(file_path):
    rows = None
    for encoding in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            with open(file_path, encoding=encoding, newline="") as csv_file:
                sample = csv_file.read(8192)
                csv_file.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                except csv.Error:
                    dialect = csv.excel
                rows = list(csv.reader(csv_file, dialect))
            break
        except UnicodeDecodeError:
            continue

    if rows is None:
        raise ValueError("The CSV file could not be decoded.")
    return rows


def _find_header_row(rows):
    candidate_rows = rows[:100]
    if not candidate_rows:
        raise ValueError("The CSV file is empty.")

    header_index = max(
        range(len(candidate_rows)),
        key=lambda index: sum(bool(value.strip()) for value in candidate_rows[index]),
    )
    header_row = candidate_rows[header_index]
    headers = [
        (index, value.strip())
        for index, value in enumerate(header_row)
        if value.strip()
    ]
    if not headers:
        raise ValueError("No column headers were found in the CSV file.")

    return header_index, headers


def read_csv_headers(file_path):
    rows = _read_csv_rows(file_path)
    _, headers = _find_header_row(rows)
    return headers


def _parse_expense(value, row_number):
    amount_text = value.strip().replace("\u00a0", "").replace(" ", "")
    negative = amount_text.startswith("(") and amount_text.endswith(")")
    amount_text = re.sub(r"[^0-9,.+\-]", "", amount_text)

    if "," in amount_text and "." in amount_text:
        decimal_separator = "," if amount_text.rfind(",") > amount_text.rfind(".") else "."
        thousands_separator = "." if decimal_separator == "," else ","
        amount_text = amount_text.replace(thousands_separator, "")
        amount_text = amount_text.replace(decimal_separator, ".")
    elif "," in amount_text:
        amount_text = amount_text.replace(",", ".")

    try:
        amount = Decimal(amount_text)
        if negative:
            amount = -amount
        return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid expense value on CSV row {row_number}: {value!r}") from None


def validate_expense(value):
    return _parse_expense(value, "manual correction")


def _mapped_csv_value(row, column_mapping, category):
    mapping = column_mapping.get(category)
    if mapping is None:
        return ""
    column_index = mapping["index"]
    if column_index >= len(row):
        return ""
    return row[column_index].strip()


def _most_common_category(category_counts):
    if not category_counts:
        return ""
    ranked = category_counts.most_common(2)
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return ""
    return ranked[0][0]


def _load_category_history(database_path):
    entity_categories = defaultdict(Counter)
    transaction_categories = defaultdict(Counter)
    exact_categories = defaultdict(Counter)
    if not database_path.exists():
        return entity_categories, transaction_categories, exact_categories

    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_code, billing_address, category FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return entity_categories, transaction_categories, exact_categories
    finally:
        connection.close()

    for transaction_code, entity, category in rows:
        if not category:
            continue
        if entity:
            entity_categories[entity][category] += 1
        if transaction_code:
            transaction_categories[transaction_code][category] += 1
        if entity and transaction_code:
            exact_categories[(entity, transaction_code)][category] += 1

    return entity_categories, transaction_categories, exact_categories


def _ensure_category_lock_column(connection):
    columns = {
        row[1]
        for row in connection.execute("PRAGMA table_info(transactions)").fetchall()
    }
    if "category_locked" not in columns:
        connection.execute(
            "ALTER TABLE transactions ADD COLUMN category_locked INTEGER NOT NULL DEFAULT 0"
        )


def import_csv_data(
    file_path,
    column_mapping,
    database_path=DATABASE_PATH,
    expense_overrides=None,
):
    expense_mapping = column_mapping.get("Total expense")
    if expense_mapping is None:
        raise ValueError("Map a CSV column to Total expense before importing.")

    rows = _read_csv_rows(file_path)
    header_index, _ = _find_header_row(rows)
    database_path = Path(database_path)
    entity_categories, transaction_categories, exact_categories = _load_category_history(
        database_path
    )
    transactions = []
    unique_values = set()
    rejected_rows = []
    inferred_categories = 0
    expense_overrides = expense_overrides or {}
    fields = (
        ("Transaction code", "transaction_code"),
        ("Billing address", "billing_address"),
        ("Total expense", "total_expense_cents"),
        ("Date", "transaction_date"),
        ("Category", "category"),
    )

    for row_offset, row in enumerate(rows[header_index + 1 :], start=header_index + 2):
        if not any(value.strip() for value in row):
            continue

        values = {}
        row_unique_values = set()
        try:
            for category, field in fields:
                mapping = column_mapping.get(category)
                raw_value = ""
                if mapping is not None:
                    column_index = mapping["index"]
                    if column_index < len(row):
                        raw_value = row[column_index].strip()

                if field == "total_expense_cents":
                    raw_value = expense_overrides.get(row_offset, raw_value)
                    values[field] = _parse_expense(raw_value, row_offset)
                    row_unique_values.add((field, str(values[field])))
                elif field == "category":
                    category = _most_common_category(
                        exact_categories.get(
                            (values.get("billing_address", ""), values.get("transaction_code", ""))
                        )
                    )
                    if not category:
                        category = _most_common_category(
                            entity_categories.get(values.get("billing_address", ""))
                        )
                    if not category:
                        category = _most_common_category(
                            transaction_categories.get(values.get("transaction_code", ""))
                        )
                    if category:
                        inferred_categories += 1
                    else:
                        category = raw_value or "Uncategorized"
                    values[field] = category
                    if category:
                        row_unique_values.add((field, category))
                else:
                    values[field] = raw_value
                    if raw_value:
                        row_unique_values.add((field, raw_value))
        # Reject malformed expenses per row so the remaining CSV records can import.
        except ValueError as error:
            rejected_rows.append(
                {
                    "row_number": row_offset,
                    "transaction_code": values.get("transaction_code", ""),
                    "billing_address": values.get("billing_address", ""),
                    "expense": raw_value,
                    "transaction_date": _mapped_csv_value(row, column_mapping, "Date"),
                    "category": _mapped_csv_value(row, column_mapping, "Category"),
                    "reason": str(error),
                }
            )
            continue

        unique_values.update(row_unique_values)

        row_identity = json.dumps(
            [str(Path(file_path).resolve()), row_offset, row],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        source_key = hashlib.sha256(row_identity.encode("utf-8")).hexdigest()
        transactions.append((source_key, *(values[field] for _, field in fields)))

    if not transactions and not rejected_rows:
        raise ValueError("No transaction rows were found below the CSV headers.")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("BEGIN")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY,
                source_key TEXT NOT NULL UNIQUE,
                transaction_code TEXT NOT NULL,
                billing_address TEXT NOT NULL,
                total_expense_cents INTEGER NOT NULL,
                transaction_date TEXT NOT NULL,
                category TEXT NOT NULL,
                category_locked INTEGER NOT NULL DEFAULT 0,
                UNIQUE (transaction_code)
            )
            """
        )
        _ensure_unique_transaction_codes(connection)
        _ensure_category_lock_column(connection)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS unique_values (
                field_name TEXT NOT NULL,
                value TEXT NOT NULL,
                PRIMARY KEY (field_name, value)
            )
            """
        )

        changes_before = connection.total_changes
        connection.executemany(
            """
            INSERT OR IGNORE INTO transactions (
                source_key,
                transaction_code,
                billing_address,
                total_expense_cents,
                transaction_date,
                category
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            transactions,
        )
        imported_count = connection.total_changes - changes_before

        changes_before = connection.total_changes
        connection.executemany(
            "INSERT OR IGNORE INTO unique_values (field_name, value) VALUES (?, ?)",
            sorted(unique_values),
        )
        unique_value_count = connection.total_changes - changes_before
        connection.commit()
    finally:
        connection.close()

    return {
        "imported": imported_count,
        "duplicates": len(transactions) - imported_count,
        "unique_values": unique_value_count,
        "invalid_expenses": len(rejected_rows),
        "rejected_rows": rejected_rows,
        "inferred_categories": inferred_categories,
    }


def _parse_transaction_date(value):
    value = value.strip()
    if not value:
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        pass

    for date_format in (
        "%d.%m.%Y",
        "%d.%m.%Y %H:%M:%S",
        "%d/%m/%Y",
        "%d/%m/%Y %H:%M:%S",
        "%d-%m-%Y",
        "%d-%m-%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue
    return None


def _month_from_date(value, month_start_day=1):
    if not isinstance(month_start_day, int) or isinstance(month_start_day, bool):
        raise ValueError("Month start day must be an integer from 1 to 31.")
    if not 1 <= month_start_day <= 31:
        raise ValueError("Month start day must be an integer from 1 to 31.")

    transaction_date = _parse_transaction_date(value)
    if transaction_date is None:
        return None

    period_year = transaction_date.year
    period_month = transaction_date.month
    effective_start_day = min(
        month_start_day,
        calendar.monthrange(period_year, period_month)[1],
    )
    if transaction_date.day < effective_start_day:
        if period_month == 1:
            period_year -= 1
            period_month = 12
        else:
            period_month -= 1

    return f"{period_year:04d}-{period_month:02d}"


def get_available_months(database_path=DATABASE_PATH, month_start_day=1):
    database_path = Path(database_path)
    if not database_path.exists():
        return []

    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_date FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()

    return sorted(
        {
            month
            for (date_value,) in rows
            if (month := _month_from_date(date_value, month_start_day))
        },
        reverse=True,
    )


def get_monthly_category_expenses(
    month,
    database_path=DATABASE_PATH,
    month_start_day=1,
):
    database_path = Path(database_path)
    if not database_path.exists():
        return []

    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_date, category, total_expense_cents FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()

    totals = {}
    for date_value, category, amount_cents in rows:
        if _month_from_date(date_value, month_start_day) != month:
            continue
        category = category or "Uncategorized"
        if category not in totals:
            totals[category] = {"count": 0, "total_cents": 0}
        totals[category]["count"] += 1
        totals[category]["total_cents"] += amount_cents

    return [
        (category, values["count"], values["total_cents"])
        for category, values in sorted(totals.items())
    ]


def get_available_years(database_path=DATABASE_PATH, month_start_day=1):
    return sorted(
        {
            month[:4]
            for month in get_available_months(database_path, month_start_day)
        },
        reverse=True,
    )


def get_yearly_category_expenses(
    year,
    database_path=DATABASE_PATH,
    month_start_day=1,
):
    database_path = Path(database_path)
    if not database_path.exists():
        return []

    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_date, category, total_expense_cents FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()

    year = str(year)
    totals = {}
    for date_value, category, amount_cents in rows:
        month = _month_from_date(date_value, month_start_day)
        if month is None or month[:4] != year:
            continue
        category = category or "Uncategorized"
        category_totals = totals.setdefault(category, {})
        category_totals[month] = category_totals.get(month, 0) + amount_cents

    report_months = [f"{year}-{month:02d}" for month in range(1, 13)]
    return [
        (
            category,
            tuple(category_totals.get(month, 0) for month in report_months),
            sum(category_totals.values()),
        )
        for category, category_totals in sorted(totals.items())
    ]


def get_projected_monthly_category_expenses(
    database_path=DATABASE_PATH,
    month_start_day=1,
):
    months = get_available_months(database_path, month_start_day)
    if not months:
        return 0, []

    database_path = Path(database_path)
    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_date, category, total_expense_cents FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return 0, []
    finally:
        connection.close()

    category_totals = {}
    for date_value, category, amount_cents in rows:
        month = _month_from_date(date_value, month_start_day)
        if month is None:
            continue
        category = category or "Uncategorized"
        totals = category_totals.setdefault(
            category,
            {"months": set(), "transactions": 0, "history_cents": 0},
        )
        totals["months"].add(month)
        totals["transactions"] += 1
        totals["history_cents"] += amount_cents

    month_count = len(months)
    projection_rows = []
    for category, totals in sorted(category_totals.items()):
        average_cents = int(
            (Decimal(totals["history_cents"]) / Decimal(month_count)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        projection_rows.append(
            (
                category,
                len(totals["months"]),
                totals["transactions"],
                totals["history_cents"],
                average_cents,
            )
        )

    return month_count, projection_rows


def calculate_budget_targets(projections, buffer_percent):
    if buffer_percent not in (0, 5, 10, 15):
        raise ValueError("Budget buffer must be 0%, 5%, 10%, or 15%.")

    targets = []
    for category, active_months, _transactions, _history_cents, average_cents in projections:
        base_target = max(0, average_cents)
        target_cents = (base_target * (100 + buffer_percent) + 50) // 100
        targets.append((category, active_months, average_cents, target_cents))
    return targets


def get_average_monthly_category_spending(
    database_path=DATABASE_PATH,
    month_start_day=1,
):
    months = get_available_months(database_path, month_start_day)
    if not months:
        return 0, []

    database_path = Path(database_path)
    connection = sqlite3.connect(database_path)
    try:
        rows = connection.execute(
            "SELECT transaction_date, category, total_expense_cents FROM transactions"
        ).fetchall()
    except sqlite3.OperationalError:
        return 0, []
    finally:
        connection.close()

    spending_by_category = {}
    for date_value, category, amount_cents in rows:
        month = _month_from_date(date_value, month_start_day)
        # This bank export stores debits as negative amounts; deposits are not spending.
        if month is None or amount_cents >= 0:
            continue

        category = category or "Uncategorized"
        totals = spending_by_category.setdefault(
            category,
            {"months": set(), "transactions": 0, "expenditure_cents": 0},
        )
        totals["months"].add(month)
        totals["transactions"] += 1
        totals["expenditure_cents"] += abs(amount_cents)

    month_count = len(months)
    spending_rows = []
    for category, totals in sorted(spending_by_category.items()):
        average_cents = int(
            (Decimal(totals["expenditure_cents"]) / Decimal(month_count)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        spending_rows.append(
            (
                category,
                len(totals["months"]),
                totals["transactions"],
                totals["expenditure_cents"],
                average_cents,
            )
        )
    return month_count, spending_rows


def get_saved_budget_targets(database_path=DATABASE_PATH):
    database_path = Path(database_path)
    if not database_path.exists():
        return {}

    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS category_budgets (
                category TEXT PRIMARY KEY,
                target_cents INTEGER NOT NULL CHECK (target_cents >= 0)
            )
            """
        )
        rows = connection.execute(
            "SELECT category, target_cents FROM category_budgets"
        ).fetchall()
        connection.commit()
    except sqlite3.OperationalError:
        return {}
    finally:
        connection.close()
    return dict(rows)


def save_budget_target(category, target_amount, database_path=DATABASE_PATH):
    category = category.strip()
    if not category:
        raise ValueError("A category is required to save a budget target.")

    target_cents = _parse_expense(str(target_amount), "budget target")
    if target_cents < 0:
        raise ValueError("A budget target cannot be negative.")

    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS category_budgets (
                category TEXT PRIMARY KEY,
                target_cents INTEGER NOT NULL CHECK (target_cents >= 0)
            )
            """
        )
        connection.execute(
            """
            INSERT INTO category_budgets (category, target_cents)
            VALUES (?, ?)
            ON CONFLICT(category) DO UPDATE SET target_cents = excluded.target_cents
            """,
            (category, target_cents),
        )
        connection.commit()
    finally:
        connection.close()


def delete_budget_target(category, database_path=DATABASE_PATH):
    database_path = Path(database_path)
    if not database_path.exists():
        return

    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            "DELETE FROM category_budgets WHERE category = ?",
            (category.strip(),),
        )
        connection.commit()
    except sqlite3.OperationalError:
        return
    finally:
        connection.close()


def get_ignored_budget_categories(database_path=DATABASE_PATH):
    database_path = Path(database_path)
    if not database_path.exists():
        return set()

    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ignored_budget_categories (
                category TEXT PRIMARY KEY
            )
            """
        )
        rows = connection.execute(
            "SELECT category FROM ignored_budget_categories"
        ).fetchall()
        connection.commit()
        return {category for (category,) in rows}
    finally:
        connection.close()


def set_budget_category_ignored(category, ignored, database_path=DATABASE_PATH):
    category = category.strip()
    if not category:
        raise ValueError("A category is required.")

    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ignored_budget_categories (
                category TEXT PRIMARY KEY
            )
            """
        )
        if ignored:
            connection.execute(
                "INSERT OR IGNORE INTO ignored_budget_categories (category) VALUES (?)",
                (category,),
            )
        else:
            connection.execute(
                "DELETE FROM ignored_budget_categories WHERE category = ?",
                (category,),
            )
        connection.commit()
    finally:
        connection.close()


def get_transactions(month=None, database_path=DATABASE_PATH):
    database_path = Path(database_path)
    if not database_path.exists():
        return []

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        _ensure_category_lock_column(connection)
        rows = connection.execute(
            """
            SELECT id, transaction_code, billing_address, total_expense_cents,
                   transaction_date, category, category_locked
            FROM transactions
            ORDER BY transaction_date DESC, id DESC
            """
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()

    transactions = [dict(row) for row in rows]
    if month is not None:
        transactions = [
            transaction
            for transaction in transactions
            if _month_from_date(transaction["transaction_date"]) == month
        ]
    return transactions


def _transaction_date_sort_key(value):
    try:
        parsed_date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        parsed_date = None

    if parsed_date is None:
        for date_format in (
            "%d.%m.%Y",
            "%d.%m.%Y %H:%M:%S",
            "%d/%m/%Y",
            "%d/%m/%Y %H:%M:%S",
            "%d-%m-%Y",
            "%d-%m-%Y %H:%M:%S",
        ):
            try:
                parsed_date = datetime.strptime(value, date_format)
                break
            except ValueError:
                continue

    if parsed_date is None:
        return 1, value.casefold()
    return 0, (
        parsed_date.year,
        parsed_date.month,
        parsed_date.day,
        parsed_date.hour,
        parsed_date.minute,
        parsed_date.second,
    )


def filter_transactions(transactions, query="", sort_column=None, descending=False):
    query = query.strip().casefold()
    if query:
        matching_transactions = []
        for transaction in transactions:
            searchable_values = [str(value) for value in transaction.values()]
            if "total_expense_cents" in transaction:
                amount = int(transaction["total_expense_cents"])
                searchable_values.extend(
                    (
                        f"{amount / 100:,.2f}",
                        f"{amount / 100:.2f}",
                    )
                )
            if query in " ".join(searchable_values).casefold():
                matching_transactions.append(transaction)
        transactions = matching_transactions

    sort_fields = {
        "id": "id",
        "date": "transaction_date",
        "entity": "billing_address",
        "amount": "total_expense_cents",
        "category": "category",
        "category_lock": "category_locked",
        "code": "transaction_code",
    }
    field = sort_fields.get(sort_column)
    if field is None:
        return list(transactions)

    def sort_key(transaction):
        value = transaction[field]
        if sort_column in ("id", "amount", "category_lock"):
            return int(value)
        if sort_column == "date":
            return _transaction_date_sort_key(str(value))
        return str(value).casefold()

    return sorted(transactions, key=sort_key, reverse=descending)


def _ensure_unique_transaction_codes(connection):
    connection.execute(
        """
        DELETE FROM transactions
        WHERE id IN (
            SELECT t.id
            FROM transactions t
            INNER JOIN (
                SELECT transaction_code, MIN(id) AS keep_id
                FROM transactions
                WHERE transaction_code IS NOT NULL AND transaction_code != ''
                GROUP BY transaction_code
                HAVING COUNT(*) > 1
            ) duplicate_rows
            ON t.transaction_code = duplicate_rows.transaction_code
            WHERE t.id != duplicate_rows.keep_id
        )
        """
    )
    connection.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_transactions_transaction_code
        ON transactions (transaction_code)
        """
    )


def _refresh_unique_values(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS unique_values (
            field_name TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY (field_name, value)
        )
        """
    )
    columns = (
        ("transaction_code", "transaction_code"),
        ("billing_address", "billing_address"),
        ("total_expense_cents", "CAST(total_expense_cents AS TEXT)"),
        ("transaction_date", "transaction_date"),
        ("category", "category"),
    )
    connection.execute("DELETE FROM unique_values")
    for field_name, expression in columns:
        connection.execute(
            f"""
            INSERT OR IGNORE INTO unique_values (field_name, value)
            SELECT ?, {expression}
            FROM transactions
            WHERE {expression} IS NOT NULL AND {expression} != ''
            """,
            (field_name,),
        )


def update_transaction(
    transaction_id,
    transaction_code,
    billing_address,
    total_expense,
    transaction_date,
    category,
    category_locked=False,
    database_path=DATABASE_PATH,
):
    amount_cents = _parse_expense(str(total_expense), f"transaction {transaction_id}")
    database_path = Path(database_path)
    connection = sqlite3.connect(database_path)
    try:
        _ensure_category_lock_column(connection)
        transaction_code = transaction_code.strip()
        billing_address = billing_address.strip()
        transaction_date = transaction_date.strip()
        category = category.strip()

        duplicate = connection.execute(
            """
            SELECT id
            FROM transactions
            WHERE transaction_code = ? AND id != ?
            LIMIT 1
            """,
            (transaction_code, transaction_id),
        ).fetchone()
        if duplicate is not None:
            raise ValueError(
                f"A transaction with code '{transaction_code}' already exists. "
                "Use a unique transaction ID when editing this record."
            )

        cursor = connection.execute(
            """
            UPDATE transactions
            SET transaction_code = ?, billing_address = ?, total_expense_cents = ?,
                transaction_date = ?, category = ?, category_locked = ?
            WHERE id = ?
            """,
            (
                transaction_code,
                billing_address,
                amount_cents,
                transaction_date,
                category,
                int(category_locked),
                transaction_id,
            ),
        )
        if cursor.rowcount == 0:
            raise ValueError("The selected transaction no longer exists.")
        _refresh_unique_values(connection)
        connection.commit()
    finally:
        connection.close()


def update_entity_category(entity, category, database_path=DATABASE_PATH):
    entity = entity.strip()
    category = category.strip()
    if not entity:
        raise ValueError("The selected transaction has no entity to match.")
    if not category:
        raise ValueError("Enter a category before applying the update.")

    database_path = Path(database_path)
    connection = sqlite3.connect(database_path)
    try:
        _ensure_category_lock_column(connection)
        protected_count = connection.execute(
            "SELECT COUNT(*) FROM transactions WHERE billing_address = ? AND category_locked = 1",
            (entity,),
        ).fetchone()[0]
        cursor = connection.execute(
            "UPDATE transactions SET category = ? WHERE billing_address = ? AND category_locked = 0",
            (category, entity),
        )
        if cursor.rowcount == 0 and protected_count == 0:
            raise ValueError("No transactions matched the selected entity.")
        _refresh_unique_values(connection)
        connection.commit()
        return {"updated": cursor.rowcount, "protected": protected_count}
    finally:
        connection.close()
