import tkinter as tk
from tkinter import ttk
from functions import main_functions

# Create landing page window
root = tk.Tk()
root.geometry('300x300')
root.wm_title = 'Budgie-SQL'

# Landing page Widgets
main = ttk.Frame(root)
main.pack()
ttk.Label(main, text='Budgie-SQL').pack()
ttk.Label(main, text='Your budget organiser').pack()

def dataimporter():
    importer = tk.Toplevel(root)
    importer.title('CSV Importer')
    importer.geometry('500x300')

    topbar = ttk.Frame(importer)
    topbar.pack(side='top')
    importside = ttk.Frame(importer)
    importside.pack(side='left')
    importend = ttk.Frame(importer)
    importend.pack(side='right')

    ttk.Label(topbar, text='Please define your dataset').pack()

    ttk.Label(importside, text='cat1').pack()
    ttk.Label(importside, text='cat2').pack()
    ttk.Label(importside, text='cat3').pack()
    ttk.Label(importside, text='cat4').pack()

    ttk.Combobox(importend, text='cat1').pack()
    ttk.Combobox(importend, text='cat1').pack()
    ttk.Combobox(importend, text='cat1').pack()
    ttk.Combobox(importend, text='cat1').pack()

Sep1 = ttk.Separator(main)
Sep1.pack(pady=22)

ttk.Label(main, text='Import Bank Data').pack()

file_path = tk.StringVar(value='No file selected')  # File path to pass to the below label

ttk.Label(main, textvariable=file_path).pack()
ttk.Label(main, text='No column mapping applied').pack()

bank_data_button = ttk.Button(main, text='Import bank csv', command=lambda: main_functions.select_bank_data(file_path)) # Passes the file path back up to file_path
bank_data_button.pack()
ttk.Button(main, text='Import CSV data', command=dataimporter).pack()
ttk.Button(main, text='Open Budget Reports').pack()

ttk.Label(main, text='Safe, Local and Open Source').pack()


# Loop window (Otherwise it will not load)
tk.mainloop()