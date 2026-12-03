/** Records an external cash movement. */
function TransactionForm({ transactionRequest, today, accountOptions, categoryOptions, onClose }) {
    const form = useForm(`/api/transactions?request_id=${transactionRequest}`, { onSuccess: onClose });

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
                <Input name="date" label="Date" max={today} required type="date" />
                <Select
                    name="account_id"
                    label="Account"
                    options={accountOptions}
                    defaultValue={accountOptions.length === 1 ? accountOptions[0].value : undefined}
                    required
                />
                <Input name="description" label="Description" maxLength={255} required type="text" />
                <Select name="category_id" label="Category" options={categoryOptions} defaultValue="" />
                <Select
                    name="direction"
                    label="Direction"
                    options={[
                        { value: 'in', label: 'Money in' },
                        { value: 'out', label: 'Money out' }
                    ]}
                    required
                />
                <Input name="amount" label="Amount" min={0.01} max={999999999.99} step={0.01} required type="number" />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Save transaction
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

/** Voids a cash transaction. */
function VoidTransactionForm({ voidTransaction, onClose }) {
    const form = useForm(`/api/transactions/${voidTransaction.id}/void`, { onSuccess: onClose });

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
                        <Text tone="muted">Date</Text>
                        <Text>{voidTransaction.date}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Description</Text>
                        <Text>{voidTransaction.description}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Amount</Text>
                        <Text>{(voidTransaction.amount_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Input name="reason" label="Reason" maxLength={500} required type="text" />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="destructive">
                        Void transaction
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

/** Transfers money between bank accounts. */
function TransferForm({ transferRequest, today, accountOptions, onClose }) {
    const form = useForm(`/api/transfers?request_id=${transferRequest}`, { onSuccess: onClose });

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
                <Input name="date" label="Date" max={today} required type="date" />
                <Select name="source_id" label="From account" options={accountOptions} required />
                <Select name="destination_id" label="To account" options={accountOptions} required />
                <Input
                    name="description"
                    label="Description"
                    defaultValue="Internal transfer"
                    maxLength={255}
                    required
                    type="text"
                />
                <Input name="amount" label="Amount" min={0.01} max={999999999.99} step={0.01} required type="number" />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Transfer money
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

/** Voids an internal bank transfer. */
function VoidTransferForm({ voidTransfer, accountNames, onClose }) {
    const form = useForm(`/api/transfers/${voidTransfer.id}/void`, { onSuccess: onClose });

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
                        <Text tone="muted">Date</Text>
                        <Text>{voidTransfer.date}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">From account</Text>
                        <Text>{accountNames.get(voidTransfer.source_id)}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">To account</Text>
                        <Text>{accountNames.get(voidTransfer.destination_id)}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Amount</Text>
                        <Text>{(voidTransfer.amount_cents / 100).toFixed(2)}</Text>
                    </Stack>
                </Stack>
                <Input name="reason" label="Reason" maxLength={500} required type="text" />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="destructive">
                        Void transfer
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

/** Changes a transaction's reporting category. */
function TransactionCategoryForm({ categoryTransaction, categoryOptions, onClose }) {
    const form = useForm(`/api/transactions/${categoryTransaction.id}/category`, { onSuccess: onClose });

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
                        <Text tone="muted">Date</Text>
                        <Text>{categoryTransaction.date}</Text>
                    </Stack>
                    <Stack direction="horizontal" justify="between" gap={3}>
                        <Text tone="muted">Description</Text>
                        <Text>{categoryTransaction.description}</Text>
                    </Stack>
                </Stack>
                <Select
                    name="category_id"
                    label="Category"
                    options={categoryOptions}
                    defaultValue={
                        categoryTransaction.category_id === null ? '' : String(categoryTransaction.category_id)
                    }
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Save category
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

/** Lists external transactions and internal transfers in one cash activity table. */
export default function Banking() {
    const today = new Date().toISOString().slice(0, 10);
    const [cashbook] = useApi('/api/transactions');
    const [accounts] = useApi('/api/accounts');
    const [transfers] = useApi('/api/transfers');
    const [categories] = useApi('/api/categories');
    const [transactionRequest, setTransactionRequest] = useState(null);
    const [transferRequest, setTransferRequest] = useState(null);
    const [voidTransaction, setVoidTransaction] = useState(null);
    const [voidTransfer, setVoidTransfer] = useState(null);
    const [categoryTransaction, setCategoryTransaction] = useState(null);
    const accountOptions = accounts.map((account) => ({ value: String(account.id), label: account.name }));
    const accountNames = new globalThis.Map(accounts.map((account) => [account.id, account.name]));
    const categoryNames = new globalThis.Map(categories.map((category) => [category.id, category.name]));
    const categoryOptions = [
        { value: '', label: 'Uncategorized' },
        ...categories.map((category) => ({ value: String(category.id), label: category.name }))
    ];
    const entries = [
        ...cashbook.entries.map((record) => ({ id: `transaction-${record.id}`, kind: 'transaction', record })),
        ...transfers.map((record) => ({ id: `transfer-${record.id}`, kind: 'transfer', record }))
    ].sort(
        (left, right) =>
            right.record.date.localeCompare(left.record.date) ||
            right.record.id - left.record.id ||
            left.kind.localeCompare(right.kind)
    );
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Money in / out</Heading>
                <Stack direction="horizontal" gap={2}>
                    <Link href="/reconciliation" variant="outline">
                        Reconcile
                    </Link>
                    <Button
                        disabled={accounts.length < 2}
                        onClick={() => setTransferRequest(crypto.randomUUID())}
                        variant="outline"
                    >
                        Transfer money
                    </Button>
                    <Button
                        variant="primary"
                        disabled={accounts.length === 0}
                        onClick={() => setTransactionRequest(crypto.randomUUID())}
                    >
                        <Icon icon="plus" />
                        Add transaction
                    </Button>
                </Stack>
            </Stack>
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Date</TableHead>
                        <TableHead scope="col">Type</TableHead>
                        <TableHead scope="col">Account</TableHead>
                        <TableHead scope="col">Description</TableHead>
                        <TableHead scope="col">Category</TableHead>
                        <TableHead scope="col">Amount</TableHead>
                        <TableHead scope="col">Status</TableHead>
                        <TableHead scope="col">Void reason</TableHead>
                        <TableHead scope="col">Correction</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {entries.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{row.record.date}</TableCell>
                            <TableCell>
                                {row.kind === 'transfer'
                                    ? 'Transfer'
                                    : row.record.direction === 'in'
                                      ? 'Money in'
                                      : 'Money out'}
                            </TableCell>
                            <TableCell>
                                {row.kind === 'transfer'
                                    ? `${accountNames.get(row.record.source_id)} → ${accountNames.get(row.record.destination_id)}`
                                    : accountNames.get(row.record.account_id)}
                            </TableCell>
                            <TableCell>{row.record.description}</TableCell>
                            <TableCell>
                                {row.kind === 'transfer' ? (
                                    '—'
                                ) : (
                                    <Stack direction="horizontal" align="center" gap={2}>
                                        <Text>{categoryNames.get(row.record.category_id) || 'Uncategorized'}</Text>
                                        {!row.record.voided_at && (
                                            <Button
                                                onClick={() => setCategoryTransaction(row.record)}
                                                variant="outline"
                                            >
                                                Categorize
                                            </Button>
                                        )}
                                    </Stack>
                                )}
                            </TableCell>
                            <TableCell>{(row.record.amount_cents / 100).toFixed(2)}</TableCell>
                            <TableCell>{row.record.voided_at ? 'Voided' : 'Recorded'}</TableCell>
                            <TableCell>{row.record.void_reason || '—'}</TableCell>
                            <TableCell>
                                {row.record.voided_at ? null : (
                                    <Button
                                        variant="destructive"
                                        onClick={() =>
                                            row.kind === 'transfer'
                                                ? setVoidTransfer(row.record)
                                                : setVoidTransaction(row.record)
                                        }
                                    >
                                        {row.kind === 'transfer' ? 'Void transfer' : 'Void'}
                                    </Button>
                                )}
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Dialog
                title="Add transaction"
                onOpenChange={(open) => {
                    if (!open) setTransactionRequest(null);
                }}
                open={transactionRequest !== null}
            >
                {transactionRequest !== null && (
                    <TransactionForm
                        transactionRequest={transactionRequest}
                        today={today}
                        accountOptions={accountOptions}
                        categoryOptions={categoryOptions}
                        onClose={() => setTransactionRequest(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title="Void transaction"
                onOpenChange={(open) => {
                    if (!open) setVoidTransaction(null);
                }}
                open={voidTransaction !== null}
            >
                {voidTransaction !== null && (
                    <VoidTransactionForm voidTransaction={voidTransaction} onClose={() => setVoidTransaction(null)} />
                )}
            </Dialog>
            <Dialog
                title="Transfer money"
                onOpenChange={(open) => {
                    if (!open) setTransferRequest(null);
                }}
                open={transferRequest !== null}
            >
                {transferRequest !== null && (
                    <TransferForm
                        transferRequest={transferRequest}
                        today={today}
                        accountOptions={accountOptions}
                        onClose={() => setTransferRequest(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title="Void transfer"
                onOpenChange={(open) => {
                    if (!open) setVoidTransfer(null);
                }}
                open={voidTransfer !== null}
            >
                {voidTransfer !== null && (
                    <VoidTransferForm
                        voidTransfer={voidTransfer}
                        accountNames={accountNames}
                        onClose={() => setVoidTransfer(null)}
                    />
                )}
            </Dialog>
            <Dialog
                title="Categorize transaction"
                onOpenChange={(open) => {
                    if (!open) setCategoryTransaction(null);
                }}
                open={categoryTransaction !== null}
            >
                {categoryTransaction !== null && (
                    <TransactionCategoryForm
                        categoryTransaction={categoryTransaction}
                        categoryOptions={categoryOptions}
                        onClose={() => setCategoryTransaction(null)}
                    />
                )}
            </Dialog>
        </Stack>
    );
}
