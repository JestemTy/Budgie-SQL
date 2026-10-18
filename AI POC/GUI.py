import calendar
import csv
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from Functions import (
	DATABASE_PATH,
	calculate_budget_targets,
	delete_budget_target,
	get_average_monthly_category_spending,
	get_available_months,
	get_available_years,
		get_ignored_budget_categories,
	get_monthly_category_expenses,
	filter_transactions,
	get_projected_monthly_category_expenses,
		get_saved_budget_targets,
	get_transactions,
	get_yearly_category_expenses,
	import_csv_data,
	load_bank_data,
	read_csv_headers,
		save_budget_target,
		set_budget_category_ignored,
	update_entity_category,
	update_transaction,
	validate_expense,
)

#Create first window

window = tk.Tk()
window.title("Budgie-SQL")
window.geometry("760x460")
window.minsize(640, 400)

#Set style details
style = ttk.Style(window)
if "clam" in style.theme_names():
	style.theme_use("clam")

#Adjust these to create your own theme
COLORS = {
	"background": "#f3f7f5",
	"surface": "#ffffff",
	"foreground": "#1d302a",
	"muted": "#63746d",
	"accent": "#087e68",
	"accent_active": "#066452",
	"selection": "#cce9df",
}
window.configure(background=COLORS["background"])
style.configure(".", font=("Segoe UI", 10), foreground=COLORS["foreground"])
style.configure("TFrame", background=COLORS["background"])
style.configure("TLabel", background=COLORS["background"])
style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=COLORS["foreground"])
style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground=COLORS["muted"])
style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"))
style.configure("Quote.TLabel", font=("Segoe UI", 10, "italic"), foreground=COLORS["accent"])
style.configure("TButton", padding=(13, 9), borderwidth=0)
style.configure(
	"Primary.TButton",
	background=COLORS["accent"],
	foreground=COLORS["surface"],
	font=("Segoe UI", 10, "bold"),
)
style.map(
	"Primary.TButton",
	background=[("active", COLORS["accent_active"]), ("pressed", COLORS["accent_active"])],
)
style.configure("TNotebook", background=COLORS["background"], borderwidth=0)
style.configure("TNotebook.Tab", padding=(18, 10), font=("Segoe UI", 10, "bold"))
style.map(
	"TNotebook.Tab",
	background=[("selected", COLORS["surface"]), ("!selected", COLORS["background"])],
	foreground=[("selected", COLORS["accent"]), ("!selected", COLORS["muted"])],
)
style.configure("TCombobox", padding=6, fieldbackground=COLORS["surface"])
style.configure(
	"Treeview",
	background=COLORS["surface"],
	fieldbackground=COLORS["surface"],
	foreground=COLORS["foreground"],
	rowheight=30,
	borderwidth=0,
)
style.configure(
	"Treeview.Heading",
	background="#e6efeb",
	foreground=COLORS["foreground"],
	font=("Segoe UI", 9, "bold"),
	padding=(8, 8),
	relief="flat",
)
style.map(
	"Treeview",
	background=[("selected", COLORS["selection"])],
	foreground=[("selected", COLORS["foreground"])],
)

#Create window frame / add widgets
welcome_frame = ttk.Frame(window, padding=(40, 36))
welcome_frame.grid(sticky="nsew")
window.rowconfigure(0, weight=1)
window.columnconfigure(0, weight=1)

ttk.Label(welcome_frame, text="Budgie-SQL", style="Title.TLabel").grid(
	row=0, column=0, sticky="w"
)
ttk.Label(
	welcome_frame,
	text="Your transaction workspace",
	style="Subtitle.TLabel",
).grid(row=1, column=0, sticky="w", pady=(4, 22))
ttk.Separator(welcome_frame).grid(row=2, column=0, sticky="ew", pady=(0, 22))
ttk.Label(welcome_frame, text="Bank data", style="Section.TLabel").grid(
	row=3, column=0, sticky="w"
)
selected_file = tk.StringVar(value="No file selected")
ttk.Label(welcome_frame, textvariable=selected_file, wraplength=660, style="Subtitle.TLabel").grid(
	row=4, column=0, sticky="w", pady=(7, 4)
)
mapping_status = tk.StringVar(value="No column mapping applied")
ttk.Label(welcome_frame, textvariable=mapping_status, style="Subtitle.TLabel").grid(
	row=5, column=0, sticky="w", pady=(0, 12)
)
ttk.Label(
	welcome_frame,
	text="Small, steady steps can make money goals feel more manageable.",
	style="Quote.TLabel",
).grid(row=8, column=0, sticky="w", pady=(24, 0))

# Import screen categories
file_window = None
dashboard_window = None
column_mapping = {}
categories = (
	"Transaction code",
	"Billing address",
	"Total expense",
	"Date",
)

