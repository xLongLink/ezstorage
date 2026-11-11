from longlink import LongLink
from src.routes import (
    bills,
    reports,
    accounts,
    contacts,
    invoices,
    transfers,
    unmatches,
    categories,
    transactions,
    reconciliations,
)

app = LongLink()
app.include_router(accounts.router)
app.include_router(contacts.router)
app.include_router(categories.router)
app.include_router(invoices.router)
app.include_router(bills.router)
app.include_router(transfers.router)
app.include_router(transactions.router)
app.include_router(reconciliations.router)
app.include_router(reports.router)
app.include_router(unmatches.router)
app.include_view("overview.jsx", label="Overview", icon="layout-dashboard")
app.include_view("banking.jsx", label="Money in / out", icon="landmark")
app.include_view("reconciliation.jsx", label="Reconciliation", icon="list-check")
app.include_view("sales.jsx", label="Invoices", icon="receipt")
app.include_view("purchases.jsx", label="Purchases", icon="shopping-cart")
app.include_view("contacts.jsx", label="Contacts", icon="contact")
app.include_view("accounting.jsx", label="Accounting", icon="book-open")
app.include_view("taxes.jsx", label="Taxes", icon="percent")
app.include_view("reports.jsx", label="Reports", icon="chart-no-axes-combined")
app.include_view("documents.jsx", label="Documents", icon="files")
app.include_view("settings.jsx", label="Settings", icon="settings")
