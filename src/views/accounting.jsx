/** Displays the accounts and journals workspace. */
export default function Accounting() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Accounting</Heading>
            <Text color="secondary">Accounts and journals</Text>
            <EmptyState title="Accounting is not configured yet" />
        </Stack>
    );
}
