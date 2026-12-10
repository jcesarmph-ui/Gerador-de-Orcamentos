<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_English-current-1F6FEB?style=for-the-badge" alt="English (current)"/>
  <a href="README.md"><img src="https://img.shields.io/badge/Português-clique_para_ler_→-2EA043?style=for-the-badge" alt="Ler em português"/></a>
</p>

<div align="center">

# 🧾 Surplus Sales Quotes

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt_for_Python-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-74_passing-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-lint-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)
![Claude Code](https://img.shields.io/badge/Made_with-Claude_Code-D97757?style=for-the-badge&logo=anthropic&logoColor=white)

**Desktop program that builds each customer's quote from the surplus stock:
it finds the lot, calculates the price from the customer's margin, warns when the negotiation
goes past the limit, and generates the PDF cover sheet.**

</div>

---

## 📑 Navigation

[Overview](#-overview) · [By the numbers](#-by-the-numbers) · [Screenshots](#-screenshots) · [Features](#-features) · [How the price is calculated](#-how-the-price-is-calculated) · [Architecture](#-architecture) · [Data model](#-data-model) · [How it was built](#-how-it-was-built)

---

## 🎯 Overview

| ❌ Problem | 💡 Solution | ✅ Result |
|---|---|---|
| The quote was built in a spreadsheet with dozens of chained lookups, formulas pointing to another workbook, and a wrongly fetched entry date | A dedicated program that reads the stock exported from the ERP and the margin table per customer, and calculates everything in a single, tested rule | Numbered quote, price always checked against the discount limit, PDF cover sheet ready, and history kept |
| The same coil appears on several stock lines (cut to different widths) and the lookup picked the first one | Line-selection rule: typed width → smallest line that covers the order → largest available → the salesperson chooses | Never adds up lines or mixes measurements from different lots |
| Anyone could change a customer's margin without a trace | Margin editable on screen, with **version + who saved + when** | Every change has authorship and edit conflicts are detected |

```mermaid
mindmap
  root((Surplus<br/>quotes))
    Input
      ERP stock
      Margin per customer
    Rules
      Repeated lot
      Cost and ICMS
      Freight and payment term
      Negotiation margin
    Output
      Numbered quote
      PDF cover sheet
      History and Recycle Bin
    Quality
      74 tests
      Daily backup
      Edit conflict
```

---

## ⏱️ Impact: Before × After

| Task | ⏳ Before | ⚡ After | 📉 Gain |
|---|---|---|---|
| Building and analysing a quote | Spreadsheet with dozens of chained lookups; analyses took great effort and could take **hours** | **Seconds**, with a single tested rule set | ⚡ From hours to seconds |
| Range of possible analyses | Limited by how hard each analysis was to build | Much wider: margin per customer, lot choice, cost, ICMS tax, freight and lead time | 🔍 More analysis opportunities |

> Times are **estimated averages** per task.

---

## 📊 By the numbers

| Indicator | Value |
|---|---|
| Automated tests | **74** (rules, database, spreadsheet reading, window and cover sheet) |
| Program code | ~**1,700** lines in 25 Python files |
| Test code | ~**650** lines |
| Stock reading (≈2,500 lines) | **0.5 s** |
| Layers | 3 (interface → rules → data) |
| Backup | 1 copy per day, keeps the last 14 |

---

## 📸 Screenshots

> All pictures use **fictitious data** (made-up customers, lots and prices), with no logo and no company name.

![Quote in dark mode](docs/telas/01_orcamento_escuro.png)
*Main screen: price calculated before the negotiation, equivalent discount on each line, and a yellow warning when it goes past the limit.*

| | |
|:--:|:--:|
| ![Light mode](docs/telas/02_orcamento_claro.png) | ![Lot warnings](docs/telas/03_lote_repetido_e_avisos.png) |
| *Light mode, chosen per person* | *A repeated lot asks for the width; a nonexistent lot is flagged* |
| ![Customer margin](docs/telas/04_margem_do_cliente.png) | ![Saved quotes](docs/telas/05_orcamentos_salvos.png) |
| *Editable customer margin, with the negotiation margin calculated* | *Saved quotes, search and Recycle Bin with restore* |

![PDF cover sheet](docs/telas/06_capa_em_pdf.png)
*PDF cover sheet (A4 landscape): never shows cost, margin or floor price.*

---

## ✨ Features

- 📦 **ERP stock** read straight from the exported spreadsheet, ignoring the index line at the end.
- 🔎 **Repeated lot resolved by rule**: typed width, then the smallest line that covers the order; without a width, the person chooses by clicking the line.
- 👤 **Margin per customer** imported from the margin table (realized margin weighted by kg) and **editable on screen**, with version, author and date. Re-importing does not overwrite what was adjusted by hand.
- 💲 **Real-time price**: cost, floor and initial price per kg, changing along with the **freight** (per region) and the **payment term**.
- 🤝 **Negotiation**: the salesperson types the price; the program shows the real margin and equivalent discount.
- 🟡 **Warning for discount above the limit**: it proceeds, but requires the "Approved by" field to generate the PDF.
- 🧾 **Quote number** per year (`001/26`); each item keeps a **stock snapshot** from the moment it was saved.
- 📄 **PDF cover sheet** ready to send to the customer.
- 🗑️ **Recycle Bin**: deleting sends to the Recycle Bin, from where it can be restored.
- 🌗 **Light and dark mode**, chosen per Windows user.
- 💾 **Automatic daily backup** of the database.
- ✔ **SAVE feedback** next to the button: spinning icon while saving, green ✔ or red ✖ with the reason.

---

## 🧮 How the price is calculated

```mermaid
flowchart LR
    A[Stock price] -->|× inbound ICMS factor| B[Cost]
    B -->|× 1 + customer margin| C[Base]
    C -->|+ freight R$/kg| D[Base + freight]
    D -->|× payment term factor| E[Gross floor]
    E -->|× 1 + negotiation margin| F[Initial price]
    F -->|salesperson types the price| G[Negotiated price]
    G --> H{Discount ≤ negotiation<br/>margin?}
    H -->|yes| I[✅ proceeds]
    H -->|no| J[🟡 warning + approval]
```

| Step | Rule |
|---|---|
| **Cost** | unit price × ICMS factor (0% → 1.0; above 0 → `(1 − ICMS) × (1 − PIS/COFINS)`), for any rate |
| **Negotiation margin** | 10% of the customer margin (absolute value, so that a negative margin also has room) |
| **Floor** | initial price − base × negotiation margin (maximum discount) |
| **Equivalent discount** | (initial price − negotiated) ÷ base |
| **Outside the calculation** | ICMS on the sale price, IPI and service (shown only as information on the cover sheet) |

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Interface["🖥️ Interface (PySide6)"]
        J[Main window]
        D[Dialogs: margin, open, Recycle Bin]
        C[PDF cover sheet]
    end
    subgraph Regras["⚙️ Rules (no screen)"]
        P[Price]
        L[Repeated lot]
        O[Quote lines]
    end
    subgraph Dados["🗄️ Data"]
        E[Stock reader]
        M[Margin reader]
        R[(SQLite repositories)]
        B[Daily backup]
    end
    Interface --> Regras --> Dados
```

The business rule does not know the screen, and the screen does not know the database: each layer can be tested and replaced on its own.

| Technology | Use in the project |
|---|---|
| **Python 3.12** | Program language |
| **PySide6 (Qt)** | Desktop interface, editable table, light/dark mode, PDF generation |
| **SQLite** | Margins and quotes, in traditional journal mode (compatible with a network folder) |
| **openpyxl** | Reading the stock and margin spreadsheets |
| **pytest** | 74 tests, including the window in offscreen mode |
| **Ruff** | Code standardization and checking |
| **PyInstaller** | Packaging into `.exe` (next step) |

---

## 🗃️ Data model

```mermaid
erDiagram
    MARGEM_CLIENTE {
        text cliente
        real margem
        text origem
        int versao
        text alterado_por
        text alterado_em
    }
    ORCAMENTO ||--|{ ITEM : contem
    ORCAMENTO {
        int ano
        int seq
        text numero
        text cliente
        text estado
        int versao
    }
    ITEM {
        text lote
        real kg
        real negociado
        real custo
        real piso
        real espessura
        real largura
        text acabamento
    }
```

- **Version on every record**: when saving a version that is no longer the current one, the program asks whether to show what was saved, save over it, or go back.
- **Logical deletion**: nothing is erased immediately; it goes to the Recycle Bin.
- Database behind a repository class, so it can be swapped in the future.

---

## 🛠️ How it was built

- Business rules written **first as tests**, using the numbers from the source spreadsheet as a cross-check.
- Independent layers and an interface tested without opening a window.
- Evolution in small steps, with descriptive commits.
- Own look ("Gray"): sidebar, Trebuchet MS font, dark gray and light gray in the dark and light modes.

### 🗺️ Roadmap

- [x] Project created (folder, environment, Git)
- [x] Stock reader and repeated-lot rule
- [x] Margins per customer (import and editing with version)
- [x] Price calculation, with freight, payment term and negotiation margin
- [x] Main screen, save with number, open, Recycle Bin, PDF cover sheet and daily backup
- [x] SAVE feedback with icon
- [ ] Package as `.exe`
- [ ] Fine-tuning of the cover sheet
- [ ] Service and quantity table in the price (if they turn out to be needed)

---

## 🧠 Skills demonstrated

Modern Python · desktop interface with Qt · business-rule modeling · automated testing · SQLite with versioning and conflict control · PDF generation · spreadsheet reading · layered architecture · interface design with light and dark theme.

<div align="center">

**From stock to quote in seconds, with the price always within the agreed limit.**

</div>
