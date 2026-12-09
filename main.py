"""
main.py
-------
CyberGuard Analyzer - a Tkinter desktop app that compares THREE sources of
cybercrime information on the same time axis (2020-2025):
  1) Kaggle "Cyber Security Attacks" dataset (synthetic, extended to 2025)
  2) Official FBI IC3 statistics (complaints and losses)
  3) Cybercrime news scraped from the web with BeautifulSoup

Run:  python main.py

Structure
  main.py          -> Tkinter GUI (this file)
  data_manager.py  -> loading, cleaning, filtering, statistics, export (Pandas/NumPy/Regex)
  charts.py        -> Matplotlib chart functions
  comparison.py    -> combines the 3 sources, correlations, findings
  scraper.py       -> web scraping (requests + BeautifulSoup)
  data/            -> CSV files (dataset, official stats, news cache)
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import matplotlib
matplotlib.use("TkAgg")  # tell Matplotlib to draw inside Tkinter
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from data_manager import DataManager, is_valid_ip, is_partial_ip
import charts
import scraper
from comparison import Comparison, YEARS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "cyber_attacks_2020_2025.csv")
MAX_TABLE_ROWS = 500  # showing 10,000 rows in a Treeview is slow, so we limit it

TABLE_COLUMNS = ["Timestamp", "Source IP Address", "Destination IP Address",
                 "Protocol", "Attack Type", "Severity Level", "Action Taken",
                 "Anomaly Scores", "Risk Score", "Data Source"]


class CyberGuardApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CyberGuard Analyzer - Cyber Security Attacks Explorer")
        self.geometry("1250x780")
        self.minsize(1050, 650)

        try:
            self.data = DataManager(DATA_FILE)
            self.comparison = Comparison(self.data.df)
        except FileNotFoundError:
            messagebox.showerror("Data not found", f"Could not find:\n{DATA_FILE}")
            self.destroy()
            return

        self._setup_style()
        self._build_menu()
        self._build_filter_bar()
        self._build_tabs()
        self._build_status_bar()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.refresh_all()

    # ================================================================ layout
    def _setup_style(self):
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Helvetica", 16, "bold"))
        style.configure("CardValue.TLabel", font=("Helvetica", 18, "bold"), foreground="#2a6fdb")
        style.configure("CardName.TLabel", font=("Helvetica", 10), foreground="#555555")
        style.configure("Treeview", rowheight=22)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))

    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open CSV...", command=self.open_csv)
        file_menu.add_command(label="Export filtered data to Excel...", command=self.export_excel)
        file_menu.add_command(label="Export filtered data to CSV...", command=self.export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_close)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    def _build_filter_bar(self):
        """Filters at the top of the window. They affect every tab."""
        bar = ttk.LabelFrame(self, text="Filters", padding=8)
        bar.pack(fill="x", padx=10, pady=(10, 5))

        self.filter_vars = {}
        filters = [
            ("Attack Type", "attack_type", self.data.unique_values("Attack Type")),
            ("Severity", "severity", ["Low", "Medium", "High"]),
            ("Protocol", "protocol", self.data.unique_values("Protocol")),
            ("Action", "action", self.data.unique_values("Action Taken")),
            ("Year", "year", [str(y) for y in self.data.unique_values("Year")]),
        ]
        for col, (label, key, values) in enumerate(filters):
            ttk.Label(bar, text=label).grid(row=0, column=col, sticky="w", padx=4)
            var = tk.StringVar(value="All")
            box = ttk.Combobox(bar, textvariable=var, values=["All"] + values,
                               state="readonly", width=12)
            box.grid(row=1, column=col, padx=4)
            self.filter_vars[key] = var

        col = len(filters)
        ttk.Label(bar, text="IP starts with").grid(row=0, column=col, sticky="w", padx=4)
        self.ip_filter_var = tk.StringVar()
        ip_entry = ttk.Entry(bar, textvariable=self.ip_filter_var, width=16)
        ip_entry.grid(row=1, column=col, padx=4)
        ip_entry.bind("<Return>", lambda e: self.refresh_all())

        ttk.Label(bar, text="Min risk score").grid(row=0, column=col + 1, sticky="w", padx=4)
        self.min_risk_var = tk.IntVar(value=0)
        risk_frame = ttk.Frame(bar)
        risk_frame.grid(row=1, column=col + 1, padx=4)
        ttk.Scale(risk_frame, from_=0, to=100, variable=self.min_risk_var, length=110,
                  command=lambda v: self.min_risk_var.set(int(float(v)))).pack(side="left")
        ttk.Label(risk_frame, textvariable=self.min_risk_var, width=3).pack(side="left")

        ttk.Button(bar, text="Apply", command=self.refresh_all).grid(row=1, column=col + 2, padx=(12, 4))
        ttk.Button(bar, text="Reset", command=self.reset_filters).grid(row=1, column=col + 3, padx=4)

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=5)

        self.tab_dashboard = ttk.Frame(self.notebook, padding=10)
        self.tab_explorer = ttk.Frame(self.notebook, padding=10)
        self.tab_charts = ttk.Frame(self.notebook, padding=10)
        self.tab_ip = ttk.Frame(self.notebook, padding=10)
        self.tab_risk = ttk.Frame(self.notebook, padding=10)
        self.tab_compare = ttk.Frame(self.notebook, padding=10)
        self.tab_news = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_dashboard, text="  Dashboard  ")
        self.notebook.add(self.tab_explorer, text="  Data Explorer  ")
        self.notebook.add(self.tab_charts, text="  Charts  ")
        self.notebook.add(self.tab_ip, text="  IP Lookup  ")
        self.notebook.add(self.tab_risk, text="  Top Risks  ")
        self.notebook.add(self.tab_compare, text="  3-Source Comparison  ")
        self.notebook.add(self.tab_news, text="  News Headlines  ")

        self._build_dashboard_tab()
        self._build_explorer_tab()
        self._build_charts_tab()
        self._build_ip_tab()
        self._build_risk_tab()
        self._build_compare_tab()
        self._build_news_tab()

    def _build_status_bar(self):
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w",
                  padding=(8, 2)).pack(fill="x", side="bottom")

    # ---------------------------------------------------------- dashboard
    def _build_dashboard_tab(self):
        ttk.Label(self.tab_dashboard, text="Security Overview", style="Title.TLabel").pack(anchor="w")
        self.date_range_var = tk.StringVar()
        ttk.Label(self.tab_dashboard, textvariable=self.date_range_var).pack(anchor="w", pady=(0, 8))

        cards = ttk.Frame(self.tab_dashboard)
        cards.pack(fill="x")
        self.card_vars = {}
        card_defs = [
            ("total", "Total Attacks"), ("high_pct", "High Severity"),
            ("blocked_pct", "Blocked"), ("ignored_pct", "Ignored"),
            ("mean_anomaly", "Avg Anomaly Score"), ("mean_risk", "Avg Risk Score"),
            ("most_common_attack", "Most Common Attack"), ("unique_sources", "Unique Source IPs"),
        ]
        for i, (key, name) in enumerate(card_defs):
            card = ttk.Frame(cards, padding=10, relief="groove", borderwidth=2)
            card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=5, pady=5)
            var = tk.StringVar(value="-")
            ttk.Label(card, textvariable=var, style="CardValue.TLabel").pack()
            ttk.Label(card, text=name, style="CardName.TLabel").pack()
            self.card_vars[key] = var
        for c in range(4):
            cards.columnconfigure(c, weight=1)

        self.dash_fig = Figure(figsize=(10, 3.6), dpi=90)
        self.dash_canvas = FigureCanvasTkAgg(self.dash_fig, master=self.tab_dashboard)
        self.dash_canvas.get_tk_widget().pack(fill="both", expand=True, pady=(10, 0))

    # ----------------------------------------------------------- explorer
    def _build_explorer_tab(self):
        top = ttk.Frame(self.tab_explorer)
        top.pack(fill="x", pady=(0, 6))
        self.explorer_info_var = tk.StringVar()
        ttk.Label(top, textvariable=self.explorer_info_var).pack(side="left")
        ttk.Button(top, text="Export to CSV", command=self.export_csv).pack(side="right", padx=4)
        ttk.Button(top, text="Export to Excel", command=self.export_excel).pack(side="right", padx=4)

        self.tree = self._make_table(self.tab_explorer, TABLE_COLUMNS)
        self.tree.bind("<Double-1>", self.show_record_details)
        ttk.Label(self.tab_explorer, text="Tip: click a column header to sort, double-click a row to see all details.",
                  foreground="gray").pack(anchor="w", pady=(4, 0))

    def _make_table(self, parent, columns, height=18):
        """Create a Treeview table with scrollbars."""
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        for col in columns:
            tree.heading(col, text=col, command=lambda c=col, t=tree: self.sort_table(t, c, False))
            tree.column(col, width=130, anchor="center")
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree

    # ------------------------------------------------------------- charts
    def _build_charts_tab(self):
        controls = ttk.Frame(self.tab_charts)
        controls.pack(fill="x", pady=(0, 6))
        ttk.Label(controls, text="Choose a chart:").pack(side="left")
        self.chart_var = tk.StringVar(value=list(charts.CHARTS)[0])
        chart_box = ttk.Combobox(controls, textvariable=self.chart_var, values=list(charts.CHARTS),
                                 state="readonly", width=30)
        chart_box.pack(side="left", padx=6)
        chart_box.bind("<<ComboboxSelected>>", lambda e: self.draw_selected_chart())
        ttk.Button(controls, text="Save chart as PNG", command=self.save_chart).pack(side="right")

        self.chart_fig = Figure(figsize=(10, 5.5), dpi=90)
        self.chart_canvas = FigureCanvasTkAgg(self.chart_fig, master=self.tab_charts)
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)

    # ---------------------------------------------------------- IP lookup
    def _build_ip_tab(self):
        ttk.Label(self.tab_ip, text="IP Address Lookup", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.tab_ip, text="Enter a full IPv4 address (validated with Regex). "
                                    "Example from the data is filled in.").pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(self.tab_ip)
        row.pack(fill="x")
        self.ip_lookup_var = tk.StringVar(value=self.data.df["Source IP Address"].iloc[0])
        entry = ttk.Entry(row, textvariable=self.ip_lookup_var, width=25)
        entry.pack(side="left")
        entry.bind("<Return>", lambda e: self.lookup_ip())
        ttk.Button(row, text="Search", command=self.lookup_ip).pack(side="left", padx=6)
        ttk.Button(row, text="Random IP", command=self.random_ip).pack(side="left")

        self.ip_result_var = tk.StringVar()
        ttk.Label(self.tab_ip, textvariable=self.ip_result_var, justify="left",
                  font=("Courier", 11)).pack(anchor="w", pady=10)
        self.ip_tree = self._make_table(self.tab_ip, TABLE_COLUMNS, height=10)

    # ---------------------------------------------------------- top risks
    def _build_risk_tab(self):
        ttk.Label(self.tab_risk, text="Top 20 Highest-Risk Attacks", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.tab_risk, justify="left", text=(
            "Risk Score (0-100) is calculated with NumPy for every record:\n"
            "   40% x Severity (Low=1, Medium=2, High=3, divided by 3)\n"
            "+ 40% x Anomaly Score / 100\n"
            "+ 20% if the attack was Ignored (not blocked or logged)")).pack(anchor="w", pady=(0, 8))
        self.risk_tree = self._make_table(self.tab_risk, TABLE_COLUMNS + ["Browser", "OS", "State"])

    # ------------------------------------------------- 3-source comparison
    def _build_compare_tab(self):
        top = ttk.Frame(self.tab_compare)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Chart:").pack(side="left")
        self.compare_chart_var = tk.StringVar(value=list(charts.COMPARISON_CHARTS)[0])
        box = ttk.Combobox(top, textvariable=self.compare_chart_var, state="readonly", width=36,
                           values=list(charts.COMPARISON_CHARTS))
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.draw_compare_chart())
        ttk.Button(top, text="Update news from web", command=self.update_news).pack(side="right", padx=4)
        ttk.Button(top, text="Export comparison to Excel", command=self.export_comparison).pack(side="right", padx=4)
        ttk.Button(top, text="Save chart as PNG", command=self.save_compare_chart).pack(side="right", padx=4)

        body = ttk.PanedWindow(self.tab_compare, orient="horizontal")
        body.pack(fill="both", expand=True)
        chart_frame = ttk.Frame(body)
        text_frame = ttk.LabelFrame(body, text="Findings (generated from the data)", padding=4)
        body.add(chart_frame, weight=3)
        body.add(text_frame, weight=2)

        self.compare_fig = Figure(figsize=(7, 5), dpi=90)
        self.compare_canvas = FigureCanvasTkAgg(self.compare_fig, master=chart_frame)
        self.compare_canvas.get_tk_widget().pack(fill="both", expand=True)

        self.findings_text = tk.Text(text_frame, wrap="none", font=("Courier", 9), width=60)
        scroll = ttk.Scrollbar(text_frame, orient="vertical", command=self.findings_text.yview)
        xscroll = ttk.Scrollbar(text_frame, orient="horizontal", command=self.findings_text.xview)
        self.findings_text.configure(yscrollcommand=scroll.set, xscrollcommand=xscroll.set)
        scroll.pack(side="right", fill="y")
        xscroll.pack(side="bottom", fill="x")
        self.findings_text.pack(fill="both", expand=True)
        self.refresh_comparison()

    def refresh_comparison(self):
        self.findings_text.configure(state="normal")
        self.findings_text.delete("1.0", "end")
        self.findings_text.insert("end", self.comparison.findings())
        self.findings_text.insert("end", "\n\nYEARLY TABLE\n")
        self.findings_text.insert("end", self.comparison.table.iloc[:, :5].to_string())
        self.findings_text.configure(state="disabled")
        self.draw_compare_chart()

    def draw_compare_chart(self):
        self.compare_fig.clear()
        ax = self.compare_fig.add_subplot(1, 1, 1)
        charts.COMPARISON_CHARTS[self.compare_chart_var.get()](ax, self.comparison)
        self.compare_fig.tight_layout()
        self.compare_canvas.draw()

    def save_compare_chart(self):
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")],
                                            initialfile=self.compare_chart_var.get().replace(" ", "_") + ".png")
        if path:
            self.compare_fig.savefig(path, dpi=150)
            self.status_var.set(f"Chart saved: {path}")

    def export_comparison(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel file", "*.xlsx")],
                                            initialfile="three_source_comparison.xlsx")
        if not path:
            return
        import pandas as pd
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            self.comparison.table.to_excel(writer, sheet_name="Yearly Table")
            self.comparison.index_table().to_excel(writer, sheet_name="Index 2020=100")
            self.comparison.correlations().to_excel(writer, sheet_name="Correlations")
            self.comparison.share_comparison().to_excel(writer, sheet_name="Attack Mix")
            self.comparison.official.to_excel(writer, sheet_name="Official IC3", index=False)
            self.comparison.headlines.to_excel(writer, sheet_name="News Headlines", index=False)
            self.comparison.wiki.to_excel(writer, sheet_name="News Breaches", index=False)
        self.status_var.set(f"Comparison exported: {path}")
        messagebox.showinfo("Exported", f"Comparison workbook saved to:\n{path}")

    def update_news(self):
        """Run the BeautifulSoup scraper in a background thread so the window does not freeze."""
        if not messagebox.askyesno("Update news", "Download the latest news data from\n"
                                                  "thehackernews.com and wikipedia.org?\n"
                                                  "(about 25 pages, ~30 seconds)"):
            return

        def progress(text):
            self.after(0, lambda: self.status_var.set(text))

        def worker():
            try:
                n_headlines, n_wiki = scraper.update_all(progress=progress)
                self.after(0, lambda: self._news_updated(n_headlines, n_wiki))
            except Exception as error:
                self.after(0, lambda: messagebox.showerror(
                    "Update failed", f"Could not download the news (cached data is kept).\n\n{error}"))
                self.after(0, lambda: self.status_var.set("News update failed - using cached data"))

        threading.Thread(target=worker, daemon=True).start()

    def _news_updated(self, n_headlines, n_wiki):
        self.comparison.reload()
        self.refresh_comparison()
        self.fill_news_table()
        self.status_var.set(f"News updated: {n_headlines} headlines, {n_wiki} breach records")
        messagebox.showinfo("Done", f"Downloaded {n_headlines} headlines and {n_wiki} breach records.")

    # ------------------------------------------------------- news headlines
    def _build_news_tab(self):
        top = ttk.Frame(self.tab_news)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Category:").pack(side="left")
        self.news_cat_var = tk.StringVar(value="All")
        cat_box = ttk.Combobox(top, textvariable=self.news_cat_var, state="readonly", width=12,
                               values=["All", "Intrusion", "Malware", "DDoS", "Other"])
        cat_box.pack(side="left", padx=6)
        cat_box.bind("<<ComboboxSelected>>", lambda e: self.fill_news_table())
        ttk.Label(top, text="Year:").pack(side="left")
        self.news_year_var = tk.StringVar(value="All")
        year_box = ttk.Combobox(top, textvariable=self.news_year_var, state="readonly", width=8,
                                values=["All"] + [str(y) for y in YEARS])
        year_box.pack(side="left", padx=6)
        year_box.bind("<<ComboboxSelected>>", lambda e: self.fill_news_table())
        ttk.Label(top, text="Regex search:").pack(side="left", padx=(12, 0))
        self.news_search_var = tk.StringVar()
        entry = ttk.Entry(top, textvariable=self.news_search_var, width=28)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.fill_news_table())
        ttk.Button(top, text="Search", command=self.fill_news_table).pack(side="left")
        self.news_info_var = tk.StringVar()
        ttk.Label(top, textvariable=self.news_info_var).pack(side="right")

        frame = ttk.Frame(self.tab_news)
        frame.pack(fill="both", expand=True)
        columns = ["Date", "Category", "Headline"]
        self.news_tree = ttk.Treeview(frame, columns=columns, show="headings")
        for col, width in zip(columns, [100, 100, 850]):
            self.news_tree.heading(col, text=col, command=lambda c=col: self.sort_table(self.news_tree, c, False))
            self.news_tree.column(col, width=width, anchor="w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.news_tree.yview)
        self.news_tree.configure(yscrollcommand=scroll.set)
        self.news_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        ttk.Label(self.tab_news, foreground="gray", text=(
            "Headlines scraped from thehackernews.com with BeautifulSoup; categories assigned with Regex "
            "rules (comparison.py). Example regex: ransom|wiper   or   ^New")).pack(anchor="w", pady=(4, 0))
        self.fill_news_table()

    def fill_news_table(self):
        import re
        news = self.comparison.headlines
        if self.news_cat_var.get() != "All":
            news = news[news["Category"] == self.news_cat_var.get()]
        if self.news_year_var.get() != "All":
            news = news[news["Year"] == int(self.news_year_var.get())]
        pattern = self.news_search_var.get().strip()
        if pattern:
            try:
                re.compile(pattern)
            except re.error as error:
                messagebox.showerror("Invalid regex", f"'{pattern}' is not a valid regular expression:\n{error}")
                return
            news = news[news["Headline"].str.contains(pattern, case=False, regex=True)]
        self.news_tree.delete(*self.news_tree.get_children())
        for _, row in news.sort_values("Date", ascending=False).iterrows():
            self.news_tree.insert("", "end", values=(row["Date"], row["Category"], row["Headline"]))
        self.news_info_var.set(f"{len(news)} headlines")

    # ============================================================ actions
    def current_filters(self):
        values = {key: var.get() for key, var in self.filter_vars.items()}
        values["ip_text"] = self.ip_filter_var.get()
        values["min_risk"] = self.min_risk_var.get()
        return values

    def refresh_all(self):
        """Apply the filters and redraw every tab."""
        ip_text = self.ip_filter_var.get().strip()
        if ip_text and not is_partial_ip(ip_text):
            messagebox.showwarning("Invalid IP", "IP filter may only contain digits and dots,\n"
                                                 "for example: 192.168 or 10.0.0.")
            return

        filtered = self.data.apply_filters(**self.current_filters())
        self.update_dashboard(filtered)
        self.fill_table(self.tree, filtered, TABLE_COLUMNS, MAX_TABLE_ROWS)
        shown = min(len(filtered), MAX_TABLE_ROWS)
        self.explorer_info_var.set(f"{len(filtered):,} matching records (showing first {shown})")
        self.fill_table(self.risk_tree, self.data.top_risky(20, filtered),
                        TABLE_COLUMNS + ["Browser", "OS", "State"])
        self.draw_selected_chart()
        self.status_var.set(f"Filter applied: {len(filtered):,} of {len(self.data.df):,} records")

    def reset_filters(self):
        for var in self.filter_vars.values():
            var.set("All")
        self.ip_filter_var.set("")
        self.min_risk_var.set(0)
        self.refresh_all()

    def update_dashboard(self, data):
        stats = self.data.summary(data)
        if stats is None:
            for var in self.card_vars.values():
                var.set("-")
            self.date_range_var.set("No records match the current filter.")
        else:
            self.date_range_var.set(f"Date range: {stats['date_range']}")
            self.card_vars["total"].set(f"{stats['total']:,}")
            self.card_vars["high_pct"].set(f"{stats['high_pct']:.1f}%")
            self.card_vars["blocked_pct"].set(f"{stats['blocked_pct']:.1f}%")
            self.card_vars["ignored_pct"].set(f"{stats['ignored_pct']:.1f}%")
            self.card_vars["mean_anomaly"].set(f"{stats['mean_anomaly']:.1f}")
            self.card_vars["mean_risk"].set(f"{stats['mean_risk']:.1f}")
            self.card_vars["most_common_attack"].set(stats["most_common_attack"])
            self.card_vars["unique_sources"].set(f"{stats['unique_sources']:,}")

        self.dash_fig.clear()
        ax1 = self.dash_fig.add_subplot(1, 3, 1)
        ax2 = self.dash_fig.add_subplot(1, 3, 2)
        ax3 = self.dash_fig.add_subplot(1, 3, 3)
        charts.attack_type_bar(ax1, data)
        charts.severity_pie(ax2, data)
        charts.protocol_action_stacked(ax3, data)
        self.dash_fig.tight_layout()
        self.dash_canvas.draw()

    def fill_table(self, tree, data, columns, limit=None):
        tree.delete(*tree.get_children())
        rows = data if limit is None else data.head(limit)
        for idx, row in rows.iterrows():
            values = [row[c].strftime("%Y-%m-%d %H:%M") if c == "Timestamp" else row[c] for c in columns]
            tree.insert("", "end", iid=str(idx), values=values)

    def sort_table(self, tree, column, reverse):
        """Sort a Treeview when its column header is clicked."""
        items = [(tree.set(k, column), k) for k in tree.get_children("")]
        try:
            items.sort(key=lambda t: float(t[0]), reverse=reverse)
        except ValueError:
            items.sort(key=lambda t: t[0], reverse=reverse)
        for index, (_, k) in enumerate(items):
            tree.move(k, "", index)
        tree.heading(column, command=lambda: self.sort_table(tree, column, not reverse))

    def show_record_details(self, event):
        selected = self.tree.focus()
        if not selected:
            return
        record = self.data.df.loc[int(selected)]
        window = tk.Toplevel(self)
        window.title("Attack Record Details")
        window.geometry("620x560")
        text = tk.Text(window, wrap="word", font=("Courier", 10), padx=10, pady=10)
        text.pack(fill="both", expand=True)
        for column, value in record.items():
            text.insert("end", f"{column:<24}: {value}\n")
        text.configure(state="disabled")
        ttk.Button(window, text="Close", command=window.destroy).pack(pady=6)

    def draw_selected_chart(self):
        self.chart_fig.clear()
        ax = self.chart_fig.add_subplot(1, 1, 1)
        draw_function = charts.CHARTS[self.chart_var.get()]
        draw_function(ax, self.data.filtered)
        self.chart_fig.tight_layout()
        self.chart_canvas.draw()

    def save_chart(self):
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")],
                                            initialfile=self.chart_var.get().replace(" ", "_") + ".png")
        if path:
            self.chart_fig.savefig(path, dpi=150)
            self.status_var.set(f"Chart saved: {path}")
            messagebox.showinfo("Saved", f"Chart saved to:\n{path}")

    def lookup_ip(self):
        ip = self.ip_lookup_var.get().strip()
        if not is_valid_ip(ip):
            messagebox.showerror("Invalid IP", f"'{ip}' is not a valid IPv4 address.\n"
                                               "Correct format: 0-255.0-255.0-255.0-255")
            return
        records = self.data.lookup_ip(ip)
        self.fill_table(self.ip_tree, records, TABLE_COLUMNS)
        if records.empty:
            self.ip_result_var.set(f"No attacks found for {ip}.")
        else:
            as_source = (records["Source IP Address"] == ip).sum()
            self.ip_result_var.set(
                f"IP {ip}\n"
                f"  Records found : {len(records)}  (as source: {as_source}, as destination: {len(records) - as_source})\n"
                f"  Attack types  : {', '.join(records['Attack Type'].unique())}\n"
                f"  Max risk score: {records['Risk Score'].max()}")
        self.status_var.set(f"IP lookup for {ip}: {len(records)} record(s)")

    def random_ip(self):
        self.ip_lookup_var.set(self.data.df["Source IP Address"].sample(1).iloc[0])
        self.lookup_ip()

    def export_excel(self):
        if self.data.filtered.empty:
            messagebox.showwarning("Nothing to export", "No records match the current filter.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel file", "*.xlsx")],
                                            initialfile="cyber_attack_report.xlsx")
        if path:
            self.data.export_to_excel(path)
            self.status_var.set(f"Excel report saved: {path}")
            messagebox.showinfo("Exported", f"{len(self.data.filtered):,} records and summary sheets saved to:\n{path}")

    def export_csv(self):
        if self.data.filtered.empty:
            messagebox.showwarning("Nothing to export", "No records match the current filter.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV file", "*.csv")],
                                            initialfile="filtered_attacks.csv")
        if path:
            self.data.export_to_csv(path)
            self.status_var.set(f"CSV saved: {path}")
            messagebox.showinfo("Exported", f"Saved to:\n{path}")

    def open_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV file", "*.csv")])
        if not path:
            return
        try:
            self.data = DataManager(path)
            self.comparison = Comparison(self.data.df)
        except Exception as error:  # wrong file / missing columns
            messagebox.showerror("Could not load file", f"This file has a different format.\n\n{error}")
            return
        self.reset_filters()
        self.refresh_comparison()
        self.fill_news_table()
        self.status_var.set(f"Loaded {len(self.data.df):,} records from {os.path.basename(path)}")

    def show_about(self):
        messagebox.showinfo("About CyberGuard Analyzer",
                            "CyberGuard Analyzer\n\n"
                            "Visual Programming course project.\n"
                            "Compares three sources on cybercrime (2020-2025):\n"
                            " - Kaggle 'Cyber Security Attacks' dataset (synthetic)\n"
                            " - Official FBI IC3 statistics\n"
                            " - News scraped with BeautifulSoup\n\n"
                            "Tkinter, Pandas, NumPy, Matplotlib, Regex, Excel, Web Scraping.")

    def on_close(self):
        if messagebox.askokcancel("Exit", "Do you want to close CyberGuard Analyzer?"):
            self.destroy()


if __name__ == "__main__":
    app = CyberGuardApp()
    app.mainloop()
