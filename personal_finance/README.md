# Personal Finance

Personal Finance is a simple desktop app built with FreeSimpleGUI to register and review daily financial movements.

The app lets you:

- create categories for Income and Outcome,
- register movements with type, category, detail, and amount,
- view all movements in a table,
- see the current balance (income total minus outcome total).

## Features

- Main dashboard with movement table and live balance.
- Category management with duplicate-check validation.
- Movement form with validation for type, category, detail, and amount.
- CSV-based persistence (no external database required).

## How It Works

1. Start the app from `main.py`.
2. The main window checks if `categories.csv` exists.
3. If no categories exist, the app prompts you to create categories first.
4. Use **New Category** to create Income/Outcome categories.
5. Use **New Movement** to register transactions.
6. Press **Refresh** in the main window to update table and balance.

## Data Storage

The project stores data in CSV files generated in the same directory:

- `categories.csv`
  - columns: `type`, `category`
- `transactions.csv`
  - columns: `type`, `category`, `detail`, `amount`

## Project Structure

- `main.py`: application entry point.
- `window_main.py`: main dashboard window.
- `window_category.py`: category creation window.
- `window_movement.py`: movement creation window.
- `category.py`: category models and save logic.
- `movement.py`: transaction models, validations, and save logic.
- `transactions_table.py`: table formatting and balance calculation.
- `data_managment.py`: CSV file management helpers.
- `utilities.py`: shared UI validation helpers.

## Dependencies

Required:

- Python 3.10+ (recommended)
- FreeSimpleGUI

Install dependency:

```bash
pip install FreeSimpleGUI
```

## Run

From the `students_manage` directory:

```bash
python main.py
```

## Notes

- This project uses flat Python modules and CSV files for simplicity.
- No internet connection is needed after dependencies are installed.
