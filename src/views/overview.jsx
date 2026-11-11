/** Presents the current financial summary as one card collection. */
export default function Overview() {
    const [cashbook] = useApi('/api/transactions');
    const [invoices] = useApi('/api/invoices');
    const [bills] = useApi('/api/bills');
    const [accounts] = useApi('/api/accounts');
    const balanceCents = accounts.reduce((total, account) => total + account.balance_cents, 0);
    const openInvoices = invoices.filter((invoice) => invoice.outstanding_cents > 0);
    const outstandingCents = openInvoices.reduce((total, invoice) => total + invoice.outstanding_cents, 0);
    const openBills = bills.filter((bill) => bill.outstanding_cents > 0);
    const payableCents = openBills.reduce((total, bill) => total + bill.outstanding_cents, 0);

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Overview</Heading>
            <Grid columns={{ minWidth: 280, max: 3 }} gap={4} align="stretch">
                <Card href="/banking" label="View money in and out" height="100%">
                    <Stack gap={3}>
                        <Heading level={2}>Money in / out</Heading>
                        <MetadataList>
                            <MetadataListItem label="Net movement · all time">{(cashbook.net_cents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Account balances">{(balanceCents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Money in">{(cashbook.total_in_cents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Money out">{(cashbook.total_out_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                    </Stack>
                </Card>
                <Card href="/sales" label="View customer invoices" height="100%">
                    <Stack gap={3}>
                        <Heading level={2}>Invoices</Heading>
                        <MetadataList>
                            <MetadataListItem label="Awaiting payment">{(outstandingCents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Open invoices">{openInvoices.length}</MetadataListItem>
                        </MetadataList>
                    </Stack>
                </Card>
                <Card href="/purchases" label="View supplier bills" height="100%">
                    <Stack gap={3}>
                        <Heading level={2}>Bills</Heading>
                        <MetadataList>
                            <MetadataListItem label="To pay">{(payableCents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Open bills">{openBills.length}</MetadataListItem>
                        </MetadataList>
                    </Stack>
                </Card>
            </Grid>
        </Stack>
    );
}
