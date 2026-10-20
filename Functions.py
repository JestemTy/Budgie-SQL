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
    def import_to_SQL(): # Create the SQL file and import unique transaction data
        sqldb  = sqlite3.connect("TransactionsSQL.db")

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