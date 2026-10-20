import tkinter as tk
from tkinter import ttk
from functions import main_functions

# Create landing page window
root = tk.Tk()
root.geometry('300x300')
root.wm_title = 'Budgie-SQL'

file_path = tk.StringVar(value='No file selected')  # File path to pass to the below label

def generate_gui():
    # Landing page Widgets
    main = ttk.Frame(root)
    main.pack()
    ttk.Label(main, text='Budgie-SQL').pack()
    ttk.Label(main, text='Your budget organiser').pack()
    Sep1 = ttk.Separator(main)
    Sep1.pack(pady=22)
    ttk.Label(main, text='Import Bank Data').pack()
    ttk.Label(main, textvariable=file_path).pack()
    ttk.Label(main, text='No column mapping applied').pack()
    buttons = ttk.Frame(root)
    buttons.pack()
    bank_data_button = ttk.Button(buttons, text='Import bank csv', command=lambda: main_functions.select_bank_data(file_path)) # Passes the file path back up to file_path
    bank_data_button.pack()
    ttk.Button(buttons, text='Import CSV data', command=dataimporter).pack()
    ttk.Button(buttons, text='Open Budget Reports').pack()
    ttk.Label(buttons, text='Safe, Local and Open Source').pack()

def dataimporter(): # Import CSV data GUI
    filepath = file_path.get()
    headers = main_functions.get_csvheaders(filepath)
    saved_mapping = main_functions.load_mapping()

    importer = tk.Toplevel(root)
    importer.title('CSV Importer')
    importer.geometry('300x300')
    importer.grab_set()

    topbar = ttk.Frame(importer)
    topbar.pack(fill='x',padx=10, pady=10)
    importside = ttk.Frame(importer)
    importside.pack(side='left')
    importend = ttk.Frame(importer)
    importend.pack(side='right')

    ttk.Label(topbar, text='Please define your dataset').pack()

    fields = [
        'Transaction Code',
        'Transaction Date',
        'Expense',
        'Billing Party'
    ]

    dropdowns = {}

    for field in fields:
        ttk.Label(importside, text=field).pack(anchor='w')

        dropdown = ttk.Combobox(
            importend,
            values=headers,
            state='readonly',
            width=20
        )
        dropdown.pack(pady=2)

        dropdowns[field] = dropdown

        # Restore the previously saved selection
        saved_header = saved_mapping.get(field)
        if saved_header in headers:
            dropdown.set(saved_header)
        dropdowns[field] = dropdown

    def save_mapping():
        mapping = {
            field: dropdown.get()
            for field, dropdown in dropdowns.items()
        }

        main_functions.save_csv_mappings(mapping)

    ttk.Button(importer, text='Save mapping', command=save_mapping).pack(side='bottom', pady=10)
    ttk.Button(importer, text='Append SQL', command=main_functions.import_to_SQL(file_path.get())).pack(side='bottom')

generate_gui()
# Loop window (Otherwise it will not load)
tk.mainloop()