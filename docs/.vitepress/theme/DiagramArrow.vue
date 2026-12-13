<template>
    <svg viewBox="0 0 60 24" preserveAspectRatio="none" aria-hidden="true">
        <path d="M6 12H54M45 5L54 12 45 19" />
    </svg>
</template>

<style scoped>
svg { width: 100%; height: 24px; max-width: 88px; justify-self: center }
path {
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
    vector-effect: non-scaling-stroke;
}
@container (max-width: 600px) {
    svg { width: 42px; height: 20px; margin-block: 11px; transform: rotate(90deg) }
}
</style>
