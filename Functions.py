from tkinter import filedialog

class main_functions:
    @staticmethod
    def select_bank_data(file_path):
        bankdata=''
        bankdata = filedialog.askopenfilename(
        title="Select a file",
        filetypes=[("CSV file", "*.csv"), ("All files", "*.*")] 
        )
        file_path.set(bankdata)


class import_functions:
    def import_CSV()