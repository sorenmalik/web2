import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { chromium } from 'playwright'
import { pages } from '../src/profile.js'

// Only use a local, seeded test database with contact notifications disabled.
// This check creates one message with the subject "Web2 browser smoke test".
const base = new URL(process.env.BASE_URL || 'http://127.0.0.1:8008/')
assert.ok(
  ['http:', 'https:'].includes(base.protocol) &&
    ['127.0.0.1', 'localhost', '[::1]'].includes(base.hostname) &&
    !base.username &&
    !base.password,
  'Backend tests require a loopback BASE_URL',
)
assert.ok(!process.env.CONTACT_NOTIFY_TO, 'Disable contact notifications for browser tests')
const content = new URL('/api/content/', base).href
const contact = new URL('/api/contact/', base).href
const errors = []
const browser = await chromium.launch({
  executablePath:
    process.env.CHROMIUM_PATH ||
    (existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined),
})

async function checkSignIn(page) {
  await page.goto(new URL('/admin/', base).href)
  assert.equal(new URL(page.url()).pathname, '/admin/login/')
  await page.getByRole('heading', { name: 'Sign in' }).waitFor()
  const fields = page.locator('#login-form input:not([type="hidden"], [type="submit"])')
  assert.deepEqual(await fields.evaluateAll((inputs) => inputs.map((input) => input.name)), [
    'username',
    'password',
  ])
  const portrait = page.locator('.auth-portrait img')
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1024, 768],
    [1440, 960],
  ]) {
    await page.setViewportSize({ width, height })
    await portrait.evaluate((img) => img.decode())
    assert.ok(await portrait.isVisible())
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  }
}

async function checkGallery(page) {
  const card = page.locator('.thumb:not([data-video]), .thumb[data-video=""]').first()
  await card.click()
  await page.locator('dialog[open] img').evaluate((img) => img.decode())
  assert.equal(await page.locator('dialog h2').innerText(), await card.getAttribute('data-title'))
  await page.keyboard.press('Escape')
  await page.locator('dialog').waitFor({ state: 'hidden' })
}

async function checkContact(page) {
  await page.setViewportSize({ width: 390, height: 844 })
  const form = page.locator('#contact-form')
  const fields = {
    name: 'Local browser test',
    email: 'web2-test@example.com',
    subject: 'Web2 browser smoke test',
    message: 'Automated local contact form check. Safe to delete.',
  }
  for (const [name, value] of Object.entries(fields)) {
    await form.locator(`[name="${name}"]`).fill(value)
  }
  const [response] = await Promise.all([
    page.waitForResponse((res) => res.url() === contact && res.request().method() === 'POST'),
    form.locator('button[type="submit"]').tap(),
  ])
  assert.equal(response.status(), 201)
  const payload = response.request().postDataJSON()
  for (const [name, value] of Object.entries(fields)) assert.equal(payload[name], value)
  assert.ok(!payload.website, 'The honeypot must be empty for a real submission')
  await form.locator('#contact-status').filter({ hasText: 'Message received' }).waitFor()
  assert.equal(await form.locator('[name="message"]').inputValue(), '')
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
}

try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    hasTouch: true,
    reducedMotion: 'reduce',
    serviceWorkers: 'block',
  })
  await context.route('**/*', (route) => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin !== base.origin || (request.method() !== 'GET' && url.href !== contact)) {
      errors.push(`Blocked unexpected request: ${request.method()} ${url.href}`)
      return route.abort()
    }
    return route.continue()
  })

  const page = await context.newPage()
  page.setDefaultTimeout(10000)
  let offline = false
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('console', (message) => {
    if (message.type() !== 'error') return
    if (offline && message.location().url === content && message.text().includes('net::ERR_'))
      return
    errors.push(`${page.url()} ${message.text()}`)
  })
  page.on('response', (response) => {
    if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`)
  })
  page.on('requestfailed', (request) => {
    if (offline && request.url() === content) return
    const message = request.failure()?.errorText
    if (message !== 'net::ERR_ABORTED') errors.push(`${message} ${request.url()}`)
  })

  await checkSignIn(page)

  const routes = Object.keys(pages)
  assert.equal(routes.length, 12)
  for (const route of routes) {
    const [response] = await Promise.all([
      page.waitForResponse(content),
      page.goto(new URL(route + '.html', base).href),
    ])
    assert.equal(response.status(), 200, route)
    await page.locator(`#main[data-page="${route}"][data-content="live"] h1`).waitFor()
    if (route === 'projects') await checkGallery(page)
    if (route === 'contact') await checkContact(page)
  }

  offline = true
  await page.route(content, (route) => route.abort('failed'))
  await page.goto(base.href)
  await page.locator('#main[data-content="fallback"] h1').waitFor()
  await checkGallery(page)
  assert.deepEqual(errors, [])
  console.log(
    'Responsive sign-in, all 12 live pages, gallery, mobile submission and fallback passed',
  )
} finally {
  await browser.close()
}