# Rejected rows window
def review_rejected_rows(file_path, mapping, rejected_rows, imported_count):
	review_window = tk.Toplevel(window)
	review_window.title("Review rejected CSV rows")
	review_window.geometry("1000x620")
	review_window.minsize(820, 500)
	review_window.transient(window)
	frame = ttk.Frame(review_window, padding=20)
	frame.grid(sticky="nsew")
	review_window.rowconfigure(0, weight=1)
	review_window.columnconfigure(0, weight=1)
	frame.rowconfigure(2, weight=1)
	frame.columnconfigure(0, weight=1)

	ttk.Label(frame, text="Review rejected rows", style="Title.TLabel").grid(
		row=0, column=0, sticky="w"
	)
	ttk.Label(
		frame,
		text="Correct invalid expense values below, then import the corrected rows. The source CSV is not changed.",
		style="Subtitle.TLabel",
		wraplength=920,
	).grid(row=1, column=0, sticky="w", pady=(6, 16))

	columns = ("row", "date", "entity", "code", "expense", "status")
	rows_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
	for column, heading, width, anchor in (
		("row", "CSV row", 80, "center"),
		("date", "Date", 120, "w"),
		("entity", "Entity", 260, "w"),
		("code", "Transaction code", 150, "w"),
		("expense", "Expense value", 150, "e"),
		("status", "Review status", 130, "w"),
	):
		rows_tree.heading(column, text=heading)
		rows_tree.column(column, width=width, anchor=anchor)
	rows_tree.grid(row=2, column=0, sticky="nsew")
	rows_scrollbar = ttk.Scrollbar(frame, orient="vertical", command=rows_tree.yview)
	rows_tree.configure(yscrollcommand=rows_scrollbar.set)
	rows_scrollbar.grid(row=2, column=1, sticky="ns")

	rejected_by_number = {}
	corrections = {}
	selected_row = tk.StringVar(value="Select a rejected row to review it.")
	rejection_reason = tk.StringVar()
	corrected_expense = tk.StringVar()
	remaining_status = tk.StringVar()
	
	def populate_rejected_rows(records):
		rejected_by_number.clear()
		for item in rows_tree.get_children():
			rows_tree.delete(item)
		for record in records:
			row_number = record["row_number"]
			rejected_by_number[row_number] = record
			rows_tree.insert(
				"",
				"end",
				iid=str(row_number),
				values=(
					row_number,
					record["transaction_date"],
					record["billing_address"],
					record["transaction_code"],
					record["expense"],
					"Needs correction",
				),
			)
		remaining_status.set(f"{len(records)} rejected row(s) remain")

	def select_rejected_row(_event=None):
		selection = rows_tree.selection()
		if not selection:
			return
		record = rejected_by_number[int(selection[0])]
		selected_row.set(f"CSV row {record['row_number']} expense")
		rejection_reason.set(record["reason"])
		corrected_expense.set(corrections.get(record["row_number"], record["expense"]))

	def save_correction():
		selection = rows_tree.selection()
		if not selection:
			messagebox.showinfo("Select a rejected row", "Select a row to correct first.", parent=review_window)
			return
		row_number = int(selection[0])
		try:
			validate_expense(corrected_expense.get())
		except ValueError as error:
			messagebox.showerror("Invalid expense", str(error), parent=review_window)
			return

		corrections[row_number] = corrected_expense.get().strip()
		values = list(rows_tree.item(str(row_number), "values"))
		values[4] = corrections[row_number]
		values[5] = "Correction ready"
		rows_tree.item(str(row_number), values=values)
		rejection_reason.set("Correction saved. Choose Import corrected rows to retry it.")

	def import_corrections():
		nonlocal imported_count
		if not corrections:
			messagebox.showinfo(
				"No corrections saved",
				"Select a rejected row, enter a valid expense, and save the correction first.",
				parent=review_window,
			)
			return

		try:
			result = import_csv_data(
				file_path,
				mapping,
				expense_overrides=corrections,
			)
		except (OSError, csv.Error, sqlite3.Error, ValueError) as error:
			messagebox.showerror("Import failed", str(error), parent=review_window)
			return

		imported_count += result["imported"]
		corrections.clear()
		populate_rejected_rows(result["rejected_rows"])
		if not result["rejected_rows"]:
			mapping_status.set(f"Imported {imported_count} transactions; all rejected rows were corrected.")
			review_window.destroy()
			return

		selected_row.set("Select a rejected row to review it.")
		rejection_reason.set("")
		corrected_expense.set("")
		mapping_status.set(
			f"Imported {imported_count} transactions; {len(result['rejected_rows'])} rejected row(s) still need review."
		)

	def close_review():
		remaining_count = len(rows_tree.get_children())
		mapping_status.set(
			f"Imported {imported_count} transactions; {remaining_count} rejected row(s) were not imported."
		)
		review_window.destroy()

	rows_tree.bind("<<TreeviewSelect>>", select_rejected_row)
	ttk.Label(frame, textvariable=remaining_status, style="Subtitle.TLabel").grid(
		row=3, column=0, sticky="w", pady=(10, 12)
	)
	edit_frame = ttk.Frame(frame)
	edit_frame.grid(row=4, column=0, sticky="ew")
	edit_frame.columnconfigure(1, weight=1)
	ttk.Label(edit_frame, textvariable=selected_row, style="Section.TLabel").grid(
		row=0, column=0, columnspan=2, sticky="w"
	)
	ttk.Label(edit_frame, text="Rejection reason", style="Subtitle.TLabel").grid(
		row=1, column=0, sticky="w", padx=(0, 12), pady=(8, 0)
	)
	tk.Label(edit_frame, textvariable=rejection_reason, wraplength=760).grid(
		row=1, column=1, sticky="w", pady=(8, 0)
	)
	tk.Label(edit_frame, text="Correct expense").grid(row=2, column=0, sticky="w", padx=(0, 12), pady=(10, 0))
	tk.Entry(edit_frame, textvariable=corrected_expense, width=24).grid(
		row=2, column=1, sticky="w", pady=(10, 0)
	)
	button_frame = ttk.Frame(frame)
	button_frame.grid(row=5, column=0, sticky="ew", pady=(18, 0))
	ttk.Button(button_frame, text="Save correction", command=save_correction).grid(
		row=0, column=0, sticky="w"
	)
	ttk.Button(
		button_frame,
		text="Import corrected rows",
		style="Primary.TButton",
		command=import_corrections,
	).grid(row=0, column=1, sticky="e", padx=(8, 0))
	ttk.Button(button_frame, text="Close", command=close_review).grid(
		row=0, column=2, sticky="e", padx=(8, 0)
	)
	button_frame.columnconfigure(1, weight=1)
	populate_rejected_rows(rejected_rows)
	review_window.protocol("WM_DELETE_WINDOW", close_review)
	review_window.grab_set()

