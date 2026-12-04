"""Save On's public dealer locator (customer-service.on-running.com/en-us/dealers) as it stands today.

The locator page loads every dealer in one request when its map is zoomed out. This script opens the page in a browser,
repeats that one request from inside the page and saves the JSON to work/on_dealers_all.json. Needs Playwright.
"""
import asyncio, json, os
from playwright.async_api import async_playwright
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'on_dealers_all.json')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome', headless=True)
        ctx = await b.new_context(viewport={'width': 1400, 'height': 900}, locale='en-US')
        page = await ctx.new_page()
        await page.goto('https://customer-service.on-running.com/en-us/dealers', wait_until='domcontentloaded', timeout=60000)
        await page.wait_for_timeout(6000)
        res = await page.evaluate("""async () => {
            const form = document.querySelector('form.js-dealers-form');
            const r = await fetch(form.action + '?all', {headers: {'Accept': 'application/json, text/javascript, */*; q=0.01', 'X-Requested-With': 'XMLHttpRequest'}});
            return {status: r.status, text: await r.text()};
        }""")
        print('status', res['status'], 'bytes', len(res['text']))
        open(OUT, 'w', encoding='utf-8').write(res['text'])
        await b.close()
asyncio.run(main())
