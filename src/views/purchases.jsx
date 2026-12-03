/** Registers a supplier bill. */
function BillForm({ suppliers, onClose }) {
    const form = useForm('/api/bills', { onSuccess: onClose });

    /** Keeps rejected submissions in the form's error state. */
    async function submit(event) {
        event.preventDefault();
        try {
            await form.submit(new FormData(event.currentTarget));
        } catch {
            // The SDK reports failures and stores the message in formState.
        }
    }

    return (
        <Form onSubmit={submit}>
            <Stack gap={3} inert={form.formState.isSubmitting}>
                <Input name="number" label="Supplier reference" maxLength={100} required type="text" />
                <Select
                    name="contact_id"
                    label="Supplier"
                    options={suppliers.map((contact) => ({ value: String(contact.id), label: contact.name }))}
                    required
                />
                <Input name="issued_on" label="Issue date" required type="date" />
                <Input name="due_on" label="Due date" required type="date" />
                <Input
                    name="amount"
                    label="Total amount"
                    min={0.01}
                    max={999999999.99}
                    step={0.01}
                    required
                    type="number"
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary" disabled={suppliers.length === 0}>
                        Register bill
                    </Button>
                </Stack>
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Records a bill payment. */
function BillPaymentForm({ paymentBill, requestId, today, accounts, categories, onClose }) {
    const form = useForm(`/api/bills/${paymentBill.id}/payment?request_id=${requestId}`, { onSuccess: onClose });

    /** Keeps rejected submissions in the form's error state. */
    async function submit(event) {
        event.preventDefault();
        try {
            await form.submit(new FormData(event.currentTarget));
        } catch {
            // The SDK reports failures and stores the message in formState.
        }
    }

    return (
        <Form onSubmit={submit}>
            <Stack gap={3} inert={form.formState.isSubmitting}>
                <Stack gap={2}>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Bill</Text>
                        <Text>{paymentBill.number}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Outstanding</Text>
                        <Text>{(paymentBill.outstanding_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Input
                    name="amount"
                    label="Payment amount"
                    defaultValue={paymentBill.outstanding_cents / 100}
                    min={0.01}
                    max={paymentBill.outstanding_cents / 100}
                    step={0.01}
                    required
                    type="number"
                />
                <Input
                    name="paid_on"
                    label="Payment date"
                    min={paymentBill.issued_on}
                    max={today}
                    required
                    type="date"
                />
                <Select
                    name="account_id"
                    label="Paying account"
                    options={accounts.map((account) => ({ value: String(account.id), label: account.name }))}
                    defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined}
                    required
                />
                <Select
                    name="category_id"
                    label="Category"
                    defaultValue=""
                    options={[
                        { value: '', label: 'Uncategorized' },
                        ...categories.map((category) => ({ value: String(category.id), label: category.name }))
                    ]}
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Record payment
                    </Button>
                </Stack>
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Matches a payment to a bill. */
function BillMatchForm({ matchBill, payments, accounts, onClose }) {
    const form = useForm(`/api/bills/${matchBill.id}/match`, { onSuccess: onClose });

    /** Keeps rejected submissions in the form's error state. */
    async function submit(event) {
        event.preventDefault();
        try {
            await form.submit(new FormData(event.currentTarget));
        } catch {
            // The SDK reports failures and stores the message in formState.
        }
    }

    return (
        <Form onSubmit={submit}>
            <Stack gap={3} inert={form.formState.isSubmitting}>
                <Stack gap={2}>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Bill</Text>
                        <Text>{matchBill.number}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Outstanding</Text>
                        <Text>{(matchBill.outstanding_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Select
                    name="transaction_id"
                    label="Payment"
                    options={payments.map((entry) => ({
                        value: String(entry.id),
                        label: `${entry.date} · ${accounts.find((account) => account.id === entry.account_id)?.name} · ${entry.description} · ${(entry.amount_cents / 100).toFixed(2)} (#${entry.id})`
                    }))}
                    required
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary" disabled={payments.length === 0}>
                        Match payment
                    </Button>
                </Stack>
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Unmatches a payment from a bill. */
function BillUnmatchForm({ unmatchPayment, onClose }) {
    const form = useForm(
        `/api/bills/${unmatchPayment.bill_id}/unmatch?request_id=${unmatchPayment.request_id}&transaction_id=${unmatchPayment.id}&version=${unmatchPayment.allocation_version}`,
        { onSuccess: onClose }
    );

    /** Keeps rejected submissions in the form's error state. */
    async function submit(event) {
        event.preventDefault();
        try {
            await form.submit(new FormData(event.currentTarget));
        } catch {
            // The SDK reports failures and stores the message in formState.
        }
    }

    return (
        <Form onSubmit={submit}>
            <Stack gap={3} inert={form.formState.isSubmitting}>
                <Text>
                    Transaction #{unmatchPayment.id} · {unmatchPayment.description} ·{' '}
                    {(unmatchPayment.amount_cents / 100).toFixed(2)}
                </Text>
                <Input name="reason" label="Reason" maxLength={500} required type="text" />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Unmatch payment
                    </Button>
                </Stack>
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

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
    const [paymentContext, setPaymentContext] = useState(null);
    const [matchBillId, setMatchBillId] = useState(null);
    const [historyBillId, setHistoryBillId] = useState(null);
    const [unmatchPayment, setUnmatchPayment] = useState(null);
    const paymentBill = bills.find((bill) => bill.id === paymentContext?.id) || null;
    const matchBill = bills.find((bill) => bill.id === matchBillId) || null;
    const historyBill = bills.find((bill) => bill.id === historyBillId) || null;
    const suppliers = contacts.filter(
        (contact) => contact.archived_at === null && (contact.role === 'supplier' || contact.role === 'both')
    );
    const paymentHistory =
        historyBill === null
            ? []
            : [
                  ...cashbook.entries
                      .filter((entry) => entry.bill_id === historyBill.id)
                      .flatMap((entry) => [
                          {
                              id: `payment-${entry.id}`,
                              date: entry.date,
                              status: 'Paid',
                              entry,
                              reason: null,
                              canUnmatch: entry.voided_at === null
                          },
                          ...(entry.voided_at === null
                              ? []
                              : [
                                    {
                                        id: `void-${entry.id}`,
                                        date: entry.voided_at,
                                        status: 'Voided',
                                        entry,
                                        reason: entry.void_reason,
                                        canUnmatch: false
                                    }
                                ])
                      ]),
                  ...unmatches
                      .filter((event) => event.bill_id === historyBill.id)
                      .map((event) => ({
                          id: `unmatch-${event.id}`,
                          date: event.created_at,
                          status: 'Unmatched',
                          entry: cashbook.entries.find((entry) => entry.id === event.transaction_id),
                          transaction_id: event.transaction_id,
                          reason: event.reason,
                          canUnmatch: false
                      }))
              ].sort((left, right) => new Date(left.date).getTime() - new Date(right.date).getTime());
    const payments =
        matchBill === null
            ? []
            : cashbook.entries.filter(
                  (entry) =>
                      entry.direction === 'out' &&
                      entry.voided_at === null &&
                      entry.bill_id === null &&
                      entry.invoice_id === null &&
                      entry.amount_cents <= matchBill.outstanding_cents &&
                      entry.date >= matchBill.issued_on &&
                      entry.date <= today
              );
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Bills</Heading>
                <Button variant="primary" disabled={suppliers.length === 0} onClick={() => setIsOpen(true)}>
                    <Icon icon="plus" />
                    Register bill
                </Button>
            </Stack>
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Reference</TableHead>
                        <TableHead scope="col">Supplier</TableHead>
                        <TableHead scope="col">Issue date</TableHead>
                        <TableHead scope="col">Due date</TableHead>
                        <TableHead scope="col">Amount</TableHead>
                        <TableHead scope="col">Paid</TableHead>
                        <TableHead scope="col">Outstanding</TableHead>
                        <TableHead scope="col">Status</TableHead>
                        <TableHead scope="col">Settled on</TableHead>
                        <TableHead scope="col">History</TableHead>
                        <TableHead scope="col">Payment</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {bills.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{row.number}</TableCell>
                            <TableCell>{row.supplier}</TableCell>
                            <TableCell>{row.issued_on}</TableCell>
                            <TableCell>{row.due_on}</TableCell>
                            <TableCell>{(row.amount_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{(row.paid_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{(row.outstanding_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{`${row.status === 'paid' ? 'Paid' : row.status === 'partially_paid' ? 'Partially paid' : 'Unpaid'}${row.overdue ? ' · Overdue' : ''}`}</TableCell>
                            <TableCell>{row.paid_on || '—'}</TableCell>
                            <TableCell>
                                <Button onClick={() => setHistoryBillId(row.id)} variant="outline">
                                    Details and payments
                                </Button>
                            </TableCell>
                            <TableCell>
                                {row.outstanding_cents === 0 ? null : (
                                    <Stack direction="horizontal" gap={2}>
                                        <Button onClick={() => setMatchBillId(row.id)} variant="outline">
                                            Match existing payment
                                        </Button>
                                        <Button
                                            disabled={accounts.length === 0 || row.issued_on > today}
                                            onClick={() =>
                                                setPaymentContext({ id: row.id, request_id: crypto.randomUUID() })
                                            }
                                            variant="outline"
                                        >
                                            Record payment
                                        </Button>
                                    </Stack>
                                )}
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Dialog title="Register bill" onOpenChange={setIsOpen} open={isOpen}>
                {isOpen && <BillForm suppliers={suppliers} onClose={() => setIsOpen(false)} />}
            </Dialog>
            <Dialog
                title="Record payment"
                onOpenChange={(open) => {
                    if (!open) setPaymentContext(null);
                }}
                open={paymentBill !== null}
            >
                {paymentBill !== null && (
                    <BillPaymentForm
                        key={paymentContext.request_id}
                        paymentBill={paymentBill}
                        requestId={paymentContext.request_id}
                        today={today}
                        accounts={accounts}
                        categories={categories}
                        onClose={() => setPaymentContext(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title="Match existing payment"
                onOpenChange={(open) => {
                    if (!open) setMatchBillId(null);
                }}
                open={matchBill !== null}
            >
                {matchBill !== null && (
                    <BillMatchForm
                        key={matchBill.id}
                        matchBill={matchBill}
                        payments={payments}
                        accounts={accounts}
                        onClose={() => setMatchBillId(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title={historyBill === null ? 'Details and payments' : `Bill ${historyBill.number}`}
                onOpenChange={(open) => {
                    if (!open) setHistoryBillId(null);
                }}
                open={historyBill !== null}
            >
                {historyBill !== null && (
                    <Stack gap={3}>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Supplier</Text>
                                <Text>{historyBill.supplier}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Email</Text>
                                <Text>{historyBill.email || '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Tax ID</Text>
                                <Text>{historyBill.tax_id || '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Billing address</Text>
                                <Text>{historyBill.billing_address || '—'}</Text>
                            </Stack>
                        </Stack>
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead scope="col">Date</TableHead>
                                    <TableHead scope="col">Transaction</TableHead>
                                    <TableHead scope="col">Account</TableHead>
                                    <TableHead scope="col">Category</TableHead>
                                    <TableHead scope="col">Amount</TableHead>
                                    <TableHead scope="col">Status</TableHead>
                                    <TableHead scope="col">Reason</TableHead>
                                    <TableHead scope="col">Allocation</TableHead>
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {paymentHistory.map((row) => (
                                    <TableRow key={row.id}>
                                        <TableCell>{row.date}</TableCell>
                                        <TableCell>{`#${row.entry?.id ?? row.transaction_id} · ${row.entry?.description || '—'}`}</TableCell>
                                        <TableCell>
                                            {accounts.find((account) => account.id === row.entry?.account_id)?.name ||
                                                '—'}
                                        </TableCell>
                                        <TableCell>
                                            {categories.find((category) => category.id === row.entry?.category_id)
                                                ?.name || 'Uncategorized'}
                                        </TableCell>
                                        <TableCell>
                                            {row.entry ? (row.entry.amount_cents / 100).toFixed(2) : '—'}
                                        </TableCell>
                                        <TableCell>{row.status}</TableCell>
                                        <TableCell>{row.reason || '—'}</TableCell>
                                        <TableCell>
                                            {row.canUnmatch ? (
                                                <Button
                                                    onClick={() =>
                                                        setUnmatchPayment({
                                                            ...row.entry,
                                                            request_id: crypto.randomUUID()
                                                        })
                                                    }
                                                    variant="outline"
                                                >
                                                    Unmatch
                                                </Button>
                                            ) : null}
                                        </TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                        <Link href="/banking" variant="outline">
                            Correct payments in Money in / out
                        </Link>
                    </Stack>
                )}
            </Dialog>
            <Dialog
                title="Unmatch payment"
                onOpenChange={(open) => {
                    if (!open) setUnmatchPayment(null);
                }}
                open={unmatchPayment !== null}
            >
                {unmatchPayment !== null && (
                    <BillUnmatchForm unmatchPayment={unmatchPayment} onClose={() => setUnmatchPayment(null)} />
                )}
            </Dialog>
        </Stack>
    );
}