#Bank data mapping
def select_bank_data():
	global file_window

	bank_data_path = load_bank_data(window)
	if not bank_data_path:
		return

	try:
		headers = read_csv_headers(bank_data_path)
	except (OSError, csv.Error, ValueError) as error:
		messagebox.showerror("Unable to read CSV", str(error), parent=window)
		return

	selected_file.set(bank_data_path)

	column_mapping.clear()
	mapping_status.set("No column mapping applied")

	if file_window is not None and file_window.winfo_exists():
		file_window.destroy()

	file_window = tk.Toplevel(window)
	file_window.title("Classify CSV columns")
	file_window.transient(window)
	frame = ttk.Frame(file_window, padding=16)
	frame.grid(sticky="nsew")
	ttk.Label(
		frame,
		text=f"Map columns from:\n{bank_data_path}",
		wraplength=520,
	).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

	header_options = {
		f"Column {index + 1}: {header}": {"index": index, "header": header}
		for index, header in headers
	}
	choices = ["Not mapped", *header_options]
	selection_vars = {}
	for row, category in enumerate(categories, start=1):
		ttk.Label(frame, text=category).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
		selection = tk.StringVar(value="Not mapped")
		selection_vars[category] = selection
		ttk.Combobox(
			frame,
			textvariable=selection,
			values=choices,
			state="readonly",
			width=42,
		).grid(row=row, column=1, sticky="ew", pady=4)

	frame.columnconfigure(1, weight=1)

	def apply_mapping():
		new_mapping = {}
		for category, selection in selection_vars.items():
			choice = selection.get()
			if choice in header_options:
				new_mapping[category] = header_options[choice]

		if "Total expense" not in new_mapping:
			messagebox.showwarning(
				"Expense column required",
				"Map a CSV column to Total expense before importing.",
				parent=file_window,
			)
			return

		try:
			result = import_csv_data(selected_file.get(), new_mapping)
		except (OSError, csv.Error, sqlite3.Error, ValueError) as error:
			messagebox.showerror("Import failed", str(error), parent=file_window)
			return

		column_mapping.clear()
		column_mapping.update(new_mapping)
		file_window.destroy()

		if result["rejected_rows"]:
			mapping_status.set(
				f"Imported {result['imported']} transactions; "
				f"inferred categories for {result['inferred_categories']}; "
				f"{len(result['rejected_rows'])} rejected row(s) need review."
			)
			review_rejected_rows(
				selected_file.get(),
				new_mapping,
				result["rejected_rows"],
				result["imported"],
			)
			return

		mapping_status.set(
			f"Imported {result['imported']} transactions; inferred categories for "
			f"{result['inferred_categories']}; skipped "
			f"{result['duplicates']} already imported; added "
			f"{result['unique_values']} unique values"
		)

	ttk.Button(frame, text="Apply mapping", command=apply_mapping, style="Primary.TButton").grid(
		row=len(categories) + 1, column=1, sticky="e", pady=(12, 0)
	)
	file_window.minsize(600, 360)


ttk.Button(
	welcome_frame,
	text="Import bank CSV",
	command=select_bank_data,
).grid(row=6, column=0, sticky="w")


def draw_category_chart(canvas, values, empty_text="No report data available"):
	canvas.delete("all")
	width = max(canvas.winfo_width(), 360)
	height = max(canvas.winfo_height(), 320)
	canvas.create_rectangle(0, 0, width, height, fill=COLORS["surface"], outline="")

	if not values:
		canvas.create_text(
			width / 2,
			height / 2,
			text=empty_text,
			fill=COLORS["muted"],
			font=("Segoe UI", 10),
		)
		return

	values = sorted(values, key=lambda item: abs(item[1]), reverse=True)[:10]
	canvas.create_text(
		18,
		18,
		anchor="nw",
		text="Largest categories",
		fill=COLORS["foreground"],
		font=("Segoe UI", 11, "bold"),
	)
	label_width = min(132, max(86, width * 0.29))
	value_width = 82
	chart_left = label_width + 12
	chart_right = width - value_width - 14
	chart_width = max(chart_right - chart_left, 80)
	plot_top = 48
	row_height = min(38, max(28, (height - plot_top - 24) / len(values)))
	max_abs_value = max(abs(value) for _, value in values) or 1
	has_negative = any(value < 0 for _, value in values)
	zero_x = chart_left + chart_width / 2 if has_negative else chart_left
	scale = (chart_width / 2 if has_negative else chart_width) / max_abs_value
	canvas.create_line(zero_x, plot_top - 4, zero_x, plot_top + row_height * len(values), fill="#aabbb4")

	for index, (category, amount_cents) in enumerate(values):
		center_y = plot_top + index * row_height + row_height / 2
		category_label = category if len(category) <= 18 else category[:17] + "..."
		canvas.create_text(
			8,
			center_y,
			anchor="w",
			text=category_label,
			fill=COLORS["foreground"],
			font=("Segoe UI", 9),
		)
		bar_end = zero_x + amount_cents * scale
		bar_color = COLORS["accent"] if amount_cents >= 0 else "#c25b4e"
		canvas.create_rectangle(
			min(zero_x, bar_end),
			center_y - 7,
			max(zero_x + (1 if amount_cents >= 0 else -1), bar_end),
			center_y + 7,
			fill=bar_color,
			outline="",
		)
		canvas.create_text(
			width - 8,
			center_y,
			anchor="e",
			text=f"{amount_cents / 100:,.2f}",
			fill=COLORS["muted"],
			font=("Segoe UI", 8),
		)

	if len(values) == 10:
		canvas.create_text(
			8,
			height - 8,
			anchor="sw",
			text="Top 10 by absolute total",
			fill=COLORS["muted"],
			font=("Segoe UI", 8),
		)

