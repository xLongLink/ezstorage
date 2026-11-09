/** Displays the bills and expenses workspace. */
export default function Purchases() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Purchases</Heading>
            <Text color="secondary">Bills and expenses</Text>
            <EmptyState title="Purchases is not configured yet" />
        </Stack>
    );
}
