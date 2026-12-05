from datetime import date
from pathlib import Path
import os
import BreadLib as bl


def get_output_dir() -> Path:
    script_dir = Path(__file__).resolve().parent
    output_dir = script_dir / "Output"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def select_profile(presets):
    if not presets:
        raise RuntimeError("No profiles found in profiles.yaml")

    for i, pr in enumerate(presets):
        bl.msg_info(f"{i} - {pr.name}")

    while True:
        raw = input("Select profile index: ").strip()
        try:
            idx = int(raw)
            if 0 <= idx < len(presets):
                return presets[idx]
            bl.msg_warning(f"Index out of range (0..{len(presets) - 1})")
        except ValueError:
            bl.msg_warning("Please enter a valid number")


def select_calendar_week() -> int:
    default_kw = date.today().isocalendar()[1]
    raw = input(f"Enter calendar week [default: {default_kw}]: ").strip()
    if not raw:
        return default_kw
    try:
        return int(raw)
    except ValueError:
        bl.msg_warning(f"Invalid week number, using current week ({default_kw})")
        return default_kw


if __name__ == "__main__":
    print("[Human to Human Script]")

    try:
        presets = bl.registry.get_all()
        output_dir = get_output_dir()
        profile = select_profile(presets)
        kw_number = select_calendar_week()

        while True:
            try:
                # Strip quotes in case the file is dragged into the terminal
                path = input("Path to .xlsx file (or 'exit' to quit): ").strip().strip('"').strip("'")
                if path.lower() == "exit":
                    break
                if not path or not os.path.exists(path):
                    raise ValueError(f"File not found at: {path}")

                res = bl.get_data_vertical(
                    path,
                    cols=profile.columns,
                    sRow=profile.startRow,
                    maxEmpty=profile.maxEmptyRows,
                    checkCol=profile.referenceColumn,
                )
                res = bl.data_clear_empty(res)

                pip = bl.daily_count(
                    res,
                    refCol=profile.referenceColumn,
                    matCol=profile.materialColumn,
                    countCol=profile.countColumn,
                )

                # Reorder sheets according to the profile's weekday order
                sorted_pip = {}
                for day in profile.week_order:
                    for key, value in pip.items():
                        if key[0] == day:
                            sorted_pip[key] = value

                summary = bl.sum_count(sorted_pip)
                bl.build_table(output_dir, sorted_pip, kw_number, summary)

            except ValueError as v:
                bl.msg_warning(v)
            except Exception as e:
                bl.msg_error(e)
                break

    except Exception as e:
        bl.msg_error(e)