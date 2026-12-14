import { existsSync } from 'node:fs'
import assert from 'node:assert/strict'
import { chromium } from 'playwright'

const base = new URL(process.env.BASE_URL || 'http://localhost:3000/')
const browser = await chromium.launch({
  executablePath:
    process.env.CHROMIUM_PATH ||
    (existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined),
})
const errors = []

async function checkTheme(page, expected, initial = false) {
  const state = await page.evaluate(() => ({
    theme: document.documentElement.dataset.theme || 'dark',
    saved: localStorage.getItem('theme'),
  }))
  assert.equal(state.theme, expected)
  if (!initial) assert.equal(state.saved, expected)
  assert.equal(
    await page.locator('.theme').getAttribute('aria-pressed'),
    String(expected === 'light'),
  )
}

try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  page.setDefaultTimeout(6500)
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text())
  })
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto(base.href)
  await checkTheme(page, 'dark', true)
  await page.waitForFunction(() => document.querySelector('.moon img').getAnimations().length > 0)
  await page.waitForFunction(
    () => document.querySelector('.moon img').getAnimations()[0]?.playState === 'finished',
  )
  await page.locator('.intro a[href="#explore"]').click()
  await page.waitForFunction(
    () => parseFloat(document.querySelector('.scene').style.getPropertyValue('--depth')) > 0,
  )
  await page.locator('[data-reveal].visible').first().waitFor()
  await page.locator('.motion').click()
  assert.equal(await page.locator('.motion').getAttribute('aria-pressed'), 'true')
  await page.locator('.theme').click()
  await checkTheme(page, 'light')
  await page.reload()
  await checkTheme(page, 'light')
  assert.equal(await page.locator('.motion').getAttribute('aria-pressed'), 'true')
  for (const card of await page.locator('.thumb').all()) {
    await card.click()
    await page.locator('dialog[open]').waitFor()
    assert.equal(await page.locator('dialog h2').innerText(), await card.getAttribute('data-title'))
    if (await card.getAttribute('data-video')) {
      await page.waitForFunction(() => document.querySelector('video').currentTime > 0)
      await page.locator('dialog button').click()
    } else {
      await page.locator('dialog img').evaluate((img) => img.decode())
      await page.keyboard.press('Escape')
    }
    await page.locator('dialog').waitFor({ state: 'hidden' })
    assert.ok(await card.evaluate((el) => el === document.activeElement))
  }
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByText('Download CV').click(),
  ])
  assert.equal(download.suggestedFilename(), 'Soren-Rezaee-CV.pdf')
  await page.locator('summary').click()
  await page.locator('details a[href="journey.html"]').click()
  await page.waitForURL('**/journey.html')
  await checkTheme(page, 'light')
  await page.setViewportSize({ width: 375, height: 667 })
  await page.locator('.theme').click()
  await checkTheme(page, 'dark')
  await page.locator('.menu').click()
  await page.locator('#navigation a[href="engineering.html"]').click()
  await page.waitForURL('**/engineering.html')
  await checkTheme(page, 'dark')
  await page.goto(new URL('second.html', base).href)
  await page.waitForURL('**/about.html')
  assert.deepEqual(errors, [])
  console.log(
    'Motion, pause preference, theme, gallery, playback, keyboard, download and menus passed',
  )
} finally {
  await browser.close()
}
