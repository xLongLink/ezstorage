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
            <Grid gap={4} align="stretch" columns={{ base: 1, md: 2, lg: 3 }}>
                <Card href="/banking" label="View money in and out">
                    <Stack gap={3}>
                        <Heading level={2}>Money in / out</Heading>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Net movement · all time</Text>
                                <Text>{(cashbook.net_cents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Account balances</Text>
                                <Text>{(balanceCents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Money in</Text>
                                <Text>{(cashbook.total_in_cents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Money out</Text>
                                <Text>{(cashbook.total_out_cents / 100).toFixed(2)}</Text>
                            </Stack>
                        </Stack>
                    </Stack>
                </Card>
                <Card href="/sales" label="View customer invoices">
                    <Stack gap={3}>
                        <Heading level={2}>Invoices</Heading>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Awaiting payment</Text>
                                <Text>{(outstandingCents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Open invoices</Text>
                                <Text>{openInvoices.length}</Text>
                            </Stack>
                        </Stack>
                    </Stack>
                </Card>
                <Card href="/purchases" label="View supplier bills">
                    <Stack gap={3}>
                        <Heading level={2}>Bills</Heading>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">To pay</Text>
                                <Text>{(payableCents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Open bills</Text>
                                <Text>{openBills.length}</Text>
                            </Stack>
                        </Stack>
                    </Stack>
                </Card>
            </Grid>
        </Stack>
    );
}
