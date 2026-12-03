/** Submits native fields through the scoped SDK and retains failed drafts.
 * @param {{ action: string, onSuccess: () => void, children?: ViewNode }} props
 */
function SubmissionForm({ action, onSuccess, children }) {
    const form = useForm(action, { onSuccess });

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
                {children}
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Configures accounts and cash reporting categories. */
export default function Settings() {
    const [accounts] = useApi('/api/accounts');
    const [categories] = useApi('/api/categories');
    const [accountOpen, setAccountOpen] = useState(false);
    const [categoryOpen, setCategoryOpen] = useState(false);
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Settings</Heading>
            <Menu
                sections={[
                    {
                        title: 'Banking',
                        entries: [
                            {
                                kind: 'item',
                                label: 'Accounts',
                                icon: 'landmark',
                                content: (
                                    <Stack gap={4}>
                                        <Stack direction="horizontal" justify="end" gap={3}>
                                            <Button variant="primary" onClick={() => setAccountOpen(true)}>
                                                <Icon icon="plus" />
                                                Add account
                                            </Button>
                                        </Stack>
                                        <Table>
                                            <TableHeader>
                                                <TableRow>
                                                    <TableHead scope="col">Account</TableHead>
                                                    <TableHead scope="col">Opening balance</TableHead>
                                                    <TableHead scope="col">Current balance</TableHead>
                                                </TableRow>
                                            </TableHeader>
                                            <TableBody>
                                                {accounts.map((row) => (
                                                    <TableRow key={row.id}>
                                                        <TableCell>{row.name}</TableCell>
                                                        <TableCell>{(row.opening_cents / 100).toFixed(2)}</TableCell>
                                                        <TableCell>{(row.balance_cents / 100).toFixed(2)}</TableCell>
                                                    </TableRow>
                                                ))}
                                            </TableBody>
                                        </Table>
                                        <Dialog title="Add account" onOpenChange={setAccountOpen} open={accountOpen}>
                                            {accountOpen && (
                                                <SubmissionForm
                                                    action="/api/accounts"
                                                    onSuccess={() => setAccountOpen(false)}
                                                >
                                                    <Input
                                                        name="name"
                                                        label="Account name"
                                                        maxLength={100}
                                                        required
                                                        type="text"
                                                    />
                                                    <Input
                                                        name="opening"
                                                        label="Opening balance"
                                                        defaultValue={0}
                                                        min={-999999999.99}
                                                        max={999999999.99}
                                                        step={0.01}
                                                        required
                                                        type="number"
                                                    />
                                                    <Stack direction="horizontal" justify="end" gap={2}>
                                                        <Button onClick={() => setAccountOpen(false)} variant="outline">
                                                            Cancel
                                                        </Button>
                                                        <Button type="submit" variant="primary">
                                                            Add account
                                                        </Button>
                                                    </Stack>
                                                </SubmissionForm>
                                            )}
                                        </Dialog>
                                    </Stack>
                                )
                            }
                        ]
                    },
                    {
                        title: 'Cash reporting',
                        entries: [
                            {
                                kind: 'item',
                                label: 'Categories',
                                icon: 'tags',
                                content: (
                                    <Stack gap={4}>
                                        <Stack direction="horizontal" justify="end" gap={3}>
                                            <Button variant="primary" onClick={() => setCategoryOpen(true)}>
                                                <Icon icon="plus" />
                                                Add category
                                            </Button>
                                        </Stack>
                                        <Table>
                                            <TableHeader>
                                                <TableRow>
                                                    <TableHead scope="col">Category</TableHead>
                                                </TableRow>
                                            </TableHeader>
                                            <TableBody>
                                                {categories.map((row) => (
                                                    <TableRow key={row.id}>
                                                        <TableCell>{row.name}</TableCell>
                                                    </TableRow>
                                                ))}
                                            </TableBody>
                                        </Table>
                                        <Dialog title="Add category" onOpenChange={setCategoryOpen} open={categoryOpen}>
                                            {categoryOpen && (
                                                <SubmissionForm
                                                    action="/api/categories"
                                                    onSuccess={() => setCategoryOpen(false)}
                                                >
                                                    <Input
                                                        name="name"
                                                        label="Category name"
                                                        maxLength={100}
                                                        required
                                                        type="text"
                                                    />
                                                    <Stack direction="horizontal" justify="end" gap={2}>
                                                        <Button
                                                            onClick={() => setCategoryOpen(false)}
                                                            variant="outline"
                                                        >
                                                            Cancel
                                                        </Button>
                                                        <Button type="submit" variant="primary">
                                                            Add category
                                                        </Button>
                                                    </Stack>
                                                </SubmissionForm>
                                            )}
                                        </Dialog>
                                    </Stack>
                                )
                            }
                        ]
                    }
                ]}
            />
        </Stack>
    );
}
