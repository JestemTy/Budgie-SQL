import tkinter as tk
from tkinter import ttk
from functions import main_functions
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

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
    ttk.Button(buttons, text='Open Budget Reports', command=show_budget_reports).pack()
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

def show_budget_reports():
    columns, rows = main_functions.get_sql_data()

    report = tk.Toplevel(root)
    report.title('Budget Reports')
    report.geometry('800x450')

    # Create the tab control
    tabs = ttk.Notebook(report)
    tabs.pack(fill='both', expand=True, padx=10, pady=10)

    # Transactions tab
    transactions_tab = ttk.Frame(tabs)
    tabs.add(transactions_tab, text='Transactions')

    table_frame = ttk.Frame(transactions_tab)
    table_frame.pack(fill='both', expand=True)

    vertical_scroll = ttk.Scrollbar(
        table_frame, orient='vertical'
    )
    horizontal_scroll = ttk.Scrollbar(
        table_frame, orient='horizontal'
    )

    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show='headings',
        yscrollcommand=vertical_scroll.set,
        xscrollcommand=horizontal_scroll.set
    )

    vertical_scroll.config(command=table.yview)
    horizontal_scroll.config(command=table.xview)

    vertical_scroll.pack(side='right', fill='y')
    horizontal_scroll.pack(side='bottom', fill='x')
    table.pack(fill='both', expand=True)
    
    def edit_selected_transaction():
        selected = table.selection()
        if not selected:
            return

        values = table.item(selected[0], "values")
        code_index = columns.index("Transaction Code")
        transaction_code = values[code_index]

        ### Transaction Update Gui ###
        ##############################

        Transaction_Edit = tk.Toplevel(root)
        Transaction_Edit.title('Transaction Edit')
        Transaction_Edit.geometry('800x450')

        trans_edit = ttk.Frame(root)
        trans_edit.pack()
        ttk.Label(trans_edit, text="Editing transaction").pack()
        category_set = ttk.Entry
        category_set.pack()

    # Open an edit form, then on Save:
        #main_functions.update_transaction(
            #transaction_code,
            #expense_entry.get(),
            #category_entry.get()
        #)

    table.bind("<Double-1>", lambda event: edit_selected_transaction())

    for column in columns:
        table.heading(column, text=column)
        table.column(column, width=150, minwidth=100)

    for row in rows:
        table.insert('', 'end', values=row)

    # Report by categories tab
    categories_tab = ttk.Frame(tabs)
    tabs.add(categories_tab, text='Categories')

    controls = ttk.Frame(categories_tab)
    controls.pack()

    ttk.Label(controls, text="From (DD-MM-YYYY)").pack()
    start_date = ttk.Entry(controls)
    start_date.pack()

    ttk.Label(controls, text="To (DD-MM-YYYY)").pack()
    end_date = ttk.Entry(controls)
    end_date.pack()

    ## Display bar chart of expense via categories ##
    #################################################




    # Projected expenses tab
    projected = ttk.Frame(tabs)
    tabs.add(projected, text='projected')

    ttk.Label(projected,text='Category management').pack(pady=20)
    ttk.Label(projected,text='Category assignment will go here.').pack()

generate_gui()

# Loop window (Otherwise it will not load)
tk.mainloop()