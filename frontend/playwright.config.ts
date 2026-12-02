import {defineConfig,devices} from '@playwright/test';
export default defineConfig({testDir:'./e2e',workers:1,use:{baseURL:'http://localhost:5173'},projects:[
 {name:'chromium',use:{...devices['Desktop Chrome']}},
 {name:'firefox',use:{...devices['Desktop Firefox']}},
 {name:'webkit',use:{...devices['Desktop Safari']}}
]});
