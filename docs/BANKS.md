# Bank Configuration Guide

This document explains how to configure different banks in the application and how to add new ones. 

## Overview

The application uses bank-specific keyword patterns to identify income and expense transactions. Each bank has its own configuration that includes:

- **Income keywords** - Words that indicate money coming in
- **Expense keywords** - Words that indicate money going out  
- **Category rules** - How to classify transactions by type

When you upload a bank statement, the application automatically detects which bank it came from and applies the corresponding rules.

## Supported Banks

### CaixaBank (Default)

Spanish bank using semicolon-separated CSV format.

**Income Keywords:**
- bizum recibido
- nómina
- nomina (trf)
- ingreso
- salary
- ingreso cajero
- traspaso
- transferencia
- devolucion
- ok mobility

**Expense Keywords:**
- bizum enviado
- transferencia ent
- trf.
- trf.internacional

**File Format:**
```
Concepto;Fecha;Importe;Saldo
BIZUM RECIBIDO;03/12/2025;17,66EUR;10.349,50EUR
MERCADONA C/AGER;09/12/2025;-25,62EUR;10.214,79EUR
```

### BBVA

Spanish bank with specific transaction naming conventions.

**Income Keywords:**
- transferencia recibida
- traspaso recibido
- nómina
- ingreso
- bizum recibido

**Expense Keywords:**
- transferencia emitida
- traspaso emitido
- bizum enviado

### Santander

Spanish bank using simple transaction categories.

**Income Keywords:**
- abono
- ingreso
- nómina
- bizum

**Expense Keywords:**
- cargo
- pago
- transferencia

### ING

Spanish bank with direct payment terminology.

**Income Keywords:**
- ingreso
- nómina
- transferencia recibida

**Expense Keywords:**
- pago
- transferencia emitida
- compra

### Generic

Default fallback configuration for any bank not explicitly configured.

**Income Keywords:**
- ingreso
- recibido
- transfer
- nomina

**Expense Keywords:**
- pago
- cargo
- enviado

## Transaction Categories

All banks use the same category system for classifying expenses:

- **rent** - House rentals, mortgages, housing payments
- **groceries** - Food shopping, supermarkets, markets
- **transport** - Fuel, public transportation, taxis, parking
- **restaurants** - Dining out, cafes, food delivery
- **subscriptions** - Streaming services, software, memberships
- **utilities** - Electricity, water, gas, internet, phone bills
- **health** - Pharmacies, doctors, dentists, insurance
- **shopping** - Retail purchases, clothing, electronics
- **entertainment** - Movies, concerts, hotels, travel bookings
- **services** - Haircuts, gyms, cleaning, repairs
- **clothing** - Apparel and footwear (some configurations)
- **other** - Unclassified transactions

## How It Works

### Transaction Processing Flow

1. **File Upload** - User uploads CSV or Excel file
2. **Bank Detection** - System identifies the bank format
3. **Parsing** - Data is extracted and normalized
4. **Amount Correction** - Signs are corrected based on keywords
5. **Categorization** - Each transaction is assigned a category
6. **Analysis** - Totals and summaries are calculated

### Sign Correction Logic

The application uses smart sign correction:

- If a transaction contains income keywords, it's treated as positive (money in)
- If a transaction contains expense keywords, it's treated as negative (money out)
- The original sign in the file can be wrong; keywords override it

**Example:**
```
Description: "BIZUM RECIBIDO"
Amount in file: -100.00 (wrong sign)
Corrected amount: +100.00 (because income keyword detected)
```

### Date and Format Handling

The application automatically handles:
- European number formats (comma as decimal, period as thousands separator)
- Currency symbols (EUR, €, $)
- Various date formats (DD/MM/YYYY is assumed by default)
- Mixed formats in a single file

## Adding a New Bank

To add support for a new bank:

1. **Edit the configuration file:**
   ```
   app/services/bank_config.py
   ```

2. **Add an entry to BANK_CONFIGS:**

```python
"nuevo_banco": {
    "name": "Nuevo Banco",
    "income_keywords": [
        "ingreso",
        "abono",
        "transferencia recibida",
        "nómina",
    ],
    "expense_keywords": [
        "cargo",
        "pago",
        "transferencia emitida",
    ],
    "categories": {
        "rent": ["alquiler", "hipoteca"],
        "groceries": ["supermercado", "mercado"],
        "transport": ["gasolina", "taxi", "autobús"],
        "restaurants": ["restaurante", "café", "bar"],
        "subscriptions": ["suscripción"],
        "utilities": ["luz", "agua", "gas"],
        "health": ["farmacia", "médico"],
        "shopping": ["compra", "tienda"],
        "entertainment": ["ocio", "hotel"],
        "services": ["servicios"],
    },
},
```

3. **Restart the application:**
   ```bash
   docker-compose restart
   ```

The new bank will automatically appear in the UI dropdown and be available in the API.

## Customizing Categories

You can modify category keywords for any bank without coding:

1. Open `app/services/bank_config.py`
2. Find the bank's categories section
3. Add or remove keywords as needed:

```python
"shopping": ["amazon", "zalando", "decathlon", "ikea", "h&m"]
```

Changes take effect after restarting the application.

## Common Issues

### Transactions Not Being Recognized as Income

**Problem:** A transaction that should be income is being treated as an expense.

**Solution:** Check the keywords list for that bank. Add the transaction description keyword to the appropriate list.

### Amounts Have Wrong Signs

**Problem:** Amounts appear with the opposite sign.

**Solution:** The amount is likely not being matched by keywords. Add the relevant keyword to either `income_keywords` or `expense_keywords`.

### Transactions Miscategorized

**Problem:** A transaction is in the wrong category.

**Solution:** Add the transaction keyword to the correct category, or move it from one category to another.

## Testing Your Configuration

To test if a new bank configuration works correctly:

1. Upload a small test file with a few transactions
2. Check the results:
   - Verify income is marked as positive
   - Verify expenses are marked as negative
   - Verify categories are correct

## Bank Format Examples

### CaixaBank CSV
```
Concepto;Fecha;Importe;Saldo
BIZUM ENVIADO;14/12/2025;-7,00EUR;10.149,90EUR
MERCADONA C/AGER;09/12/2025;-25,62EUR;10.214,79EUR
BIZUM RECIBIDO;03/12/2025;17,66EUR;10.349,50EUR
NOMINA (TRF);27/11/2025;1.400,94EUR;10.534,90EUR
```

### Generic CSV
```
date,amount,description
2025-12-01,150.00,Salary
2025-12-02,-45.50,Groceries
2025-12-03,-25.00,Restaurant
```

### Excel
Same structure as CSV, just in Excel format (.xlsx)

## Additional Resources

- See [../README.md](../README.md) for general application information
- See [FAQ.md](FAQ.md) for troubleshooting
- Check `app/services/bank_config.py` for complete configuration examples
