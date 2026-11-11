/** Configures accounts and cash reporting categories. */
export default function Settings() {
    const [accounts] = useApi('/api/accounts');
    const [categories] = useApi('/api/categories');
    const [accountOpen, setAccountOpen] = useState(false);
    const [categoryOpen, setCategoryOpen] = useState(false);

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Settings</Heading>
            <Menu>
                <MenuSection title="Banking">
                    <MenuItem label="Accounts" icon="landmark">
                        <Stack gap={4}>
                            <Stack direction="horizontal" justify="end" gap={3}>
                                <Button label="Add account" icon="plus" variant="primary" onClick={() => setAccountOpen(true)} />
                            </Stack>
                            <Table
                                data={accounts}
                                columns={[
                                    { key: 'name', header: 'Account' },
                                    { key: 'opening_cents', header: 'Opening balance', renderCell: (account) => (account.opening_cents / 100).toFixed(2) },
                                    { key: 'balance_cents', header: 'Current balance', renderCell: (account) => (account.balance_cents / 100).toFixed(2) },
                                ]}
                            />
                            <Dialog title="Add account" isOpen={accountOpen} onOpenChange={setAccountOpen}>
                                {accountOpen && (
                                    <Form action="/api/accounts" onSuccess={() => setAccountOpen(false)}>
                                        <TextInput name="name" label="Account name" maxLength={100} required />
                                        <NumberInput name="opening" label="Opening balance" defaultValue={0} min={-999999999.99} max={999999999.99} step={0.01} required />
                                        <Stack direction="horizontal" justify="end" gap={2}>
                                            <Button label="Cancel" onClick={() => setAccountOpen(false)} />
                                            <Button label="Add account" type="submit" variant="primary" />
                                        </Stack>
                                    </Form>
                                )}
                            </Dialog>
                        </Stack>
                    </MenuItem>
                </MenuSection>
                <MenuSection title="Cash reporting">
                    <MenuItem label="Categories" icon="tags">
                        <Stack gap={4}>
                            <Stack direction="horizontal" justify="end" gap={3}>
                                <Button label="Add category" icon="plus" variant="primary" onClick={() => setCategoryOpen(true)} />
                            </Stack>
                            <Table data={categories} columns={[{ key: 'name', header: 'Category' }]} />
                            <Dialog title="Add category" isOpen={categoryOpen} onOpenChange={setCategoryOpen}>
                                {categoryOpen && (
                                    <Form action="/api/categories" onSuccess={() => setCategoryOpen(false)}>
                                        <TextInput name="name" label="Category name" maxLength={100} required />
                                        <Stack direction="horizontal" justify="end" gap={2}>
                                            <Button label="Cancel" onClick={() => setCategoryOpen(false)} />
                                            <Button label="Add category" type="submit" variant="primary" />
                                        </Stack>
                                    </Form>
                                )}
                            </Dialog>
                        </Stack>
                    </MenuItem>
                </MenuSection>
            </Menu>
        </Stack>
    );
}
