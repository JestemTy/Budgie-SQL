from tkinter import filedialog
import sqlite3
import pandas as pd
import json
import os

class main_functions:
    mapping_file = 'CSV mapping.json'

    @staticmethod
    def select_bank_data(file_path):
        bankdata=''
        bankdata = filedialog.askopenfilename(
        title="Select a file",
        filetypes=[("CSV file", "*.csv"), ("All files", "*.*")] 
        )
        if not bankdata:
            raise ValueError('Invalid data')
        else:
            file_path.set(bankdata)
            main_functions.categorise_CSV(bankdata)

    @staticmethod
    def categorise_CSV(bankdata): # sort csv data into SQL input
        csvdata = pd.read_csv(bankdata)
        csvheaders = csvdata.columns.tolist()
        return csvdata
    
    @staticmethod
    def get_csvheaders(bankdata): # sort csv data into SQL input
        csvdata = pd.read_csv(bankdata, nrows=0)
        csvheaders = csvdata.columns.tolist()
        print(csvheaders)
        print(type(csvheaders))
        return csvheaders
    
    @staticmethod
    def import_to_SQL(bankdata):
        # Load the saved column mapping
        mapping = main_functions.load_mapping()

        # Read the bank CSV
        csvdata = pd.read_csv(bankdata)

        # Select and rename the mapped columns
        csvdata = csvdata[list(mapping.values())]
        csvdata = csvdata.rename(
            columns={
                csv_header: field
                for field, csv_header in mapping.items()
            }
        )

        with sqlite3.connect("TransactionsSQL.db") as sqldb:
            # Create the table with a unique transaction code
            sqldb.execute("""
                CREATE TABLE IF NOT EXISTS Transactions (
                    "Transaction Code" TEXT UNIQUE,
                    "Transaction Date" TEXT,
                    "Expense" REAL,
                    "Billing Party" TEXT,
                    "Category" TEXT
                )
            """)

            # Get transaction codes already in the database
            existing_codes = pd.read_sql_query(
                'SELECT "Transaction Code" FROM Transactions',
                sqldb
            )["Transaction Code"]

            # Remove transactions already imported
            csvdata = csvdata[
                ~csvdata["Transaction Code"].astype(str).isin(
                    existing_codes.astype(str)
                )
            ]

            # Remove duplicate codes within the CSV itself
            csvdata = csvdata.drop_duplicates(
                subset=["Transaction Code"],
                keep="first"
            )

            # Insert only new transactions
            csvdata.to_sql(
                "Transactions",
                sqldb,
                if_exists="append",
                index=False
            )

    @staticmethod
    def save_csv_mappings(mapping):
        with open(
            main_functions.mapping_file, "w", encoding="utf-8"
        ) as f:
            json.dump(mapping, f, indent=4)

    @staticmethod
    def load_mapping():
        if not os.path.exists(main_functions.mapping_file):
            return {}
        with open(
            main_functions.mapping_file, "r", encoding="utf-8"
        ) as f:
            return json.load(f)

    @staticmethod
    def get_sql_data():
        with sqlite3.connect("TransactionsSQL.db") as sqldb:
            cursor = sqldb.execute(
                'SELECT * FROM Transactions'
            )
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()

        return columns, rows
    
    @staticmethod
    def update_transaction(transaction_code, expense, category):
        with sqlite3.connect("TransactionsSQL.db") as sqldb:
            sqldb.execute(
                'UPDATE Transactions SET "Expense" = ?, "Category" = ? '
                'WHERE "Transaction Code" = ?',
                (expense, category, transaction_code)
            )
