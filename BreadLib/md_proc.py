import pandas as pd
import re
from .md_notif import *


# Scan down the key column until maxEmpty consecutive blank rows are hit
def get_size(df, settings):
    start = settings["sRow"]
    check_col_idx = settings["checkCol"]
    checkCol = df.iloc[start:, check_col_idx]

    emptyStreak = 0
    dataIndex = 0

    for i, cell in enumerate(checkCol.values):
        if pd.isna(cell):
            emptyStreak += 1
            if emptyStreak >= settings["maxEmpty"]:
                break
        else:
            emptyStreak = 0
            dataIndex = i + 1

    if dataIndex == 0:
        msg_warning("No data found")

    return start + dataIndex


def get_sheets(path):
    file = pd.ExcelFile(path)
    sheets = file.sheet_names
    if not sheets:
        msg_warning("No sheets found")
    return sheets


# Extract vertical rows across all weekday sheets
def get_data_vertical(path, cols, sRow=0, maxEmpty=5, checkCol=0):
    if cols < 1:
        msg_error("Columns must be > 0!")
        return None

    settings = {
        "cols": cols,
        "sRow": sRow,
        "maxEmpty": maxEmpty,
        "checkCol": checkCol,
    }

    sheets = get_sheets(path)
    data = []

    for sheet in sheets:
        df = pd.read_excel(path, sheet_name=sheet, header=sRow)
        attributes = df.columns[:cols].tolist()
        msg_info(f"Found attributes: {attributes}")

        endIndex = get_size(df=df, settings=settings)

        if endIndex > 0:
            final_df = df.iloc[:endIndex, :cols]
            msg_info(f"Sheet '{sheet}': grabbed {endIndex} rows")
            for _, row in final_df.iterrows():
                task = dict(zip(attributes, row[:cols].tolist()))
                task["day"] = sheet
                data.append(task)

    return data


# Drop rows that have 2 or more missing cell values
def data_clear_empty(data):
    if not data:
        return []

    cleaned = []
    for task in data:
        missing = sum(1 for k, v in task.items() if k != "day" and pd.isna(v))
        if missing < 2:
            cleaned.append(task)

    return cleaned


def parse_float(raw):
    if pd.isna(raw):
        return 0.0, ""

    text = str(raw).strip().replace(",", ".")
    # Split leading numeric value (group 1) from unit suffix (group 2)
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(.*)$", text)

    if match:
        try:
            amount = float(match.group(1))
            unit = match.group(2).strip()
            return amount, unit
        except ValueError:
            pass

    return 0.0, text


# Group and sum quantities per (day, LV, material)
def daily_count(data, refCol, matCol, countCol):
    if not data:
        msg_warning("No data provided!")
        return {}

    task_distinct = {}

    for task in data:
        values = list(task.values())
        try:
            lv = values[refCol]
            material = values[matCol]
            count_raw = values[countCol]
            day = task.get("day")
        except IndexError:
            continue

        if pd.isna(lv):
            continue

        count, unit = parse_float(count_raw)
        unique_key = (str(day).strip(), str(lv).strip(), str(material).strip())

        if unique_key not in task_distinct:
            task_distinct[unique_key] = {"Count": count, "Unit": unit}
        else:
            task_distinct[unique_key]["Count"] += count

    # Sort entries by LV position (key[1])
    return dict(sorted(task_distinct.items(), key=lambda x: x[0][1]))


# Aggregate daily counts into weekly totals per (LV, material)
def sum_count(data):
    tasks_summary = {}

    for (_, lv, mat), task_data in data.items():
        key = (lv, mat)
        if key not in tasks_summary:
            tasks_summary[key] = {
                "Count": task_data["Count"],
                "Unit": task_data["Unit"],
            }
        else:
            tasks_summary[key]["Count"] += task_data["Count"]

    # Sort summary by LV position (key[0])
    return dict(sorted(tasks_summary.items(), key=lambda x: x[0][0]))