"""
main.py
-------
CyberGuard Analyzer - Tkinter desktop application.

Question of the project:
  Did hacking / cybercrime grow together with the spread of AI, and does the
  healthcare sector follow the national cybercrime trend?

Sources compared on the same time axis:
  1) HHS Breach Portal  - real U.S. healthcare data breaches (main dataset)
  2) FBI IC3            - official internet-crime complaints and losses
  3) 10 news websites   - cybercrime / AI headlines 2020-2025 (scraper.py, BeautifulSoup)
  4) AI adoption        - McKinsey Global Survey on AI

Run:  python main.py

Files
  main.py          -> Tkinter GUI (this file)
  data_manager.py  -> HHS data: loading, cleaning, filtering, statistics, export
  comparison.py    -> combines all sources, correlations, regression, findings
  charts.py        -> Matplotlib charts
  scraper.py       -> web scraping (requests + BeautifulSoup)
  prepare_hhs.py   -> joins the two HHS CSV downloads into data/hhs_breaches.csv
"""

import os
import re
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd

from data_manager import DataManager, is_valid_regex
from comparison import Comparison, YEARS as NEWS_YEARS
import charts
import scraper

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "hhs_breaches.csv")
MAX_TABLE_ROWS = 1000

TABLE_COLUMNS = ["Breach Submission Date", "Name of Covered Entity", "State", "Covered Entity Type",
                 "Individuals Affected", "Breach Category", "Location of Breached Information"]
COLUMN_WIDTHS = [110, 300, 60, 150, 120, 160, 220]


class CyberGuardApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CyberGuard Analyzer - Healthcare Breaches, Cybercrime & AI")
        self.geometry("1280x800")
        self.minsize(1080, 680)

        try:
            self.data = DataManager(DATA_FILE)
            self.comparison = Comparison(self.data)
        except FileNotFoundError as error:
            messagebox.showerror("Data not found", f"Could not find a data file:\n{error}\n\n"
                                                   "Run 'python prepare_hhs.py' first.")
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
        style.configure("CardValue.TLabel", font=("Helvetica", 17, "bold"), foreground="#2a6fdb")
        style.configure("CardName.TLabel", font=("Helvetica", 10), foreground="#555555")
        style.configure("Treeview", rowheight=22)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))

    def _build_menu(self):
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Export filtered breaches to Excel...", command=self.export_excel)
        file_menu.add_command(label="Export filtered breaches to CSV...", command=self.export_csv)
        file_menu.add_command(label="Export comparison workbook...", command=self.export_comparison)
        file_menu.add_separator()
        file_menu.add_command(label="Update news from web", command=self.update_news)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_close)
        menubar.add_cascade(label="File", menu=file_menu)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.config(menu=menubar)

    def _build_filter_bar(self):
        bar = ttk.LabelFrame(self, text="Filters (HHS breaches)", padding=8)
        bar.pack(fill="x", padx=10, pady=(10, 5))
        self.filter_vars = {}
        locations = ["Email", "Network Server", "Paper/Films", "Laptop", "Desktop Computer",
                     "Electronic Medical Record", "Other Portable Electronic Device", "Other"]
        filters = [
            ("Breach type", "category", self.data.unique_values("Breach Category"), 18),
            ("Organisation", "entity_type", self.data.unique_values("Covered Entity Type"), 16),
            ("State", "state", self.data.unique_values("State"), 6),
            ("Data location", "location", locations, 16),
            ("Year", "year", [str(y) for y in self.data.unique_values("Year")], 7),
        ]
        for col, (label, key, values, width) in enumerate(filters):
            ttk.Label(bar, text=label).grid(row=0, column=col, sticky="w", padx=4)
            var = tk.StringVar(value="All")
            ttk.Combobox(bar, textvariable=var, values=["All"] + values, state="readonly",
                         width=width).grid(row=1, column=col, padx=4)
            self.filter_vars[key] = var

        col = len(filters)
        ttk.Label(bar, text="Min. people affected").grid(row=0, column=col, sticky="w", padx=4)
        self.min_affected_var = tk.StringVar(value="0")
        ttk.Combobox(bar, textvariable=self.min_affected_var, state="readonly", width=10,
                     values=["0", "10000", "100000", "1000000"]).grid(row=1, column=col, padx=4)

        ttk.Label(bar, text="Name (regex)").grid(row=0, column=col + 1, sticky="w", padx=4)
        self.name_var = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.name_var, width=16)
        entry.grid(row=1, column=col + 1, padx=4)
        entry.bind("<Return>", lambda e: self.refresh_all())

        ttk.Button(bar, text="Apply", command=self.refresh_all).grid(row=1, column=col + 2, padx=(10, 4))
        ttk.Button(bar, text="Reset", command=self.reset_filters).grid(row=1, column=col + 3, padx=4)

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=5)
        self.tabs = {}
        for name in ["Dashboard", "Breach Explorer", "Charts", "News Sites", "Source Comparison",
                     "AI & Cybercrime", "Headlines"]:
            frame = ttk.Frame(self.notebook, padding=10)
            self.notebook.add(frame, text=f"  {name}  ")
            self.tabs[name] = frame
        self._build_dashboard_tab()
        self._build_explorer_tab()
        self._build_charts_tab()
        self._build_analysis_tab("News Sites", charts.NEWS_CHARTS, "news")
        self._build_analysis_tab("Source Comparison", charts.COMPARISON_CHARTS, "compare")
        self._build_analysis_tab("AI & Cybercrime", charts.AI_CHARTS, "ai")
        self._build_news_tab()

    def _build_status_bar(self):
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w",
                  padding=(8, 2)).pack(fill="x", side="bottom")

    # ---------------------------------------------------------- dashboard
    def _build_dashboard_tab(self):
        tab = self.tabs["Dashboard"]
        ttk.Label(tab, text="U.S. Healthcare Data Breaches (HHS Breach Portal)", style="Title.TLabel").pack(anchor="w")
        self.date_range_var = tk.StringVar()
        ttk.Label(tab, textvariable=self.date_range_var).pack(anchor="w", pady=(0, 6))

        cards = ttk.Frame(tab)
        cards.pack(fill="x")
        self.card_vars = {}
        card_defs = [("total", "Reported Breaches"), ("total_affected", "People Affected"),
                     ("cyber_pct", "Hacking / IT Incidents"), ("physical_pct", "Theft / Loss / Disposal"),
                     ("median_affected", "Median Breach Size"), ("top_state", "Most Breaches (State)"),
                     ("top_location", "Most Common Data Location"), ("largest", "Largest Breach")]
        for i, (key, name) in enumerate(card_defs):
            card = ttk.Frame(cards, padding=8, relief="groove", borderwidth=2)
            card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=5, pady=4)
            var = tk.StringVar(value="-")
            ttk.Label(card, textvariable=var, style="CardValue.TLabel").pack()
            ttk.Label(card, text=name, style="CardName.TLabel").pack()
            self.card_vars[key] = var
        for c in range(4):
            cards.columnconfigure(c, weight=1)

        self.dash_fig = Figure(figsize=(10, 3.4), dpi=90)
        self.dash_canvas = FigureCanvasTkAgg(self.dash_fig, master=tab)
        self.dash_canvas.get_tk_widget().pack(fill="both", expand=True, pady=(8, 0))

    # ----------------------------------------------------------- explorer
    def _build_explorer_tab(self):
        tab = self.tabs["Breach Explorer"]
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, 6))
        self.explorer_info_var = tk.StringVar()
        ttk.Label(top, textvariable=self.explorer_info_var).pack(side="left")
        ttk.Button(top, text="Export to CSV", command=self.export_csv).pack(side="right", padx=4)
        ttk.Button(top, text="Export to Excel", command=self.export_excel).pack(side="right", padx=4)
        ttk.Button(top, text="Show 20 largest", command=self.show_largest).pack(side="right", padx=4)
        self.tree = self._make_table(tab, TABLE_COLUMNS, COLUMN_WIDTHS)
        self.tree.bind("<Double-1>", self.show_record_details)
        ttk.Label(tab, foreground="gray", text="Tip: click a column header to sort, "
                                               "double-click a row to read the full official description.").pack(anchor="w", pady=(4, 0))

    def _make_table(self, parent, columns, widths, height=18):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        for col, width in zip(columns, widths):
            tree.heading(col, text=col, command=lambda c=col, t=tree: self.sort_table(t, c, False))
            tree.column(col, width=width, anchor="w")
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
        tab = self.tabs["Charts"]
        controls = ttk.Frame(tab)
        controls.pack(fill="x", pady=(0, 6))
        ttk.Label(controls, text="Choose a chart:").pack(side="left")
        self.chart_var = tk.StringVar(value=list(charts.CHARTS)[0])
        box = ttk.Combobox(controls, textvariable=self.chart_var, values=list(charts.CHARTS),
                           state="readonly", width=36)
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.draw_selected_chart())
        ttk.Button(controls, text="Save chart as PNG",
                   command=lambda: self.save_figure(self.chart_fig, self.chart_var.get())).pack(side="right")
        self.chart_fig = Figure(figsize=(10, 5.5), dpi=90)
        self.chart_canvas = FigureCanvasTkAgg(self.chart_fig, master=tab)
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)

    # --------------------------------------- comparison / AI analysis tabs
    def _build_analysis_tab(self, tab_name, chart_dict, key):
        """Shared layout: chart selector + chart on the left, findings text on the right."""
        tab = self.tabs[tab_name]
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Chart:").pack(side="left")
        var = tk.StringVar(value=list(chart_dict)[0])
        box = ttk.Combobox(top, textvariable=var, state="readonly", width=38, values=list(chart_dict))
        box.pack(side="left", padx=6)
        if key == "news":
            ttk.Button(top, text="Update news from web", command=self.update_news).pack(side="right", padx=4)
        ttk.Button(top, text="Export comparison to Excel", command=self.export_comparison).pack(side="right", padx=4)

        body = ttk.PanedWindow(tab, orient="horizontal")
        body.pack(fill="both", expand=True)
        chart_frame = ttk.Frame(body)
        text_frame = ttk.LabelFrame(body, text="Findings (calculated from the data)", padding=4)
        body.add(chart_frame, weight=3)
        body.add(text_frame, weight=2)

        fig = Figure(figsize=(7, 5), dpi=90)
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        ttk.Button(chart_frame, text="Save chart as PNG",
                   command=lambda: self.save_figure(fig, var.get())).pack(anchor="e", pady=(4, 0))

        text = tk.Text(text_frame, wrap="none", font=("Courier", 9), width=62)
        ys = ttk.Scrollbar(text_frame, orient="vertical", command=text.yview)
        xs = ttk.Scrollbar(text_frame, orient="horizontal", command=text.xview)
        text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side="right", fill="y")
        xs.pack(side="bottom", fill="x")
        text.pack(fill="both", expand=True)

        def draw(_event=None):
            fig.clear()
            ax = fig.add_subplot(1, 1, 1)
            chart_dict[var.get()](ax, self.comparison)
            fig.tight_layout()
            canvas.draw()

        box.bind("<<ComboboxSelected>>", draw)
        setattr(self, f"{key}_draw", draw)
        setattr(self, f"{key}_text", text)
        setattr(self, f"{key}_chart_var", var)

    def forecast_text(self):
        comp = self.comparison
        preds, quality = comp.forecast()
        if preds is None:
            return "ML FORECAST: scikit-learn is not installed (pip install -r requirements.txt)."
        monthly = comp.monthly_forecast()
        return ("ML FORECAST 2026-2028 (scikit-learn LinearRegression, trained on 2020-2025)\n\n" +
                preds.to_string() + "\n\n" + quality.to_string() +
                "\n\nRANDOM FOREST - HHS HACKING BREACHES (monthly model, 12 lag months + month)\n" +
                f"   Test on 2025: MAE = {monthly['mae_2025']:.1f} breaches per month\n" +
                "   Yearly totals: " + ", ".join(f"{y}: {v:.0f}" for y, v in monthly["yearly"].items()) +
                "\n   Note: a Random Forest cannot go above the values it saw in training,\n"
                "   so it shows a flat level; Linear Regression continues the trend.")

    def refresh_analysis(self):
        comp = self.comparison
        news_text = ("CYBERCRIME ARTICLES PER SITE AND YEAR\n\n" + comp.site_pivot().to_string() +
                     "\n\nCHANGE 2020 -> 2025\n\n" + comp.site_growth().to_string() +
                     "\n\nALL 10 SITES TOGETHER\n\n" + comp.news_by_year().to_string())
        compare_text = ("YEARLY TABLE 2020-2025 (all sources)\n\n" +
                        comp.table.loc[2020:2025, ["News Cybercrime Articles", "News Cybercrime Share %", "HHS Hacking Breaches",
                                                   "IC3 Complaints", "IC3 Losses (B$)"]].to_string() +
                        "\n\nCORRELATION MATRIX (Pearson r)\n\n" + comp.correlation_matrix().to_string() +
                        "\n\nLONG VIEW 2010-2025\n\n" +
                        comp.table[["HHS Hacking Breaches", "HHS Hacking Share %", "IC3 Complaints",
                                    "IC3 Losses (B$)"]].to_string(na_rep="-"))
        ai_text = (comp.findings() + "\n\nPERCENTAGES (real values)\n\n" +
                   comp.percent_table().to_string(na_rep="-") + "\n\nGROWTH INDEX (2020 = 100)\n\n" +
                   comp.growth_table().to_string() +
                   "\n\nTREND SHAPES (0 = lowest year, 100 = highest year of each series)\n\n" +
                   comp.scaled_table().to_string() +
                   "\n\n" + self.forecast_text() +
                   "\n\nRAW VALUES\n\n" +
                   comp.table.loc[2020:2025, ["AI Adoption %", "GenAI Adoption %", "AI in Cyber News %",
                                              "News Cybercrime Share %", "HHS Hacking Breaches",
                                              "IC3 Losses (B$)"]].to_string(na_rep="-"))
        for text_widget, content in [(self.news_text, news_text), (self.compare_text, compare_text),
                                     (self.ai_text, ai_text)]:
            text_widget.configure(state="normal")
            text_widget.delete("1.0", "end")
            text_widget.insert("end", content)
            text_widget.configure(state="disabled")
        self.news_draw()
        self.compare_draw()
        self.ai_draw()

    # ---------------------------------------------------------------- news
    def _build_news_tab(self):
        tab = self.tabs["Headlines"]
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Site:").pack(side="left")
        self.news_site_var = tk.StringVar(value="All")
        sites = sorted(self.comparison.news["Site"].unique())
        box = ttk.Combobox(top, textvariable=self.news_site_var, state="readonly", width=16, values=["All"] + sites)
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.fill_news_table())
        ttk.Label(top, text="Year:").pack(side="left")
        self.news_year_var = tk.StringVar(value="All")
        box = ttk.Combobox(top, textvariable=self.news_year_var, state="readonly", width=7,
                           values=["All"] + [str(y) for y in NEWS_YEARS])
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.fill_news_table())
        ttk.Label(top, text="Show:").pack(side="left")
        self.news_kind_var = tk.StringVar(value="Cybercrime")
        box = ttk.Combobox(top, textvariable=self.news_kind_var, state="readonly", width=16,
                           values=["Cybercrime", "AI", "Cybercrime + AI", "All saved"])
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.fill_news_table())
        ttk.Label(top, text="Regex:").pack(side="left")
        self.news_search_var = tk.StringVar()
        entry = ttk.Entry(top, textvariable=self.news_search_var, width=20)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.fill_news_table())
        ttk.Button(top, text="Search", command=self.fill_news_table).pack(side="left")
        ttk.Button(top, text="Live headlines (BeautifulSoup)", command=self.load_live_headlines).pack(side="left", padx=8)
        self.news_info_var = tk.StringVar()
        ttk.Label(top, textvariable=self.news_info_var).pack(side="right")
        self.news_tree = self._make_table(tab, ["Date", "Site", "Cyber", "AI", "Headline"], [90, 120, 45, 35, 800])
        ttk.Label(tab, foreground="gray", text=(
            "Headlines downloaded by scraper.py (requests + BeautifulSoup) and classified with Regex. "
            "Try: ransom|extortion   or   deepfake")).pack(anchor="w", pady=(4, 0))

    def load_live_headlines(self):
        """Classic HTML scraping of today's headlines (scraper.scrape_live_headlines) in a thread."""
        self.status_var.set("Downloading today's headlines from thehackernews.com (BeautifulSoup)...")

        def worker():
            try:
                live = scraper.scrape_live_headlines()
                self.after(0, lambda: self._show_live(live))
            except Exception as error:
                message = str(error)
                self.after(0, lambda: messagebox.showerror("Live headlines", f"Could not download the page:\n{message}"))

        threading.Thread(target=worker, daemon=True).start()

    def _show_live(self, live):
        self.news_tree.delete(*self.news_tree.get_children())
        for _, row in live.iterrows():
            self.news_tree.insert("", "end", values=(row["Date"], row["Site"], "yes" if row["Cybercrime"] else "",
                                                     "yes" if row["AI"] else "", row["Headline"]))
        n_cyber, n_ai = int(live["Cybercrime"].sum()), int(live["AI"].sum())
        self.news_info_var.set(f"LIVE: {len(live)} headlines - {n_cyber} cybercrime, {n_ai} AI")
        self.status_var.set("Live headlines scraped with requests + BeautifulSoup + Regex")

    def fill_news_table(self):
        self.news_tree.delete(*self.news_tree.get_children())
        titles = self.comparison.titles
        if titles is None:
            self.news_info_var.set("No headline file yet - click 'Update news from web' on the News Sites tab")
            return
        if self.news_site_var.get() != "All":
            titles = titles[titles["Site"] == self.news_site_var.get()]
        if self.news_year_var.get() != "All":
            titles = titles[titles["Year"] == int(self.news_year_var.get())]
        kind = self.news_kind_var.get()
        if kind == "Cybercrime":
            titles = titles[titles["Cybercrime"]]
        elif kind == "AI":
            titles = titles[titles["AI"]]
        elif kind == "Cybercrime + AI":
            titles = titles[titles["Cybercrime"] & titles["AI"]]
        pattern = self.news_search_var.get().strip()
        if pattern:
            if not is_valid_regex(pattern):
                messagebox.showerror("Invalid regex", f"'{pattern}' is not a valid regular expression.")
                return
            titles = titles[titles["Headline"].str.contains(pattern, case=False, regex=True)]
        for _, row in titles.sort_values("Date", ascending=False).head(3000).iterrows():
            self.news_tree.insert("", "end", values=(row["Date"], row["Site"], "yes" if row["Cybercrime"] else "",
                                                     "yes" if row["AI"] else "", row["Headline"]))
        self.news_info_var.set(f"{len(titles):,} headlines (showing up to 3,000)")

    # ============================================================ actions
    def current_filters(self):
        values = {key: var.get() for key, var in self.filter_vars.items()}
        values["min_affected"] = int(self.min_affected_var.get())
        values["name_regex"] = self.name_var.get()
        return values

    def refresh_all(self):
        if self.name_var.get().strip() and not is_valid_regex(self.name_var.get().strip()):
            messagebox.showwarning("Invalid regex", "The name filter is not a valid regular expression.")
            return
        filtered = self.data.apply_filters(**self.current_filters())
        self.update_dashboard(filtered)
        self.fill_table(self.tree, filtered.sort_values("Breach Submission Date", ascending=False),
                        TABLE_COLUMNS, MAX_TABLE_ROWS)
        shown = min(len(filtered), MAX_TABLE_ROWS)
        self.explorer_info_var.set(f"{len(filtered):,} matching breaches (showing newest {shown})")
        self.draw_selected_chart()
        self.refresh_analysis()
        self.fill_news_table()
        self.status_var.set(f"Filter applied: {len(filtered):,} of {len(self.data.df):,} breaches")

    def reset_filters(self):
        for var in self.filter_vars.values():
            var.set("All")
        self.min_affected_var.set("0")
        self.name_var.set("")
        self.refresh_all()

    def update_dashboard(self, data):
        stats = self.data.summary(data)
        if stats is None:
            for var in self.card_vars.values():
                var.set("-")
            self.date_range_var.set("No breaches match the current filter.")
        else:
            self.date_range_var.set(f"Reported between {stats['date_range']}   (each breach affected 500+ people)")
            self.card_vars["total"].set(f"{stats['total']:,}")
            self.card_vars["total_affected"].set(f"{stats['total_affected'] / 1e6:,.1f} M")
            self.card_vars["cyber_pct"].set(f"{stats['cyber_pct']:.1f}%")
            self.card_vars["physical_pct"].set(f"{stats['physical_pct']:.1f}%")
            self.card_vars["median_affected"].set(f"{stats['median_affected']:,.0f}")
            self.card_vars["top_state"].set(stats["top_state"])
            self.card_vars["top_location"].set(stats["top_location"])
            self.card_vars["largest"].set(f"{stats['largest_value'] / 1e6:,.1f} M")

        self.dash_fig.clear()
        ax1 = self.dash_fig.add_subplot(1, 3, (1, 2))
        ax2 = self.dash_fig.add_subplot(1, 3, 3)
        charts.breaches_per_year(ax1, data)
        charts.category_pie(ax2, data)
        self.dash_fig.tight_layout()
        self.dash_canvas.draw()

    def fill_table(self, tree, data, columns, limit=None):
        tree.delete(*tree.get_children())
        rows = data if limit is None else data.head(limit)
        for idx, row in rows.iterrows():
            values = []
            for c in columns:
                value = row[c]
                if c == "Breach Submission Date":
                    value = value.strftime("%Y-%m-%d")
                elif c == "Individuals Affected":
                    value = f"{value:,}"
                values.append(value)
            tree.insert("", "end", iid=str(idx), values=values)

    def sort_table(self, tree, column, reverse):
        items = [(tree.set(k, column), k) for k in tree.get_children("")]
        try:
            items.sort(key=lambda t: float(t[0].replace(",", "")), reverse=reverse)
        except ValueError:
            items.sort(key=lambda t: t[0], reverse=reverse)
        for index, (_, k) in enumerate(items):
            tree.move(k, "", index)
        tree.heading(column, command=lambda: self.sort_table(tree, column, not reverse))

    def show_largest(self):
        largest = self.data.largest(20, self.data.filtered)
        self.fill_table(self.tree, largest, TABLE_COLUMNS)
        self.explorer_info_var.set("20 largest breaches in the current filter")

    def show_record_details(self, _event):
        selected = self.tree.focus()
        if not selected:
            return
        record = self.data.df.loc[int(selected)]
        window = tk.Toplevel(self)
        window.title(record["Name of Covered Entity"])
        window.geometry("700x560")
        text = tk.Text(window, wrap="word", font=("Courier", 10), padx=10, pady=10)
        text.pack(fill="both", expand=True)
        for column, value in record.items():
            if column != "Web Description":
                text.insert("end", f"{column:<34}: {value}\n")
        if "Web Description" in record and isinstance(record["Web Description"], str):
            text.insert("end", "\nOFFICIAL DESCRIPTION\n" + record["Web Description"])
        text.configure(state="disabled")
        ttk.Button(window, text="Close", command=window.destroy).pack(pady=6)

    def draw_selected_chart(self):
        self.chart_fig.clear()
        ax = self.chart_fig.add_subplot(1, 1, 1)
        charts.CHARTS[self.chart_var.get()](ax, self.data.filtered)
        self.chart_fig.tight_layout()
        self.chart_canvas.draw()

    def save_figure(self, fig, name):
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")],
                                            initialfile=re.sub(r"[^\w]+", "_", name).strip("_") + ".png")
        if path:
            fig.savefig(path, dpi=150)
            self.status_var.set(f"Chart saved: {path}")

    # ---------------------------------------------------------- export
    def export_excel(self):
        if self.data.filtered.empty:
            messagebox.showwarning("Nothing to export", "No breaches match the current filter.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel file", "*.xlsx")],
                                            initialfile="hhs_breach_report.xlsx")
        if path:
            try:
                self.data.export_to_excel(path)
            except Exception as error:
                messagebox.showerror("Export failed", f"The file could not be saved:\n{error}")
                return
            self.status_var.set(f"Excel report saved: {path}")
            messagebox.showinfo("Exported", f"{len(self.data.filtered):,} breaches and summary sheets saved to:\n{path}")

    def export_csv(self):
        if self.data.filtered.empty:
            messagebox.showwarning("Nothing to export", "No breaches match the current filter.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV file", "*.csv")],
                                            initialfile="filtered_breaches.csv")
        if path:
            try:
                self.data.export_to_csv(path)
            except Exception as error:
                messagebox.showerror("Export failed", f"The file could not be saved:\n{error}")
                return
            self.status_var.set(f"CSV saved: {path}")

    def export_comparison(self):
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel file", "*.xlsx")],
                                            initialfile="cybercrime_ai_comparison.xlsx")
        if not path:
            return
        comp = self.comparison
        try:
            self._write_comparison(path, comp)
        except Exception as error:
            messagebox.showerror("Export failed", f"The file could not be saved:\n{error}")
            return
        self.status_var.set(f"Comparison exported: {path}")
        messagebox.showinfo("Exported", f"Comparison workbook saved to:\n{path}")

    def _write_comparison(self, path, comp):
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            comp.table.to_excel(writer, sheet_name="Yearly Table")
            comp.correlation_matrix().to_excel(writer, sheet_name="Correlations")
            comp.ai_correlations().to_excel(writer, sheet_name="AI Correlations")
            comp.official.to_excel(writer, sheet_name="FBI IC3", index=False)
            comp.ai.to_excel(writer, sheet_name="AI Adoption", index=False)
            comp.news.to_excel(writer, sheet_name="News Sites per Year", index=False)
            comp.site_growth().to_excel(writer, sheet_name="News Change 2020-2025")
            comp.percent_table().to_excel(writer, sheet_name="Percentages")
            comp.growth_table().to_excel(writer, sheet_name="Growth Index 2020=100")
            comp.scaled_table().to_excel(writer, sheet_name="Trend Shapes 0-100")
            if comp.forecast()[0] is not None:
                comp.forecast()[0].to_excel(writer, sheet_name="Forecast 2026-2028")

    # ------------------------------------------------------ web scraping
    def update_news(self):
        """Run the BeautifulSoup scraper in a background thread so the window does not freeze."""
        if not messagebox.askyesno("Update news", "Download all articles of the 10 news sites\n"
                                                  "for 2020-2025 again?\n(about 1,300 pages, 10-15 minutes;\n"
                                                  "you can keep using the app meanwhile)"):
            return

        def progress(text):
            self.after(0, lambda: self.status_var.set(text))

        def worker():
            try:
                counts = scraper.update_all(progress=progress)
                self.after(0, lambda: self._news_updated(*counts))
            except Exception as error:
                message = str(error)
                self.after(0, lambda: messagebox.showerror(
                    "Update failed", f"Could not download the news (cached data is kept).\n\n{message}"))
                self.after(0, lambda: self.status_var.set("News update failed - using cached data"))

        threading.Thread(target=worker, daemon=True).start()

    def _news_updated(self, n_rows, n_titles):
        self.comparison.reload()
        self.refresh_analysis()
        self.fill_news_table()
        self.status_var.set(f"News updated: {n_titles:,} cybercrime/AI headlines saved")
        messagebox.showinfo("Done", f"News data updated: {n_rows} site-year rows, {n_titles:,} headlines saved.")

    def show_about(self):
        messagebox.showinfo("About CyberGuard Analyzer",
                            "CyberGuard Analyzer - Visual Programming course project\n\n"
                            "Sources:\n"
                            " - HHS Breach Portal (U.S. healthcare data breaches)\n"
                            " - FBI IC3 Internet Crime Reports\n"
                            " - 10 news websites (requests + BeautifulSoup)\n"
                            " - McKinsey Global Survey on AI\n\n"
                            "Tkinter, Pandas, NumPy, Matplotlib, Regex, Excel, Web Scraping")

    def on_close(self):
        if messagebox.askokcancel("Exit", "Do you want to close CyberGuard Analyzer?"):
            self.destroy()


if __name__ == "__main__":
    app = CyberGuardApp()
    app.mainloop()
