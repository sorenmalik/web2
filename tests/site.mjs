import { existsSync } from 'node:fs'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright'
import { AxeBuilder } from '@axe-core/playwright'

const base = new URL(process.env.BASE_URL || 'http://localhost:3000/')
const output = resolve(process.env.SCREENSHOT_DIR || '../screenshots')
const theme = process.env.THEME || 'dark'
if (!['light', 'dark'].includes(theme)) throw new Error('THEME must be light or dark')
const routes = [
  'index',
  'about',
  'education',
  'engineering',
  'development',
  'skills',
  'projects',
  'editing',
  'journey',
  'hobbies',
  'languages',
  'contact',
]
const problems = new Set()
const targets = new Set()
const ids = new Map()
const browser = await chromium.launch({
  executablePath:
    process.env.CHROMIUM_PATH ||
    (existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined),
})

async function scanAccessibility(page, label) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze()
  for (const { id, nodes } of violations) {
    for (const node of nodes) {
      problems.add(`${label} ${id} on ${node.target.join(' ')} — ${node.failureSummary}`)
    }
  }
}

async function checkMenu(page) {
  const menu = page.locator('button[aria-controls="navigation"]')
  await menu.focus()
  await page.keyboard.press('Enter')
  await page.locator('#navigation a').first().waitFor({ state: 'visible' })
  if ((await menu.getAttribute('aria-expanded')) !== 'true')
    problems.add('Menu expansion not announced')
  await scanAccessibility(page, 'Mobile menu')
  await page.locator("#navigation a[href='about.html']").waitFor()
  await page.keyboard.press('Escape')
  await page.waitForFunction(() =>
    document.activeElement.matches('button[aria-controls="navigation"][aria-expanded="false"]'),
  )
}

async function checkTouch(page) {
  await page.locator('.menu').tap()
  await page.locator('#navigation.open').waitFor()
  await page.locator('.menu').tap()
  await page.locator('.thumb').first().tap()
  await page.locator('dialog[open] img').evaluate((image) => image.decode())
  await scanAccessibility(page, 'Mobile image dialog')
  await page.locator('dialog button').tap()
  await page.locator('dialog').waitFor({ state: 'hidden' })
}

async function capture(page, route, mode) {
  // Trigger intersection observers and native lazy loading before capturing all content.
  const broken = await page.evaluate(async () => {
    const frame = () => new Promise(requestAnimationFrame)
    await document.fonts.ready
    for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight * 0.8) {
      scrollTo({ top: y, behavior: 'instant' })
      await frame()
      await frame()
    }
    scrollTo({ top: 0, behavior: 'instant' })
    const visible = [...document.images].filter((img) => img.getClientRects().length)
    await Promise.allSettled(visible.map((img) => img.decode()))
    await frame()
    return visible.filter((img) => !img.naturalWidth).map((img) => img.src)
  })
  for (const url of broken) problems.add(`${route} broken image ${url}`)
  const path = resolve(output, mode, route + '.png')
  await page.screenshot({ path, fullPage: true, animations: 'disabled' })
}

async function checkLayout(page, route, width, height) {
  await page.setViewportSize({ width, height })
  const overflow = await page.evaluate(async () => {
    await new Promise(requestAnimationFrame)
    await new Promise(requestAnimationFrame)
    return document.documentElement.scrollWidth - innerWidth
  })
  if (overflow > 0) problems.add(`${route} at ${width}px overflows by ${overflow}px`)
}

async function visit(mode, viewports) {
  await mkdir(resolve(output, mode), { recursive: true })
  const [width, height] = viewports[0]
  const context = await browser.newContext({
    viewport: { width, height },
    reducedMotion: 'reduce',
    hasTouch: mode === 'mobile',
    storageState: {
      cookies: [],
      origins:
        theme === 'light'
          ? [{ origin: base.origin, localStorage: [{ name: 'theme', value: theme }] }]
          : [],
    },
  })
  const page = await context.newPage()
  page.setDefaultTimeout(6000)
  page.on('pageerror', (error) => problems.add(`${page.url()} ${error.message}`))
  page.on('console', (message) => {
    if (message.type() === 'error') problems.add(`${page.url()} ${message.text()}`)
  })
  page.on('response', (response) => {
    if (response.status() >= 400) problems.add(`${response.status()} ${response.url()}`)
  })
  page.on('requestfailed', (request) => {
    const error = request.failure()?.errorText
    if (error !== 'net::ERR_ABORTED') problems.add(`${error} ${request.url()}`)
  })

  for (const route of routes) {
    const label = `${route} (${mode}, ${theme})`
    try {
      await page.setViewportSize({ width, height })
      const url = new URL(route + '.html', base)
      const response = await page.goto(url.href)
      if (!response.ok()) throw new Error(`HTTP ${response.status()}`)
      await page.locator('main h1').waitFor()
      const toggle = page.locator('.theme')
      const active = await page.evaluate(() => document.documentElement.dataset.theme || 'dark')
      if (active !== theme) problems.add(`${label} unexpected theme ${active}`)
      if (
        !(await toggle.isVisible()) ||
        (await toggle.getAttribute('aria-pressed')) !== String(theme === 'light')
      ) {
        problems.add(`${label} missing theme switch or incorrect pressed state`)
      }
      await capture(page, route, mode)
      const links = await page.evaluate(() => ({
        ids: [...document.querySelectorAll('[id]')].map((el) => el.id),
        hrefs: [...document.querySelectorAll('a')].map((el) => el.getAttribute('href')),
        files: [
          ...document.querySelectorAll('video[src], video source[src], link[rel="icon"]'),
        ].map((el) => el.src || el.href),
      }))
      ids.set(url.pathname, new Set(links.ids))
      for (const href of [...links.hrefs, ...links.files]) {
        if (!href || href === '#' || /^javascript:/i.test(href)) {
          problems.add(`${route} invalid link ${href}`)
        } else if (new URL(href, url).origin === base.origin) {
          targets.add(new URL(href, url).href)
        }
      }
      await scanAccessibility(page, label)
      if (mode === 'mobile' && route === 'index') {
        await checkMenu(page)
        await checkTouch(page)
      }
      for (const size of viewports) await checkLayout(page, route, ...size)
      console.log('Checked', label)
    } catch (error) {
      problems.add(`${label} ${error.message}`)
    }
  }
  await context.close()
}

async function checkTargets() {
  const context = await browser.newContext()
  for (const target of targets) {
    const { pathname, hash } = new URL(target)
    const path = pathname.endsWith('/') ? pathname + 'index.html' : pathname
    if (ids.has(path)) {
      if (hash && !ids.get(path).has(decodeURIComponent(hash.slice(1)))) {
        problems.add('Missing fragment ' + target)
      }
    } else {
      const response = await context.request.get(target, { maxRedirects: 0 })
      if (!response.ok() || response.headers()['content-type']?.includes('text/html')) {
        problems.add('Missing file or unexpected route ' + target)
      }
      await response.dispose()
    }
  }
  await context.close()
}

try {
  await visit('desktop', [
    [1440, 960],
    [2560, 1080],
    [1280, 800],
    [1024, 768],
    [768, 1024],
  ])
  await visit('mobile', [
    [390, 844],
    [320, 568],
  ])
  await checkTargets()
} finally {
  await browser.close()
}

if (problems.size) {
  console.error([...problems].join('\n'))
  process.exitCode = 1
} else {
  console.log(
    `Passed ${routes.length} routes and ${targets.size} internal targets. Screenshots in ${output}`,
  )
}
