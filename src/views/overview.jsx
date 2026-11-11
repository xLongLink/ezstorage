/** Links to cash movements and invoices with their current totals. */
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
                    <Stack gap={4}>
                        <Heading level={2}>Money in / out</Heading>
                        <Stack gap={1}>
                            <Text color="secondary">Net movement · all time</Text>
                            <Heading level={3}>{(cashbook.net_cents / 100).toFixed(2)}</Heading>
                        </Stack>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text color="secondary">Account balances</Text>
                                <Text>{(balanceCents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text color="secondary">Money in</Text>
                                <Text>{(cashbook.total_in_cents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text color="secondary">Money out</Text>
                                <Text>{(cashbook.total_out_cents / 100).toFixed(2)}</Text>
                            </Stack>
                        </Stack>
                    </Stack>
                </Card>
                <Card href="/sales" label="View customer invoices" height="100%">
                    <Stack gap={4}>
                        <Heading level={2}>Invoices</Heading>
                        <Stack gap={1}>
                            <Text color="secondary">Awaiting payment</Text>
                            <Heading level={3}>{(outstandingCents / 100).toFixed(2)}</Heading>
                        </Stack>
                        <Text color="secondary">
                            {openInvoices.length} open {openInvoices.length === 1 ? 'invoice' : 'invoices'}
                        </Text>
                    </Stack>
                </Card>
                <Card href="/purchases" label="View supplier bills" height="100%">
                    <Stack gap={4}>
                        <Heading level={2}>Bills</Heading>
                        <Stack gap={1}>
                            <Text color="secondary">To pay</Text>
                            <Heading level={3}>{(payableCents / 100).toFixed(2)}</Heading>
                        </Stack>
                        <Text color="secondary">
                            {openBills.length} open {openBills.length === 1 ? 'bill' : 'bills'}
                        </Text>
                    </Stack>
                </Card>
            </Grid>
        </Stack>
    );
}
