from longlink import LongLink

app = LongLink()
app.include_view("overview.jsx", label="Overview", icon="layout-dashboard")
app.include_view("sales.jsx", label="Sales", icon="receipt")
app.include_view("purchases.jsx", label="Purchases", icon="shopping-cart")
app.include_view("banking.jsx", label="Banking", icon="landmark")
app.include_view("contacts.jsx", label="Contacts", icon="contact")
app.include_view("accounting.jsx", label="Accounting", icon="book-open")
app.include_view("taxes.jsx", label="Taxes", icon="percent")
app.include_view("reports.jsx", label="Reports", icon="chart-no-axes-combined")
app.include_view("documents.jsx", label="Documents", icon="files")
