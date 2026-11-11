/** Registers supplier bills and settles them with outgoing cash movements. */
export default function Purchases() {
    const today = new Date().toISOString().slice(0, 10);
    const [bills] = useApi('/api/bills');
    const [contacts] = useApi('/api/contacts');
    const [categories] = useApi('/api/categories');
    const [accounts] = useApi('/api/accounts');
    const [cashbook] = useApi('/api/transactions');
    const [unmatches] = useApi('/api/unmatches');
    const [isOpen, setIsOpen] = useState(false);
    const [paymentBill, setPaymentBill] = useState(null);
    const [matchBill, setMatchBill] = useState(null);
    const [historyBillId, setHistoryBillId] = useState(null);
    const [unmatchPayment, setUnmatchPayment] = useState(null);
    const historyBill = bills.find((bill) => bill.id === historyBillId) || null;
    const suppliers = contacts.filter((contact) => contact.archived_at === null && (contact.role === 'supplier' || contact.role === 'both'));
    const billPayments = historyBill === null ? [] : cashbook.entries.filter((entry) => entry.bill_id === historyBill.id);
    const billUnmatches = unmatches.filter((event) => event.bill_id === historyBillId);
    const payments = matchBill === null ? [] : cashbook.entries.filter((entry) => (
        entry.direction === 'out'
        && entry.voided_at === null
        && entry.bill_id === null
        && entry.invoice_id === null
        && entry.amount_cents <= matchBill.outstanding_cents
        && entry.date >= matchBill.issued_on
        && entry.date <= today
    ));

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Bills</Heading>
                <Button label="Register bill" icon="plus" variant="primary" disabled={suppliers.length === 0} onClick={() => setIsOpen(true)} />
            </Stack>
            {suppliers.length === 0 && (
                <Stack gap={2}>
                    <EmptyState title="No active suppliers" />
                    <Button label="Manage contacts" href="/contacts" />
                </Stack>
            )}
            <Table
                data={bills}
                columns={[
                    { key: 'number', header: 'Reference' },
                    { key: 'supplier', header: 'Supplier' },
                    { key: 'issued_on', header: 'Issue date' },
                    { key: 'due_on', header: 'Due date' },
                    { key: 'amount_cents', header: 'Amount', renderCell: (bill) => (bill.amount_cents / 100).toFixed(2) },
                    { key: 'paid_cents', header: 'Paid', renderCell: (bill) => (bill.paid_cents / 100).toFixed(2) },
                    { key: 'outstanding_cents', header: 'Outstanding', renderCell: (bill) => (bill.outstanding_cents / 100).toFixed(2) },
                    { key: 'status', header: 'Status', renderCell: (bill) => `${bill.status === 'paid' ? 'Paid' : bill.status === 'partially_paid' ? 'Partially paid' : 'Unpaid'}${bill.overdue ? ' · Overdue' : ''}` },
                    { key: 'paid_on', header: 'Settled on', renderCell: (bill) => bill.paid_on || '—' },
                    { key: 'history', header: 'History', renderCell: (bill) => <Button label="Details and payments" onClick={() => setHistoryBillId(bill.id)} /> },
                    {
                        key: 'payment',
                        header: 'Payment',
                        renderCell: (bill) => bill.outstanding_cents === 0 ? null : (
                            <Stack direction="horizontal" gap={2}>
                                <Button label="Match existing payment" onClick={() => setMatchBill(bill)} />
                                <Button label="Record payment" disabled={accounts.length === 0 || bill.issued_on > today} onClick={() => setPaymentBill({ ...bill, request_id: crypto.randomUUID() })} />
                            </Stack>
                        ),
                    },
                ]}
            />
            <Dialog title="Register bill" isOpen={isOpen} onOpenChange={setIsOpen}>
                {isOpen && (
                    <Form action="/api/bills" onSuccess={() => setIsOpen(false)}>
                        <TextInput name="number" label="Supplier reference" maxLength={100} required />
                        <Selector name="contact_id" label="Supplier" options={suppliers.map((contact) => ({ value: String(contact.id), label: contact.name }))} required />
                        <DateInput name="issued_on" label="Issue date" required />
                        <DateInput name="due_on" label="Due date" required />
                        <NumberInput name="amount" label="Total amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setIsOpen(false)} />
                            <Button label="Register bill" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Record payment" isOpen={paymentBill !== null} onOpenChange={(open) => { if (!open) setPaymentBill(null); }}>
                {paymentBill !== null && (
                    <Form action={`/api/bills/${paymentBill.id}/payment?request_id=${paymentBill.request_id}`} onSuccess={() => setPaymentBill(null)}>
                        <Text>Bill {paymentBill.number} · Outstanding: {(paymentBill.outstanding_cents / 100).toFixed(2)}</Text>
                        <NumberInput name="amount" label="Payment amount" defaultValue={paymentBill.outstanding_cents / 100} min={0.01} max={paymentBill.outstanding_cents / 100} step={0.01} required />
                        <DateInput name="paid_on" label="Payment date" min={paymentBill.issued_on} max={today} required />
                        <Selector
                            name="account_id"
                            label="Paying account"
                            options={accounts.map((account) => ({ value: String(account.id), label: account.name }))}
                            defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined}
                            required
                        />
                        <Selector name="category_id" label="Category" defaultValue="" options={[{ value: '', label: 'Uncategorized' }, ...categories.map((category) => ({ value: String(category.id), label: category.name }))]} />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setPaymentBill(null)} />
                            <Button label="Record payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Match existing payment" isOpen={matchBill !== null} onOpenChange={(open) => { if (!open) setMatchBill(null); }}>
                {matchBill !== null && (
                    payments.length === 0 ? (
                        <EmptyState title="No matching payments" />
                    ) : (
                        <Form action={`/api/bills/${matchBill.id}/match`} onSuccess={() => setMatchBill(null)}>
                            <Text>Bill {matchBill.number} · Outstanding: {(matchBill.outstanding_cents / 100).toFixed(2)}</Text>
                            <Selector
                                name="transaction_id"
                                label="Payment"
                                options={payments.map((entry) => ({ value: String(entry.id), label: `${entry.date} · ${accounts.find((account) => account.id === entry.account_id)?.name} · ${entry.description} · ${(entry.amount_cents / 100).toFixed(2)} (#${entry.id})` }))}
                                required
                            />
                            <Stack direction="horizontal" justify="end" gap={2}>
                                <Button label="Cancel" onClick={() => setMatchBill(null)} />
                                <Button label="Match payment" type="submit" variant="primary" />
                            </Stack>
                        </Form>
                    )
                )}
            </Dialog>
            <Dialog title={historyBill === null ? 'Details and payments' : `Bill ${historyBill.number}`} isOpen={historyBill !== null} onOpenChange={(open) => { if (!open) setHistoryBillId(null); }}>
                {historyBill !== null && (
                    <Stack gap={3}>
                        <Text>Supplier: {historyBill.supplier}</Text>
                        <Text>Email: {historyBill.email || '—'}</Text>
                        <Text>Tax ID: {historyBill.tax_id || '—'}</Text>
                        <Text>Billing address: {historyBill.billing_address || '—'}</Text>
                        <Table
                            data={billPayments}
                            columns={[
                                { key: 'date', header: 'Date' },
                                { key: 'id', header: 'Transaction', renderCell: (entry) => `#${entry.id} · ${entry.description}` },
                                { key: 'account_id', header: 'Account', renderCell: (entry) => accounts.find((account) => account.id === entry.account_id)?.name },
                                { key: 'category_id', header: 'Category', renderCell: (entry) => categories.find((category) => category.id === entry.category_id)?.name || 'Uncategorized' },
                                { key: 'amount_cents', header: 'Amount', renderCell: (entry) => (entry.amount_cents / 100).toFixed(2) },
                                { key: 'status', header: 'Status', renderCell: (entry) => entry.voided_at ? 'Voided' : 'Paid' },
                                { key: 'void_reason', header: 'Void reason', renderCell: (entry) => entry.void_reason || '—' },
                                { key: 'unmatch', header: 'Allocation', renderCell: (entry) => entry.voided_at !== null ? null : <Button label="Unmatch" onClick={() => setUnmatchPayment({ ...entry, request_id: crypto.randomUUID() })} /> },
                            ]}
                        />
                        {billUnmatches.length > 0 && (
                            <Stack gap={2}>
                                <Heading level={2}>Unmatched payments</Heading>
                                <Table
                                    data={billUnmatches}
                                    columns={[
                                        { key: 'created_at', header: 'Unmatched at' },
                                        { key: 'transaction_id', header: 'Transaction', renderCell: (event) => `#${event.transaction_id} · ${cashbook.entries.find((entry) => entry.id === event.transaction_id)?.description || '—'}` },
                                        { key: 'amount', header: 'Amount', renderCell: (event) => { const entry = cashbook.entries.find((entry) => entry.id === event.transaction_id); return entry ? (entry.amount_cents / 100).toFixed(2) : '—'; } },
                                        { key: 'reason', header: 'Reason' },
                                    ]}
                                />
                            </Stack>
                        )}
                        <Button label="Correct payments in Money in / out" href="/banking" />
                    </Stack>
                )}
            </Dialog>
            <Dialog title="Unmatch payment" isOpen={unmatchPayment !== null} onOpenChange={(open) => { if (!open) setUnmatchPayment(null); }}>
                {unmatchPayment !== null && (
                    <Form action={`/api/bills/${unmatchPayment.bill_id}/unmatch?request_id=${unmatchPayment.request_id}&transaction_id=${unmatchPayment.id}&version=${unmatchPayment.allocation_version}`} onSuccess={() => setUnmatchPayment(null)}>
                        <Text>Transaction #{unmatchPayment.id} · {unmatchPayment.description} · {(unmatchPayment.amount_cents / 100).toFixed(2)}</Text>
                        <Text>Unmatching reopens the bill balance. The cash amount, date, account, category, and bank reconciliation stay unchanged. Match this existing payment again instead of recording another payment.</Text>
                        <TextInput name="reason" label="Reason" maxLength={500} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setUnmatchPayment(null)} />
                            <Button label="Unmatch payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
