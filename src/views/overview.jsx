/** Displays the financial health workspace. */
export default function Overview() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Overview</Heading>
            <Text color="secondary">Financial health</Text>
            <EmptyState title="Financial overview is not configured yet" />
        </Stack>
    );
}
