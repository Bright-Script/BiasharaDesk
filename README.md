# BiasharaDesk

[![Windows build](https://github.com/Bright-Script/BiasharaDesk/actions/workflows/windows-build.yml/badge.svg)](https://github.com/Bright-Script/BiasharaDesk/actions/workflows/windows-build.yml)

**Offline point-of-sale and business management software for small shops in Kenya.**
Record sales, track stock, watch profit and keep safe backups, with no internet connection needed.

![Dashboard](docs/images/dashboard-light.png)

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Install on Windows](#install-on-windows)
- [First start](#first-start)
- [Who can do what](#who-can-do-what)
- [Your data, backups and recovery](#your-data-backups-and-recovery)
- [Develop](#develop)
- [Project layout](#project-layout)
- [Design decisions](#design-decisions)
- [Trials and activation keys](#trials-and-activation-keys)
- [Releasing](#releasing)
- [Status and limitations](#status-and-limitations)
- [License](#license)

## Features

| Area | What it does |
| --- | --- |
| **Point of Sale** | Scan a barcode or type a name and pick from live suggestions. Change quantities, take cash, M-Pesa or a split of both, and print a receipt. Double-clicking Complete cannot sell twice. |
| **Products** | Add, edit, search and archive products. Product codes are generated automatically (`P00001`, `P00002`...). Cost prices are hidden from cashiers. |
| **Inventory** | Stock in, stock out and physical stock counts, each with a reason. Minimum levels, low-stock warnings and a full history of every change, including who made it. |
| **Sales History** | Find any receipt, reprint it, or reverse a whole sale. Reversing puts the stock back and removes the sale from the figures. |
| **Expenses** | Record spending by category and payment method, view totals for any period, and void mistakes. Nothing is deleted. |
| **Reports** | Sales, cost of goods sold, **gross profit**, expenses and **net profit** for any date range, with cash and M-Pesa totals, product performance and Excel export. |
| **Dashboard** | Today's figures, a 7-day sales chart, top products, low stock and recent sales, calculated from real records. |
| **Staff accounts** | Administrator, manager and cashier roles with permissions enforced in the code, not only by hiding buttons. |
| **Business settings** | Shop name, phone, receipt message and your own logo for the sidebar, window icon and receipts. |
| **Backup** | Automatic daily backups, manual backups to a folder or USB drive, and checked restores. |
| **Recovery tool** | A separate program that checks, restores and exports data even when the main app will not start. |
| **Light and dark themes** | Chosen per Windows user and remembered. |

Everything runs on the shop's own computer. Currency is Kenyan shillings (KSh) and times are shown in Kenya time.

## Screenshots

| Point of Sale | Dark mode |
| --- | --- |
| ![Point of Sale](docs/images/point-of-sale.png) | ![Dashboard in dark mode](docs/images/dashboard-dark.png) |

The screenshots use made-up demo data.

## Install on Windows

1. Open the repository's **Releases** page and download `BiasharaDesk_Setup.exe`.
2. Run it and accept the defaults. Windows may ask for administrator permission and may warn about an unknown publisher, because the installers are not code-signed yet.
3. Also install `BiasharaDeskRecovery_Setup.exe`, so data can be restored if the main program ever fails.

To update a shop, close BiasharaDesk and run the newer installer over the old one. Shop data is kept. The app makes a backup before it updates its database tables. See [docs/INSTALLATION.md](docs/INSTALLATION.md).

Requires 64-bit Windows. It has been tested on two Windows computers.

## First start

1. Start BiasharaDesk. The first window creates the **administrator** account (password: 8 to 72 characters).
2. Open **Settings** and enter the business name, phone number, receipt message and logo.
3. Add staff accounts for cashiers and managers.
4. Add products under **Products**, then add opening stock when creating each one, or use **Inventory → Stock in** later.
5. Open **Backup** and make a first copy to a USB drive.

## Who can do what

| Section | Administrator | Manager | Cashier |
| --- | :---: | :---: | :---: |
| Dashboard, Reports, Expenses | yes | | |
| Point of Sale | yes | | yes |
| Sales History (view and reprint) | yes | yes | own sales only |
| Reverse a sale | yes | yes | |
| Products (add, edit, archive) | yes | yes | view only, no cost prices |
| Inventory | yes | yes | |
| Settings and staff accounts | yes | | |
| Backup and restore | yes | | |

## Your data, backups and recovery

On Windows, everything lives in `C:\ProgramData\BiasharaDesk`:

| Path | Contents |
| --- | --- |
| `data\biasharadesk.sqlite3` | The shop database (a standard SQLite file) |
| `data\logo.png` | The shop logo, if one was chosen |
| `backups\` | Automatic daily backups |
| `before-restore\` | Copies of data that a restore replaced |

Uninstalling the program does **not** delete this folder.

- **Automatic backups** happen once a day while the app is in use. The app keeps 7 daily, 4 weekly and 12 monthly copies, and always keeps the newest one.
- **Manual backups** can go to any folder or a USB drive. **Copy backups off the computer regularly.** The daily backups are on the same disk as the data.
- Every backup is made with SQLite's Online Backup API, then opened and checked with `PRAGMA integrity_check`. A backup that fails the check is never accepted. Backups are plain SQLite files that [DB Browser for SQLite](https://sqlitebrowser.org/) can open.
- **Restoring** checks the backup first and moves the current files to `before-restore` instead of overwriting them.
- **Recovery tool** (`BiasharaDeskRecovery.exe`) works without the main app. It shows a health check and record counts, restores a chosen backup (only while the main app is closed), and exports every table to Excel and CSV. Password hashes are left out of exports.
- Backups are **not encrypted** and the logo is not included in them. After a restore, choose the logo again.

## Develop

Requires Python 3.12. Developed on Ubuntu, built for Windows.

```bash
git clone https://github.com/Bright-Script/BiasharaDesk.git
cd BiasharaDesk
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                # QT_QPA_PLATFORM=offscreen for a machine without a screen
python -m app.main                 # the app
python -m recovery.main            # the recovery tool
```

On first run the app creates its database in your user data folder (for example `~/.local/share/BiasharaDesk` on Ubuntu) and applies all migrations. `python -m app.main --check` builds the main window on a temporary database and exits; the build uses it to prove a packaged program is complete.

Pillow is needed only for `scripts/make_icon.py`, which draws the app icon.

### Database changes

Change the models in `app/models/tables.py`, then create a migration:

```bash
python scripts/new_migration.py "describe the change"
```

Open the new file in `migrations/versions`, check that it does what you intended, and run the tests. Migrations are applied automatically at start-up, and the app takes a backup first.

## Project layout

```
app/
  main.py            start-up, daily backup, single-instance lock
  version.py         the version number
  core/              file locations
  database/          SQLite engine settings and migrations
  models/            SQLAlchemy tables
  services/          business rules (sales, stock, reports, backup, accounts)
  ui/                PySide6 screens, theme and branding
recovery/            the standalone recovery program
migrations/          Alembic database migrations
installer/           Inno Setup scripts for the Windows installers
assets/              app icon
scripts/             helper scripts
tests/               automated tests
docs/                installation and release notes
.github/workflows/   the Windows build
```

The screens only collect input and show results. Rules such as permissions, stock checks and profit calculations live in `app/services`, so they are tested without a window.

## Design decisions

- **Money is whole cents**, stored as integers, never floating-point numbers.
- **Quantities are stored in thousandths**, so items sold by weight or length (2.5 kg, 0.75 m) work.
- **Checkout is one database transaction.** The sale, payments, stock deduction and stock history all succeed together or not at all. Each checkout carries a unique token, so a repeated click cannot create a second sale. Stock is deducted with a conditional update, so it can never go below zero.
- **Sales keep a copy of the product's name, price and cost**, so later edits do not rewrite history. Gross profit is sales minus cost of goods sold. Net profit is gross profit minus expenses.
- **Nothing important is deleted.** Expenses and sales are voided, products are archived and accounts are disabled.
- **Times are stored in UTC** and shown in Kenya time (UTC+3).
- **SQLite runs with foreign keys, WAL mode and a busy timeout.** Schema changes are Alembic migrations, and the database is never recreated.

## Trials and activation keys

The app needs an **activation key** to run. The developer creates a long key for each client (a time-limited trial, a subscription or a full license), tied to that client's computer. Clients can enter a new key in **Settings → Activation** at any time to add time or make the license permanent, without interruption. When time runs out, the app shows the developer's contact details and a box for a new key. Records are never deleted. See [docs/LICENSING.md](docs/LICENSING.md).

## Releasing

Push a version tag such as `v0.3.0`. GitHub builds both installers with Windows, runs the tests, checks that the packaged programs start and publishes the installers on the Releases page. Details are in [docs/RELEASING.md](docs/RELEASING.md).

## Status and limitations

BiasharaDesk is an early release (see the version in the sidebar). The core daily work is complete and automated tests cover it. Be aware of the following:

- **M-Pesa payments are only recorded.** The app does not confirm that money arrived, and there is no M-Pesa or KRA eTIMS integration. It must not be described as eTIMS-compliant.
- Not built yet: customers and credit sales, suppliers and purchases, discounts, product categories, importing and exporting products, partial returns of single items, PDF reports, encrypted backups and a native C++ calculation engine.
- A sale can only be reversed as a whole. Refunding the customer is done by hand.
- Receipt printing uses the Windows print dialog. ESC/POS thermal printers and barcode scanners that act as a keyboard have not been tested with real hardware.
- Keys are checked offline, which stops copying and editing but not an expert who modifies the program itself.
- One computer only: there is no multi-terminal or network mode, and two copies of the app cannot run at once.
- The installers are not code-signed, and the interface is in English only.
- The recovery tool does not ask for a login, so anyone who can use the computer can export its records.

## License

Copyright (c) 2026 Bright-Script. All rights reserved. See [LICENSE](LICENSE).
