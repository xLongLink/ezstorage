import tailwindcss from '@tailwindcss/vite';
import { docs } from '@xlonglink/core/vite';

export default {
    base: '/ezstorage/',
    plugins: [tailwindcss(), docs()]
};
