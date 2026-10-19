from tkinter import filedialog
import sqlite3
import pandas as pd

class main_functions:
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

    def categorise_CSV(bankdata): # sort csv data into SQL input
        csvdata = pd.read_csv(bankdata)
        return csvdata

    def import_to_SQL(): # Create the SQL file and import unique transaction data
        sqldb  = sqlite3.connect("TransactionsSQL.db")
        