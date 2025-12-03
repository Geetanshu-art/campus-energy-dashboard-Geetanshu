import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


def load_all_data(data_folder="data"):
    data_path = Path(data_folder)
    df_list = []
    log = []

    if not data_path.exists():
        print("Error: data folder not found!")
        return pd.DataFrame(), log

    for file in data_path.glob("*.csv"):
        try:
            df = pd.read_csv(file, on_bad_lines='skip')
            df["building"] = file.stem 
            df_list.append(df)
        except FileNotFoundError:
            log.append(f"Missing: {file}")
        except Exception as e:
            log.append(f"Corrupt file skipped: {file}, Error: {e}")

    if df_list:
        df_combined = pd.concat(df_list, ignore_index=True)
    else:
        df_combined = pd.DataFrame()

    return df_combined, log


def calculate_daily_totals(df):
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    daily = df.resample('D', on='timestamp')['kwh'].sum().reset_index()
    return daily

def calculate_weekly_aggregates(df):
    weekly = df.resample('W', on='timestamp')['kwh'].sum().reset_index()
    return weekly

def building_wise_summary(df):
    summary = df.groupby("building")['kwh'].agg(
        ['mean', 'min', 'max', 'sum']
    ).reset_index()
    summary.rename(columns={'sum': 'total'}, inplace=True)
    return summary

class MeterReading:
    def __init__(self, timestamp, kwh):
        self.timestamp = timestamp
        self.kwh = kwh

class Building:
    def __init__(self, name):
        self.name = name
        self.meter_readings = []

    def add_reading(self, timestamp, kwh):
        self.meter_readings.append(MeterReading(timestamp, kwh))

    def calculate_total_consumption(self):
        return sum(r.kwh for r in self.meter_readings)

    def generate_report(self):
        total = self.calculate_total_consumption()
        return f"Building: {self.name}, Total kWh: {total}"

class BuildingManager:
    def __init__(self):
        self.buildings = {}

    def load_from_dataframe(self, df):
        for _, row in df.iterrows():
            name = row['building']
            if name not in self.buildings:
                self.buildings[name] = Building(name)
            self.buildings[name].add_reading(row['timestamp'], row['kwh'])


def generate_dashboard(df):
    daily = calculate_daily_totals(df)
    weekly = calculate_weekly_aggregates(df)
    summary = building_wise_summary(df)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    axes[0].plot(daily['timestamp'], daily['kwh'])
    axes[0].set_title("Daily Consumption Trend")
    axes[0].set_xlabel("Date")
    axes[0].set_ylabel("kWh")

    axes[1].bar(summary['building'], summary['mean'])
    axes[1].set_title("Average Weekly Usage by Building")
    axes[1].set_xlabel("Building")
    axes[1].set_ylabel("Average kWh")

    axes[2].scatter(df['timestamp'], df['kwh'])
    axes[2].set_title("Peak Hour Scatter")
    axes[2].set_xlabel("Time")
    axes[2].set_ylabel("kWh")

    plt.tight_layout()
    plt.savefig("output/dashboard.png")
    plt.close()


def save_outputs(df):
    output_path = Path("output")
    output_path.mkdir(exist_ok=True)

    df.to_csv(output_path / "cleaned_energy_data.csv", index=False)

    summary = building_wise_summary(df)
    summary.to_csv(output_path / "building_summary.csv", index=False)

    total_consumption = df['kwh'].sum()
    highest_building = summary.loc[summary['total'].idxmax(), 'building']
    peak_time = df.loc[df['kwh'].idxmax(), 'timestamp']

    report = (
        f"Total Campus Consumption: {total_consumption} kWh\n"
        f"Highest Consuming Building: {highest_building}\n"
        f"Peak Load Time: {peak_time}\n"
        "Daily and Weekly trends generated in dashboard.png\n"
    )

    with open(output_path / "summary.txt", "w") as f:
        f.write(report)

    print("\n--- EXECUTIVE SUMMARY ---")
    print(report)


if __name__ == "__main__":
    df, log = load_all_data()

    if df.empty:
        print("No data loaded. Please check CSV files.")
        exit()

    print("\nLogs:", log)

    manager = BuildingManager()
    manager.load_from_dataframe(df)

    generate_dashboard(df)
    save_outputs(df)

    print("\nAll tasks completed successfully!")