#Enter reporting dashboard
def open_dashboard():
	global dashboard_window

	if dashboard_window is not None and dashboard_window.winfo_exists():
		dashboard_window.lift()
		return

	dashboard_window = tk.Toplevel(window)
	dashboard_window.title("Budget reports and transactions")
	dashboard_window.minsize(960, 600)
	dashboard_window.geometry("1260x720")

	period_controls = ttk.Frame(dashboard_window, padding=(20, 10, 20, 6))
	period_controls.grid(row=0, column=0, sticky="ew")
	ttk.Label(period_controls, text="Month starts on day").grid(row=0, column=0, sticky="w")
	month_start_var = tk.StringVar(value="1")
	month_start_selector = ttk.Combobox(
		period_controls,
		textvariable=month_start_var,
		values=tuple(str(day) for day in range(1, 32)),
		state="readonly",
		width=5,
	)
	month_start_selector.grid(row=0, column=1, sticky="w", padx=(8, 16))
	ttk.Label(
		period_controls,
		text="Each period runs until the day before the next start; shorter months use their last day.",
		style="Subtitle.TLabel",
	).grid(row=0, column=2, sticky="w")
	period_controls.columnconfigure(2, weight=1)

	notebook = ttk.Notebook(dashboard_window)
	notebook.grid(row=1, column=0, sticky="nsew")
	dashboard_window.rowconfigure(1, weight=1)
	dashboard_window.columnconfigure(0, weight=1)
	ttk.Label(
		dashboard_window,
		text="A good plan can flex as your priorities change.",
		style="Quote.TLabel",
		padding=(18, 8),
	).grid(row=2, column=0, sticky="w")

	report_tab = ttk.Frame(notebook, padding=20)
	yearly_tab = ttk.Frame(notebook, padding=20)
	projected_tab = ttk.Frame(notebook, padding=20)
	budget_tab = ttk.Frame(notebook, padding=20)
	database_tab = ttk.Frame(notebook, padding=20)
	notebook.add(report_tab, text="Monthly")
	notebook.add(yearly_tab, text="Yearly")
	notebook.add(projected_tab, text="Projected")
	notebook.add(budget_tab, text="Budget")
	notebook.add(database_tab, text="Transactions")

	ttk.Label(report_tab, text="Monthly expenses by category", style="Title.TLabel").grid(
		row=0, column=0, sticky="w", pady=(0, 18)
	)
	ttk.Label(report_tab, text="Period start month").grid(row=1, column=0, sticky="w")
	month_var = tk.StringVar()
	month_selector = ttk.Combobox(
		report_tab, textvariable=month_var, state="readonly", width=16
	)
	month_selector.grid(row=1, column=1, sticky="w", padx=(8, 0))
	monthly_total = tk.StringVar(value="No monthly data available")
	ttk.Label(report_tab, textvariable=monthly_total, style="Section.TLabel").grid(
		row=1, column=2, sticky="e", padx=(16, 0)
	)

	category_tree = ttk.Treeview(
		report_tab,
		columns=("category", "transactions", "total"),
		show="headings",
		height=18,
	)
	category_tree.heading("category", text="Category")
	category_tree.heading("transactions", text="Transactions")
	category_tree.heading("total", text="Total expense")
	category_tree.column("category", width=360, anchor="w")
	category_tree.column("transactions", width=140, anchor="center")
	category_tree.column("total", width=180, anchor="e")
	category_tree.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=(12, 0))
	monthly_chart_data = []
	monthly_chart = tk.Canvas(
		report_tab,
		width=360,
		height=400,
		background=COLORS["surface"],
		highlightthickness=0,
	)
	monthly_chart.grid(row=2, column=3, sticky="nsew", padx=(18, 0), pady=(12, 0))
	report_tab.rowconfigure(2, weight=1)
	report_tab.columnconfigure(2, weight=1)
	report_tab.columnconfigure(3, weight=1)
	monthly_chart.bind(
		"<Configure>",
		lambda _event: draw_category_chart(monthly_chart, monthly_chart_data),
	)
	ttk.Label(report_tab, text="Totals include negative amounts such as refunds.").grid(
		row=3, column=0, columnspan=3, sticky="w", pady=(8, 0)
	)

	ttk.Label(yearly_tab, text="Monthly category totals by period", style="Title.TLabel").grid(
		row=0, column=0, sticky="w", pady=(0, 18)
	)
	ttk.Label(yearly_tab, text="Period start year").grid(row=1, column=0, sticky="w")
	year_var = tk.StringVar()
	year_selector = ttk.Combobox(
		yearly_tab, textvariable=year_var, state="readonly", width=16
	)
	year_selector.grid(row=1, column=1, sticky="w", padx=(8, 0))
	yearly_total = tk.StringVar(value="No yearly data available")
	ttk.Label(yearly_tab, textvariable=yearly_total, style="Section.TLabel").grid(
		row=1, column=2, columnspan=3, sticky="e", padx=(16, 0)
	)

	yearly_month_columns = tuple(f"month_{month:02d}" for month in range(1, 13))
	yearly_tree = ttk.Treeview(
		yearly_tab,
		columns=("category", *yearly_month_columns, "annual_total"),
		show="headings",
		height=18,
	)
	yearly_tree.heading("category", text="Category")
	yearly_tree.column("category", width=190, minwidth=150, anchor="w")
	for month, column in enumerate(yearly_month_columns, start=1):
		yearly_tree.heading(column, text=calendar.month_abbr[month])
		yearly_tree.column(column, width=96, minwidth=78, anchor="e", stretch=False)
	yearly_tree.heading("annual_total", text="Year total")
	yearly_tree.column("annual_total", width=120, anchor="e", stretch=False)
	yearly_tree.grid(row=2, column=0, columnspan=4, sticky="nsew", pady=(12, 0))
	yearly_tree.tag_configure("summary", font=("Segoe UI", 9, "bold"))
	yearly_vertical_scrollbar = ttk.Scrollbar(
		yearly_tab,
		orient="vertical",
		command=yearly_tree.yview,
	)
	yearly_vertical_scrollbar.grid(row=2, column=4, sticky="ns", pady=(12, 0))
	yearly_tree.configure(yscrollcommand=yearly_vertical_scrollbar.set)
	yearly_horizontal_scrollbar = ttk.Scrollbar(
		yearly_tab,
		orient="horizontal",
		command=yearly_tree.xview,
	)
	yearly_horizontal_scrollbar.grid(row=3, column=0, columnspan=5, sticky="ew")
	yearly_tree.configure(xscrollcommand=yearly_horizontal_scrollbar.set)
	yearly_tab.rowconfigure(2, weight=1)
	yearly_tab.columnconfigure(0, weight=1)
	ttk.Label(
		yearly_tab,
		text="Each column is a period beginning on its displayed day; totals include refunds.",
	).grid(row=4, column=0, columnspan=5, sticky="w", pady=(8, 0))

	def refresh_yearly_report(_event=None):
		month_start_day = int(month_start_var.get())
		years = get_available_years(month_start_day=month_start_day)
		year_selector.configure(values=years)
		if year_var.get() not in years:
			year_var.set(years[0] if years else "")

		for item in yearly_tree.get_children():
			yearly_tree.delete(item)
		if not year_var.get():
			yearly_total.set("No yearly data available")
			return

		selected_year = int(year_var.get())
		for month, column in enumerate(yearly_month_columns, start=1):
			period_start_day = min(
				month_start_day,
				calendar.monthrange(selected_year, month)[1],
			)
			yearly_tree.heading(column, text=f"{calendar.month_abbr[month]} {period_start_day}")

		category_totals = get_yearly_category_expenses(
			year_var.get(),
			month_start_day=month_start_day,
		)
		monthly_totals = [0] * 12
		grand_total_cents = 0
		for category, month_values, category_total_cents in category_totals:
			for index, amount_cents in enumerate(month_values):
				monthly_totals[index] += amount_cents
			grand_total_cents += category_total_cents
			yearly_tree.insert(
				"",
				"end",
				values=(
					category,
					*(f"{amount_cents / 100:,.2f}" for amount_cents in month_values),
					f"{category_total_cents / 100:,.2f}",
				),
			)
		yearly_tree.insert(
			"",
			"end",
			values=(
				"All categories",
				*(f"{amount_cents / 100:,.2f}" for amount_cents in monthly_totals),
				f"{grand_total_cents / 100:,.2f}",
			),
			tags=("summary",),
		)
		yearly_total.set(
			f"Total for periods starting in {selected_year}: {grand_total_cents / 100:,.2f}"
		)

	year_selector.bind("<<ComboboxSelected>>", refresh_yearly_report)

	ttk.Label(
		projected_tab,
		text="Projected monthly spending",
		style="Title.TLabel",
	).grid(row=0, column=0, sticky="w", pady=(0, 18))
	projection_basis = tk.StringVar(value="No reportable monthly history available")
	ttk.Label(
		projected_tab,
		textvariable=projection_basis,
		style="Subtitle.TLabel",
		wraplength=780,
	).grid(row=1, column=0, columnspan=4, sticky="w")
	projected_total = tk.StringVar(value="No projection available")
	ttk.Label(
		projected_tab,
		textvariable=projected_total,
		style="Section.TLabel",
	).grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))
	projection_tree = ttk.Treeview(
		projected_tab,
		columns=("category", "active_months", "history", "projection"),
		show="headings",
		height=18,
	)
	projection_tree.heading("category", text="Category")
	projection_tree.heading("active_months", text="Active months")
	projection_tree.heading("history", text="Net history")
	projection_tree.heading("projection", text="Projected / month")
	projection_tree.column("category", width=300, anchor="w")
	projection_tree.column("active_months", width=140, anchor="center")
	projection_tree.column("history", width=170, anchor="e")
	projection_tree.column("projection", width=190, anchor="e")
	projection_tree.grid(row=3, column=0, columnspan=4, sticky="nsew", pady=(16, 0))
	projection_chart_data = []
	projection_chart = tk.Canvas(
		projected_tab,
		width=360,
		height=420,
		background=COLORS["surface"],
		highlightthickness=0,
	)
	projection_chart.grid(row=3, column=4, sticky="nsew", padx=(18, 0), pady=(16, 0))
	projected_tab.rowconfigure(3, weight=1)
	projected_tab.columnconfigure(0, weight=1)
	projected_tab.columnconfigure(4, weight=1)
	projection_chart.bind(
		"<Configure>",
		lambda _event: draw_category_chart(projection_chart, projection_chart_data),
	)

	ttk.Label(budget_tab, text="Suggested monthly budgets", style="Title.TLabel").grid(
		row=0, column=0, sticky="w", pady=(0, 10)
	)
	budget_basis = tk.StringVar(
		value="Targets use expenditure transactions only; income and credits are excluded."
	)
	ttk.Label(
		budget_tab,
		textvariable=budget_basis,
		style="Subtitle.TLabel",
		wraplength=800,
	).grid(row=1, column=0, columnspan=5, sticky="w", pady=(0, 14))
	ttk.Label(budget_tab, text="Monthly buffer").grid(row=2, column=0, sticky="w")
	budget_buffer = tk.StringVar(value="5%")
	budget_buffer_selector = ttk.Combobox(
		budget_tab,
		textvariable=budget_buffer,
		values=("0%", "5%", "10%", "15%"),
		state="readonly",
		width=10,
	)
	budget_buffer_selector.grid(row=2, column=1, sticky="w", padx=(8, 0))
	budget_total = tk.StringVar(value="No budget targets available")
	ttk.Label(budget_tab, textvariable=budget_total, style="Section.TLabel").grid(
		row=2, column=2, columnspan=3, sticky="e", padx=(16, 0)
	)
	budget_tree = ttk.Treeview(
		budget_tab,
		columns=("category", "active_months", "average", "suggested", "target", "status"),
		show="headings",
		height=18,
	)
	for column, heading, width, anchor in (
		("category", "Category", 170, "w"),
		("active_months", "Active months", 95, "center"),
		("average", "Avg. expense", 125, "e"),
		("suggested", "Suggested", 120, "e"),
		("target", "Your target", 125, "e"),
		("status", "Status", 90, "center"),
	):
		budget_tree.heading(column, text=heading)
		budget_tree.column(column, width=width, anchor=anchor)
	budget_tree.grid(row=3, column=0, columnspan=4, sticky="nsew", pady=(14, 0))
	budget_chart_data = []
	budget_chart = tk.Canvas(
		budget_tab,
		width=360,
		height=420,
		background=COLORS["surface"],
		highlightthickness=0,
	)
	budget_chart.grid(row=3, column=4, sticky="nsew", padx=(18, 0), pady=(14, 0))
	budget_tab.rowconfigure(3, weight=1)
	budget_tab.columnconfigure(0, weight=1)
	budget_tab.columnconfigure(4, weight=1)
	budget_chart.bind(
		"<Configure>",
		lambda _event: draw_category_chart(budget_chart, budget_chart_data),
	)
	ttk.Label(
		budget_tab,
		text="A budget is a guide, not a grade. Adjust targets to fit your priorities.",
		style="Quote.TLabel",
		wraplength=900,
	).grid(row=4, column=0, columnspan=5, sticky="w", pady=(12, 0))

	def refresh_projected_report():
		month_count, projections = get_projected_monthly_category_expenses(
			month_start_day=int(month_start_var.get())
		)
		for item in projection_tree.get_children():
			projection_tree.delete(item)

		if not month_count:
			projection_basis.set("No reportable monthly history available")
			projected_total.set("No projection available")
			projection_chart_data.clear()
			draw_category_chart(projection_chart, projection_chart_data)
			return

		projection_basis.set(
			f"Average net category spend across {month_count} months with dated transactions. "
			"Months without category activity count as zero."
		)
		grand_total_cents = 0
		projection_chart_data[:] = [
			(category, average_cents)
			for category, _active_months, _count, _history, average_cents in projections
		]
		draw_category_chart(projection_chart, projection_chart_data)
		for category, active_months, _transaction_count, history_cents, average_cents in projections:
			grand_total_cents += average_cents
			projection_tree.insert(
				"",
				"end",
				values=(
					category,
					f"{active_months} / {month_count}",
					f"{history_cents / 100:,.2f}",
					f"{average_cents / 100:,.2f}",
				),
			)
		projected_total.set(f"Projected monthly total: {grand_total_cents / 100:,.2f}")

	def refresh_budget_targets(_event=None):
		month_count, projections = get_average_monthly_category_spending(
			month_start_day=int(month_start_var.get())
		)
		for item in budget_tree.get_children():
			budget_tree.delete(item)

		buffer_percent = int(budget_buffer.get().rstrip("%"))
		budget_suggestions = {
			category: (active_months, average_cents, suggested_cents)
			for category, active_months, average_cents, suggested_cents
			in calculate_budget_targets(projections, buffer_percent)
		}
		saved_targets = get_saved_budget_targets()
		ignored_categories = get_ignored_budget_categories()
		category_names = sorted(
			set(budget_suggestions) | set(saved_targets) | ignored_categories,
			key=str.casefold,
		)

		if not month_count and not category_names:
			budget_basis.set("Import dated expenditure or add a manual category and monthly cost.")
			budget_total.set("No budget targets available")
			budget_chart_data.clear()
			draw_category_chart(budget_chart, budget_chart_data, "No budget history available")
			return

		if month_count:
			budget_basis.set(
				f"Based on {month_count} months of history. Credits and deposits are excluded; "
				f"suggestions add a {buffer_percent}% cushion to average expenditure."
			)
		else:
			budget_basis.set("No expenditure history yet. Manually entered category targets are shown.")

		budget_chart_data.clear()
		monthly_target_total = 0
		for category in category_names:
			active_months, average_cents, suggested_cents = budget_suggestions.get(
				category, (0, 0, 0)
			)
			target_cents = saved_targets.get(category, suggested_cents)
			is_ignored = category in ignored_categories
			if not is_ignored:
				monthly_target_total += target_cents
				budget_chart_data.append((category, target_cents))
			budget_tree.insert(
				"",
				"end",
				iid=f"budget:{category}",
				values=(
					category,
					f"{active_months} / {month_count}" if month_count else "Manual",
					f"{average_cents / 100:,.2f}",
					f"{suggested_cents / 100:,.2f}",
					f"{target_cents / 100:,.2f}",
					"Ignored" if is_ignored else "Included",
				),
			)
		draw_category_chart(
			budget_chart,
			budget_chart_data,
			"All categories are ignored",
		)
		budget_total.set(f"Your monthly budget total: {monthly_target_total / 100:,.2f}")
		update_ignore_button()

	budget_buffer_selector.bind("<<ComboboxSelected>>", refresh_budget_targets)

	def get_selected_budget_category():
		selection = budget_tree.selection()
		if not selection:
			messagebox.showinfo(
				"Select a category",
				"Select a category before changing its target.",
				parent=dashboard_window,
			)
			return None
		return budget_tree.item(selection[0], "values")[0]

	def edit_budget_target():
		category = get_selected_budget_category()
		if category is None:
			return

		selected_item = budget_tree.selection()[0]
		current_target = budget_tree.item(selected_item, "values")[4]
		editor = tk.Toplevel(dashboard_window)
		editor.title(f"Set {category} budget")
		editor.transient(dashboard_window)
		editor.grab_set()
		frame = ttk.Frame(editor, padding=20)
		frame.grid(sticky="nsew")
		ttk.Label(frame, text=f"Monthly target for {category}", style="Section.TLabel").grid(
			row=0, column=0, columnspan=2, sticky="w", pady=(0, 12)
		)
		ttk.Label(frame, text="Target amount").grid(row=1, column=0, sticky="w", padx=(0, 12))
		amount = tk.StringVar(value=current_target)
		entry = ttk.Entry(frame, textvariable=amount, width=20)
		entry.grid(row=1, column=1, sticky="w")
		entry.focus_set()

		def save_target():
			try:
				save_budget_target(category, amount.get())
			except (OSError, sqlite3.Error, ValueError) as error:
				messagebox.showerror("Invalid budget target", str(error), parent=editor)
				return
			editor.destroy()
			refresh_budget_targets()

		ttk.Button(frame, text="Save target", style="Primary.TButton", command=save_target).grid(
			row=2, column=1, sticky="e", pady=(14, 0)
		)

	def reset_budget_target():
		category = get_selected_budget_category()
		if category is None:
			return
		delete_budget_target(category)
		refresh_budget_targets()

	def update_ignore_button(_event=None):
		selection = budget_tree.selection()
		if not selection:
			budget_ignore_button.configure(text="Ignore selected category")
			return
		row_values = budget_tree.item(selection[0], "values")
		button_text = "Include selected category" if row_values[5] == "Ignored" else "Ignore selected category"
		budget_ignore_button.configure(text=button_text)

	def toggle_budget_category_ignored():
		category = get_selected_budget_category()
		if category is None:
			return
		selected_item = budget_tree.selection()[0]
		is_ignored = budget_tree.item(selected_item, "values")[5] == "Ignored"
		try:
			set_budget_category_ignored(category, not is_ignored)
		except (OSError, sqlite3.Error, ValueError) as error:
			messagebox.showerror("Unable to update category", str(error), parent=dashboard_window)
			return
		refresh_budget_targets()

	def add_manual_budget_category():
		category = manual_category.get().strip()
		try:
			save_budget_target(category, manual_category_target.get())
		except (OSError, sqlite3.Error, ValueError) as error:
			messagebox.showerror("Unable to add category target", str(error), parent=dashboard_window)
			return
		manual_category.set("")
		manual_category_target.set("")
		manual_category_status.set(f"Manual target saved for {category}.")
		refresh_budget_targets()

	ttk.Button(
		budget_tab,
		text="Edit selected target...",
		command=edit_budget_target,
	).grid(row=5, column=0, sticky="w", pady=(10, 0))
	ttk.Button(
		budget_tab,
		text="Reset to suggestion",
		command=reset_budget_target,
	).grid(row=5, column=1, sticky="w", padx=(8, 0), pady=(10, 0))
	budget_ignore_button = ttk.Button(
		budget_tab,
		text="Ignore selected category",
		command=toggle_budget_category_ignored,
	)
	budget_ignore_button.grid(row=5, column=2, sticky="w", padx=(8, 0), pady=(10, 0))
	budget_tree.bind("<<TreeviewSelect>>", update_ignore_button)
	manual_category = tk.StringVar()
	manual_category_target = tk.StringVar()
	ttk.Label(budget_tab, text="Add manual category").grid(
		row=6, column=0, sticky="w", pady=(14, 0)
	)
	ttk.Entry(budget_tab, textvariable=manual_category, width=24).grid(
		row=6, column=1, sticky="w", padx=(8, 0), pady=(14, 0)
	)
	ttk.Label(budget_tab, text="Monthly cost").grid(
		row=6, column=2, sticky="e", padx=(8, 0), pady=(14, 0)
	)
	tk.Entry(budget_tab, textvariable=manual_category_target, width=14).grid(
		row=6, column=3, sticky="w", padx=(8, 0), pady=(14, 0)
	)
	ttk.Button(
		budget_tab,
		text="Add / save category",
		style="Primary.TButton",
		command=add_manual_budget_category,
	).grid(row=6, column=4, sticky="w", padx=(10, 0), pady=(14, 0))
	manual_category_status = tk.StringVar()
	ttk.Label(budget_tab, textvariable=manual_category_status, style="Subtitle.TLabel").grid(
		row=7, column=0, columnspan=4, sticky="w", pady=(6, 0)
	)

	database_tab.rowconfigure(2, weight=1)
	database_tab.columnconfigure(0, weight=1)
	database_tab.columnconfigure(1, weight=1)
	ttk.Label(database_tab, text=f"Database: {DATABASE_PATH}", wraplength=900).grid(
		row=0, column=0, columnspan=4, sticky="w", pady=(0, 8)
	)
	search_var = tk.StringVar()
	ttk.Label(database_tab, text="Search transactions").grid(
		row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
	)
	ttk.Entry(database_tab, textvariable=search_var).grid(
		row=1, column=1, columnspan=2, sticky="ew", pady=(0, 8)
	)
	ttk.Button(
		database_tab,
		text="Clear",
		command=lambda: search_var.set(""),
	).grid(row=1, column=3, sticky="e", padx=(8, 0), pady=(0, 8))

	sort_state = {"column": None, "descending": False}
	heading_labels = {}
	transaction_tree = ttk.Treeview(
		database_tab,
		columns=("id", "date", "entity", "amount", "category", "category_lock", "code"),
		show="headings",
		selectmode="browse",
	)
	for column, heading, width, anchor in (
		("id", "ID", 60, "center"),
		("date", "Date", 130, "w"),
		("entity", "Entity / billing address", 280, "w"),
		("amount", "Expense", 110, "e"),
		("category", "Category", 170, "w"),
		("category_lock", "Category lock", 115, "center"),
		("code", "Transaction code", 170, "w"),
	):
		heading_labels[column] = heading
		transaction_tree.heading(
			column,
			text=heading,
			command=lambda selected_column=column: sort_transactions(selected_column),
		)
		transaction_tree.column(column, width=width, anchor=anchor)
	transaction_tree.grid(row=2, column=0, columnspan=4, sticky="nsew")
	transaction_scrollbar = ttk.Scrollbar(
		database_tab, orient="vertical", command=transaction_tree.yview
	)
	transaction_tree.configure(yscrollcommand=transaction_scrollbar.set)
	transaction_scrollbar.grid(row=2, column=4, sticky="ns")

	selected_entity = tk.StringVar(value="Select a transaction")
	bulk_category = tk.StringVar()
	transaction_records = []

	def render_transaction_tree():
		for item in transaction_tree.get_children():
			transaction_tree.delete(item)
		visible_transactions = filter_transactions(
			transaction_records,
			search_var.get(),
			sort_state["column"],
			sort_state["descending"],
		)
		for transaction in visible_transactions:
			transaction_tree.insert(
				"",
				"end",
				iid=str(transaction["id"]),
				values=(
					transaction["id"],
					transaction["transaction_date"],
					transaction["billing_address"],
					f"{transaction['total_expense_cents'] / 100:,.2f}",
					transaction["category"],
					"Protected" if transaction["category_locked"] else "Automatic",
					transaction["transaction_code"],
				),
			)
	def refresh_transaction_tree():
		transaction_records[:] = get_transactions()
		render_transaction_tree()
		categories_in_database = sorted(
			{item["category"] for item in transaction_records if item["category"]}
		)
		bulk_category_selector.configure(values=categories_in_database)

	def sort_transactions(column):
		if sort_state["column"] == column:
			sort_state["descending"] = not sort_state["descending"]
		else:
			sort_state["column"] = column
			sort_state["descending"] = False

		for key, label in heading_labels.items():
			indicator = " [DESC]" if key == column and sort_state["descending"] else " [ASC]" if key == column else ""
			transaction_tree.heading(key, text=label + indicator)
		render_transaction_tree()

	search_var.trace_add("write", lambda *_args: render_transaction_tree())

	def refresh_monthly_report(_event=None):
		month_start_day = int(month_start_var.get())
		months = get_available_months(month_start_day=month_start_day)
		month_selector.configure(values=months)
		if month_var.get() not in months:
			month_var.set(months[0] if months else "")

		for item in category_tree.get_children():
			category_tree.delete(item)
		if not month_var.get():
			monthly_total.set("No monthly data available")
			monthly_chart_data.clear()
			draw_category_chart(monthly_chart, monthly_chart_data)
			return

		category_totals = get_monthly_category_expenses(
			month_var.get(),
			month_start_day=month_start_day,
		)
		monthly_chart_data[:] = [
			(category, total_cents) for category, _count, total_cents in category_totals
		]
		draw_category_chart(monthly_chart, monthly_chart_data)
		grand_total = 0
		for category, transaction_count, total_cents in category_totals:
			grand_total += total_cents
			category_tree.insert(
				"",
				"end",
			values=(category, transaction_count, f"{total_cents / 100:,.2f}"),
			)
		monthly_total.set(f"Period total: {grand_total / 100:,.2f}")

	def refresh_period_reports(_event=None):
		refresh_monthly_report()
		refresh_yearly_report()
		refresh_projected_report()
		refresh_budget_targets()

	def get_selected_transaction():
		selection = transaction_tree.selection()
		if not selection:
			messagebox.showinfo(
				"Select a transaction",
				"Select a transaction first.",
				parent=dashboard_window,
			)
			return None
		transaction_id = int(selection[0])
		return next(
			(
				transaction
				for transaction in get_transactions()
				if transaction["id"] == transaction_id
			),
			None,
		)

	def edit_selected_transaction():
		transaction = get_selected_transaction()
		if transaction is None:
			return

		editor = tk.Toplevel(dashboard_window)
		editor.title(f"Edit transaction {transaction['id']}")
		editor.transient(dashboard_window)
		editor.grab_set()
		edit_frame = ttk.Frame(editor, padding=16)
		edit_frame.grid(sticky="nsew")
		fields = (
			("Transaction code", "transaction_code"),
			("Entity / billing address", "billing_address"),
			("Total expense", "total_expense_cents"),
			("Date", "transaction_date"),
			("Category", "category"),
		)
		entries = {}
		for row, (label, field) in enumerate(fields):
			ttk.Label(edit_frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=5)
			if field == "total_expense_cents":
				value = f"{transaction[field] / 100:.2f}"
			else:
				value = transaction[field]
			entry = ttk.Entry(edit_frame, width=48)
			entry.insert(0, value)
			entry.grid(row=row, column=1, sticky="ew", pady=5)
			entries[field] = entry
		category_protected = tk.BooleanVar(value=bool(transaction["category_locked"]))
		ttk.Checkbutton(
			edit_frame,
			text="Protect this category from bulk entity updates",
			variable=category_protected,
		).grid(row=len(fields), column=1, sticky="w", pady=(10, 0))

		def save_transaction():
			try:
				update_transaction(
					transaction["id"],
					entries["transaction_code"].get(),
					entries["billing_address"].get(),
					entries["total_expense_cents"].get(),
					entries["transaction_date"].get(),
					entries["category"].get(),
					category_protected.get(),
				)
			except (OSError, sqlite3.Error, ValueError) as error:
				messagebox.showerror("Unable to update transaction", str(error), parent=editor)
				return

			editor.destroy()
			refresh_transaction_tree()
			refresh_monthly_report()
			refresh_yearly_report()
			refresh_projected_report()
			refresh_budget_targets()

		ttk.Button(edit_frame, text="Save changes", command=save_transaction).grid(
			row=len(fields), column=1, sticky="e", pady=(12, 0)
		)

	def on_transaction_select(_event=None):
		selection = transaction_tree.selection()
		if not selection:
			selected_entity.set("Select a transaction")
			return

		# The entity is already rendered in the selected row; avoid reloading every transaction.
		row_values = transaction_tree.item(selection[0], "values")
		selected_entity.set(row_values[2] or "(no entity)")

	def apply_category_to_entity():
		transaction = get_selected_transaction()
		if transaction is None:
			return
		entity = transaction["billing_address"]
		category = bulk_category.get().strip()
		if not entity:
			messagebox.showwarning(
				"Entity is empty",
				"This transaction has no billing address/entity to match.",
				parent=dashboard_window,
			)
			return
		if not category:
			messagebox.showwarning(
				"Category required",
				"Enter or select a category first.",
				parent=dashboard_window,
			)
			return
		if not messagebox.askyesno(
			"Update matching transactions",
			f"Set every transaction for {entity!r} to category {category!r}?",
			parent=dashboard_window,
		):
			return

		try:
			updated_count = update_entity_category(entity, category)
		except (OSError, sqlite3.Error, ValueError) as error:
			messagebox.showerror("Unable to update transactions", str(error), parent=dashboard_window)
			return

		refresh_transaction_tree()
		refresh_monthly_report()
		refresh_yearly_report()
		refresh_projected_report()
		refresh_budget_targets()
		messagebox.showinfo(
			"Category updated",
			f"Updated {updated_count['updated']} transactions for {entity!r}; "
			f"left {updated_count['protected']} protected transaction(s) unchanged.",
			parent=dashboard_window,
		)

	transaction_tree.bind("<<TreeviewSelect>>", on_transaction_select)
	transaction_tree.bind("<Double-1>", lambda _event: edit_selected_transaction())
	ttk.Button(database_tab, text="Edit selected transaction...", command=edit_selected_transaction).grid(
		row=3, column=0, sticky="w", pady=(10, 8)
	)
	ttk.Label(database_tab, text="Apply category to every transaction for entity:").grid(
		row=4, column=0, sticky="w"
	)
	ttk.Label(database_tab, textvariable=selected_entity, wraplength=260, style="Subtitle.TLabel").grid(
		row=5, column=0, sticky="w", pady=(4, 0)
	)
	bulk_category_selector = ttk.Combobox(
		database_tab, textvariable=bulk_category, width=32
	)
	bulk_category_selector.grid(row=4, column=1, sticky="w", padx=(8, 0))
	ttk.Button(
		database_tab,
		text="Apply to entity",
		command=apply_category_to_entity,
	).grid(row=4, column=2, sticky="w", padx=(8, 0))

	month_selector.bind("<<ComboboxSelected>>", refresh_monthly_report)
	year_selector.bind("<<ComboboxSelected>>", refresh_yearly_report)
	month_start_selector.bind("<<ComboboxSelected>>", refresh_period_reports)
	refresh_transaction_tree()
	refresh_monthly_report()
	refresh_yearly_report()
	refresh_projected_report()
	refresh_budget_targets()

	def close_dashboard():
		global dashboard_window
		dashboard_window.destroy()
		dashboard_window = None

	dashboard_window.protocol("WM_DELETE_WINDOW", close_dashboard)


ttk.Button(
	welcome_frame,
	text="Open budget reports",
	command=open_dashboard,
	style="Primary.TButton",
).grid(row=7, column=0, sticky="w", pady=(8, 0))

window.mainloop()