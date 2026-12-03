/** Registers an invoice. */
function InvoiceForm({ customers, onClose }) {
    const form = useForm('/api/invoices', { onSuccess: onClose });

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
                <Input name="number" label="Invoice number" maxLength={100} required type="text" />
                <Select
                    name="contact_id"
                    label="Customer"
                    options={customers.map((contact) => ({ value: String(contact.id), label: contact.name }))}
                    defaultValue={customers.length === 1 ? String(customers[0].id) : undefined}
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
                    <Button type="submit" variant="primary" disabled={customers.length === 0}>
                        Register invoice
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

/** Records an invoice payment. */
function InvoicePaymentForm({ paymentInvoice, today, accounts, categories, onClose }) {
    const form = useForm(`/api/invoices/${paymentInvoice.id}/payment?request_id=${paymentInvoice.request_id}`, {
        onSuccess: onClose
    });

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
                        <Text tone="muted">Invoice</Text>
                        <Text>{paymentInvoice.number}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Outstanding</Text>
                        <Text>{(paymentInvoice.outstanding_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Input
                    name="amount"
                    label="Payment amount"
                    defaultValue={paymentInvoice.outstanding_cents / 100}
                    min={0.01}
                    max={paymentInvoice.outstanding_cents / 100}
                    step={0.01}
                    required
                    type="number"
                />
                <Input
                    name="paid_on"
                    label="Payment date"
                    min={paymentInvoice.issued_on}
                    max={today}
                    required
                    type="date"
                />
                <Select
                    name="account_id"
                    label="Receiving account"
                    options={accounts.map((account) => ({ value: String(account.id), label: account.name }))}
                    defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined}
                    required
                />
                <Select
                    name="category_id"
                    label="Category"
                    options={[
                        { value: '', label: 'Uncategorized' },
                        ...categories.map((category) => ({ value: String(category.id), label: category.name }))
                    ]}
                    defaultValue=""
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

/** Matches a receipt to an invoice. */
function InvoiceMatchForm({ matchInvoice, receipts, accounts, onClose }) {
    const form = useForm(`/api/invoices/${matchInvoice.id}/match`, { onSuccess: onClose });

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
                        <Text tone="muted">Invoice</Text>
                        <Text>{matchInvoice.number}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Outstanding</Text>
                        <Text>{(matchInvoice.outstanding_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Select
                    name="transaction_id"
                    label="Receipt"
                    options={receipts.map((entry) => ({
                        value: String(entry.id),
                        label: `${entry.date} · ${accounts.find((account) => account.id === entry.account_id)?.name} · ${entry.description} · ${(entry.amount_cents / 100).toFixed(2)} (#${entry.id})`
                    }))}
                    required
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary" disabled={receipts.length === 0}>
                        Match receipt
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

/** Unmatches a payment from an invoice. */
function InvoiceUnmatchForm({ unmatchPayment, onClose }) {
    const form = useForm(
        `/api/invoices/${unmatchPayment.invoice_id}/unmatch?request_id=${unmatchPayment.request_id}&transaction_id=${unmatchPayment.id}&version=${unmatchPayment.allocation_version}`,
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

/** Registers invoices, records instalments, and matches existing receipts. */
export default function Sales() {
    const today = new Date().toISOString().slice(0, 10);
    const [invoices] = useApi('/api/invoices');
    const [cashbook] = useApi('/api/transactions');
    const [unmatches] = useApi('/api/unmatches');
    const [accounts] = useApi('/api/accounts');
    const [contacts] = useApi('/api/contacts');
    const [categories] = useApi('/api/categories');
    const [isOpen, setIsOpen] = useState(false);
    const [paymentInvoice, setPaymentInvoice] = useState(null);
    const [matchInvoice, setMatchInvoice] = useState(null);
    const [historyInvoiceId, setHistoryInvoiceId] = useState(null);
    const [unmatchPayment, setUnmatchPayment] = useState(null);
    const [detailsInvoice, setDetailsInvoice] = useState(null);
    const historyInvoice = invoices.find((invoice) => invoice.id === historyInvoiceId) || null;
    const customers = contacts.filter(
        (contact) => contact.archived_at === null && (contact.role === 'customer' || contact.role === 'both')
    );
    const paymentHistory =
        historyInvoice === null
            ? []
            : [
                  ...cashbook.entries
                      .filter((entry) => entry.invoice_id === historyInvoice.id)
                      .flatMap((entry) => [
                          {
                              id: `payment-${entry.id}`,
                              date: entry.date,
                              status: 'Received',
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
                      .filter((event) => event.invoice_id === historyInvoice.id)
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
    const receipts =
        matchInvoice === null
            ? []
            : cashbook.entries.filter(
                  (entry) =>
                      entry.direction === 'in' &&
                      entry.voided_at === null &&
                      entry.invoice_id === null &&
                      entry.bill_id === null &&
                      entry.amount_cents <= matchInvoice.outstanding_cents &&
                      entry.date >= matchInvoice.issued_on &&
                      entry.date <= today
              );
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Invoices</Heading>
                <Button variant="primary" disabled={customers.length === 0} onClick={() => setIsOpen(true)}>
                    <Icon icon="plus" />
                    Register invoice
                </Button>
            </Stack>
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Number</TableHead>
                        <TableHead scope="col">Customer</TableHead>
                        <TableHead scope="col">Details</TableHead>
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
                    {invoices.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{row.number}</TableCell>
                            <TableCell>{row.customer}</TableCell>
                            <TableCell>
                                <Button onClick={() => setDetailsInvoice(row)} variant="outline">
                                    View invoice
                                </Button>
                            </TableCell>
                            <TableCell>{row.issued_on}</TableCell>
                            <TableCell>{row.due_on}</TableCell>
                            <TableCell>{(row.amount_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{(row.paid_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{(row.outstanding_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{`${row.status === 'paid' ? 'Paid' : row.status === 'partially_paid' ? 'Partially paid' : 'Unpaid'}${row.overdue ? ' · Overdue' : ''}`}</TableCell>
                            <TableCell>{row.paid_on || '—'}</TableCell>
                            <TableCell>
                                <Button onClick={() => setHistoryInvoiceId(row.id)} variant="outline">
                                    Payments
                                </Button>
                            </TableCell>
                            <TableCell>
                                {row.outstanding_cents === 0 ? null : (
                                    <Stack direction="horizontal" gap={2}>
                                        <Button onClick={() => setMatchInvoice(row)} variant="outline">
                                            Match existing receipt
                                        </Button>
                                        <Button
                                            disabled={accounts.length === 0 || row.issued_on > today}
                                            onClick={() =>
                                                setPaymentInvoice({ ...row, request_id: crypto.randomUUID() })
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
            <Dialog title="Register invoice" onOpenChange={setIsOpen} open={isOpen}>
                {isOpen && <InvoiceForm customers={customers} onClose={() => setIsOpen(false)} />}
            </Dialog>
            <Dialog
                title="Record payment"
                onOpenChange={(open) => {
                    if (!open) setPaymentInvoice(null);
                }}
                open={paymentInvoice !== null}
            >
                {paymentInvoice !== null && (
                    <InvoicePaymentForm
                        paymentInvoice={paymentInvoice}
                        today={today}
                        accounts={accounts}
                        categories={categories}
                        onClose={() => setPaymentInvoice(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title={detailsInvoice === null ? 'Invoice details' : `Invoice ${detailsInvoice.number}`}
                onOpenChange={(open) => {
                    if (!open) setDetailsInvoice(null);
                }}
                open={detailsInvoice !== null}
            >
                {detailsInvoice !== null && (
                    <Stack gap={2}>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Customer at registration</Text>
                                <Text>{detailsInvoice.customer}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Email</Text>
                                <Text>{detailsInvoice.email || '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Tax ID</Text>
                                <Text>{detailsInvoice.tax_id || '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Billing address</Text>
                                <Text>{detailsInvoice.billing_address || '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Issue date</Text>
                                <Text>{detailsInvoice.issued_on}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Due date</Text>
                                <Text>{detailsInvoice.due_on}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Total</Text>
                                <Text>{(detailsInvoice.amount_cents / 100).toFixed(2)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Outstanding</Text>
                                <Text>{(detailsInvoice.outstanding_cents / 100).toFixed(2)}</Text>
                            </Stack>
                        </Stack>
                        <Button onClick={() => setDetailsInvoice(null)} variant="outline">
                            Close
                        </Button>
                    </Stack>
                )}
            </Dialog>
            <Dialog
                title="Match existing receipt"
                onOpenChange={(open) => {
                    if (!open) setMatchInvoice(null);
                }}
                open={matchInvoice !== null}
            >
                {matchInvoice !== null && (
                    <InvoiceMatchForm
                        matchInvoice={matchInvoice}
                        receipts={receipts}
                        accounts={accounts}
                        onClose={() => setMatchInvoice(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title={historyInvoice === null ? 'Payments' : `Payments · ${historyInvoice.number}`}
                onOpenChange={(open) => {
                    if (!open) setHistoryInvoiceId(null);
                }}
                open={historyInvoice !== null}
            >
                {historyInvoice !== null && (
                    <Stack gap={3}>
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead scope="col">Date</TableHead>
                                    <TableHead scope="col">Transaction</TableHead>
                                    <TableHead scope="col">Account</TableHead>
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
                    <InvoiceUnmatchForm unmatchPayment={unmatchPayment} onClose={() => setUnmatchPayment(null)} />
                )}
            </Dialog>
        </Stack>
    );
}
