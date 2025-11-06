"""plot_peak_powers_by_time.py

Read a CSV with headers and plot the following columns versus Timestamp (datetime):
 - Peak_Power_dBm (colu
 
 mn name: Peak_Power_dBm)
 - Min_Power_dBm (column name: Min_Power_dBm)
 - Avg_Power_dBm (column name: Avg_Power_dBm)

Defaults to the file `peak_data_20251104_202617.csv` located in the same folder as this script.

Usage examples:
  python plot_peak_powers_by_time.py                      # uses default CSV, saves PNG next to CSV
  python plot_peak_powers_by_time.py path/to/file.csv     # specify CSV
  python plot_peak_powers_by_time.py --out myplot.png --show

Dependencies: pandas, matplotlib
"""
from pathlib import Path
import argparse
import sys

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


DEFAULT_CSV_NAME = 'peak_data_20251104_202617.csv'


def load_dataframe(csv_path: Path) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"Error reading CSV '{csv_path}': {e}")
        sys.exit(2)
    return df


def validate_columns(df: pd.DataFrame, required: list):
    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"CSV is missing required columns: {missing}")
        sys.exit(3)


def plot_columns_vs_time(df: pd.DataFrame, csv_path: Path, out_path: Path | None, show: bool, dpi: int, time_col: str):
    # copy and parse time column as datetime
    df = df.copy()
    df[time_col] = pd.to_datetime(df[time_col], errors='coerce')
    df = df.loc[df[time_col].notna()]
    if df.empty:
        print(f"No valid datetime values found in column '{time_col}'.")
        sys.exit(5)

    df = df.sort_values(time_col)
    x = df[time_col]

    y_peak = pd.to_numeric(df['Peak_Power_dBm'], errors='coerce')
    y_min = pd.to_numeric(df['Min_Power_dBm'], errors='coerce')
    y_avg = pd.to_numeric(df['Avg_Power_dBm'], errors='coerce')

    plt.figure(figsize=(12, 6))
    plt.plot(x, y_peak, marker='o', linestyle='-', color='tab:red', label='Peak_Power_dBm')
    plt.plot(x, y_min, marker='s', linestyle='--', color='tab:green', label='Min_Power_dBm')
    plt.plot(x, y_avg, marker='d', linestyle='-.', color='tab:blue', label='Avg_Power_dBm')

    plt.xlabel('Timestamp')
    plt.ylabel('Power (dBm)')
    plt.title('Peak / Min / Avg Power vs Timestamp')
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend()

    # Improve datetime x-axis formatting
    ax = plt.gca()
    locator = mdates.AutoDateLocator()
    formatter = mdates.ConciseDateFormatter(locator)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)
    plt.gcf().autofmt_xdate()

    plt.tight_layout()

    if out_path is None:
        out_path = csv_path.with_name(csv_path.stem + '_time.png')

    try:
        plt.savefig(out_path, dpi=dpi)
        print(f"Saved plot to: {out_path}")
    except Exception as e:
        print(f"Error saving plot to '{out_path}': {e}")
        sys.exit(4)

    if show:
        plt.show()


def main():
    parser = argparse.ArgumentParser(description='Plot peak/min/avg power vs timestamp from CSV')
    parser.add_argument('csv', nargs='?', default=None, help='Path to CSV file (optional)')
    parser.add_argument('--time-col', default='Timestamp', help='Name of the timestamp column (default: Timestamp)')
    parser.add_argument('--out', '-o', default=None, help='Output image path (PNG recommended)')
    parser.add_argument('--show', action='store_true', help='Show the plot interactively')
    parser.add_argument('--dpi', type=int, default=150, help='DPI for saved image')

    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    default_csv = script_dir / DEFAULT_CSV_NAME

    csv_path = Path(args.csv) if args.csv is not None else default_csv

    if not csv_path.exists():
        print(f"CSV file not found: {csv_path}")
        sys.exit(1)

    df = load_dataframe(csv_path)

    required = ['Timestamp', 'Peak_Power_dBm', 'Min_Power_dBm', 'Avg_Power_dBm']
    validate_columns(df, required)

    out_path = Path(args.out) if args.out is not None else None

    plot_columns_vs_time(df, csv_path, out_path, args.show, args.dpi, args.time_col)


if __name__ == '__main__':
    main()
