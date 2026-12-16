<script setup>
defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 20 },
})

const paths = {
  leaf: [
    'M20 4c-8.5 0-14 3.4-14 9.5A6.5 6.5 0 0 0 12.5 20C18.6 20 20 13.5 20 4Z',
    'M4 20c2.8-5.2 6.8-8.4 12-10.5',
  ],
  box: [
    'M12 3 4 7.5v9L12 21l8-4.5v-9Z',
    'M4 7.5 12 12l8-4.5',
    'M12 12v9',
  ],
  cpu: [
    'M7 7h10v10H7Z',
    'M9.5 3v4M14.5 3v4M9.5 17v4M14.5 17v4M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4',
    'M10.5 10.5h3v3h-3Z',
  ],
  sliders: [
    'M4 7h10M18 7h2M4 12h4M12 12h8M4 17h12M20 17h0',
    'M14 5v4M8 10v4M16 15v4',
  ],
  chat: [
    'M4 5h16v11H9l-5 4Z',
    'M8 9h8M8 12.5h5',
  ],
  'arrow-right': ['M4 12h16', 'M13 5l7 7-7 7'],
  'arrow-up-right': ['M7 17 17 7', 'M8 7h9v9'],
  check: ['m5 12.5 4.2 4.2L19 7'],
  alert: [
    'M12 3 2.8 19.5h18.4Z',
    'M12 9.5v4.5',
    'M12 16.8v.4',
  ],
  temp: [
    'M10 13.8V5a2 2 0 1 1 4 0v8.8a4.2 4.2 0 1 1-4 0Z',
    'M12 8v8',
  ],
  drop: ['M12 3.5C9 7.6 6.5 10.6 6.5 14a5.5 5.5 0 0 0 11 0c0-3.4-2.5-6.4-5.5-10.5Z'],
  sun: [
    'M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9Z',
    'M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6',
  ],
  wind: [
    'M3 8h11a3 3 0 1 0-3-3',
    'M3 12h16a2.5 2.5 0 1 1-2.5 2.5',
    'M3 16h7a2 2 0 1 1-2 2',
  ],
  camera: [
    'M4 7h3l1.5-2h7L17 7h3v12H4Z',
    'M12 9.5a3.6 3.6 0 1 0 0 7.2 3.6 3.6 0 0 0 0-7.2Z',
  ],
  chart: ['M4 20V4', 'M4 20h16', 'm7 14 3.6-4 3 2.4L19 7'],
  close: ['M6 6l12 12M18 6 6 18'],
  search: ['M10.5 4.5a6 6 0 1 0 0 12 6 6 0 0 0 0-12Z', 'm15 15 4.5 4.5'],
  star: ['m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8Z'],
  send: ['M21 3 10.5 13.5', 'M21 3 14.5 21l-4-7.5L3 9.5Z'],
  shield: ['M12 3 4.5 6v5.5c0 4.6 3.1 7.9 7.5 9.5 4.4-1.6 7.5-4.9 7.5-9.5V6Z', 'm8.5 12 2.5 2.5 4.5-4.5'],
  clock: ['M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17Z', 'M12 7.5V12l3 2'],
  mail: ['M3.5 5.5h17v13h-17Z', 'm3.5 7 8.5 6 8.5-6'],
  phone: ['M6.5 3.5H3.8c-.7 0-1.3.6-1.3 4.9C2.5 14.5 9.5 21.5 15.6 21.5c4.3 0 4.9-.6 4.9-1.3v-2.7l-4.8-2-2.2 2.2a12.9 12.9 0 0 1-5.2-5.2l2.2-2.2Z'],
  map: ['M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11Z', 'M12 7.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5Z'],
  spark: [
    'M12 3v3.5M12 17.5V21M3 12h3.5M17.5 12H21M5.6 5.6l2.5 2.5M15.9 15.9l2.5 2.5M18.4 5.6l-2.5 2.5M8.1 15.9l-2.5 2.5',
    'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
  ],
  flask: [
    'M9 3h6M10 3v6L4.8 18a2 2 0 0 0 1.8 3h10.8a2 2 0 0 0 1.8-3L14 9V3',
    'M7.5 15h9',
  ],
  layers: [
    'm12 3 9 5-9 5-9-5Z',
    'm3 12.5 9 5 9-5',
    'm3 17 9 5 9-5',
  ],
}
</script>

<template>
  <svg
    class="ui-icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path v-for="(d, i) in paths[name] || []" :key="i" :d="d" />
  </svg>
</template>

<style scoped>
.ui-icon {
  flex: none;
  display: inline-block;
  vertical-align: middle;
}
</style>
