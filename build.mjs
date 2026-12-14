import { build, context } from 'esbuild'
import { cp, mkdir, writeFile, rename, rm } from 'node:fs/promises'
import { watch } from 'node:fs'

const pagesBuild = process.argv.includes('--pages')
const siteUrl =
  process.env.SITE_URL || (pagesBuild ? 'https://sorenmalik.github.io/web2/' : undefined)
function apiBase(value) {
  if (!value) return undefined
  const relative = /^\/(?!\/)/.test(value)
  const url = relative ? new URL(value, 'https://localhost') : new URL(value)
  if (
    (!relative && !['https:', 'http:'].includes(url.protocol)) ||
    !url.pathname.endsWith('/') ||
    /[\\?#]/.test(value) ||
    url.username ||
    url.password
  ) {
    throw Error(
      'API_BASE_URL must be a root-relative or HTTP(S) URL ending in / without credentials or parameters',
    )
  }
  return relative ? url.pathname : url.href
}
const api = apiBase(process.env.API_BASE_URL)
const assets = ['art', 'work', 'Soren-Rezaee-CV.pdf', 'icon.svg', 'second.html']
const output = 'dist'
const staging = '.build'
const fonts = {
  body: 'outfit/400-normal',
  heading: 'cormorant-garamond/500-italic',
  logo: 'great-vibes/400-normal',
}

async function generate() {
  await mkdir(staging, { recursive: true })
  await Promise.all([
    build({
      entryPoints: ['src/site.jsx'],
      platform: 'node',
      format: 'esm',
      jsx: 'automatic',
      packages: 'external',
      bundle: true,
      outfile: staging + '/site.mjs',
    }),
    build({
      entryPoints: [
        'src/styles/main.css',
        'src/theme.js',
        'src/client.js',
        'src/gallery.js',
        ...(api ? ['src/live.jsx'] : []),
      ],
      jsx: 'automatic',
      bundle: true,
      minify: true,
      outdir: staging,
      entryNames: '[name]',
      target: 'es2020',
      supported: { nesting: false },
      external: ['./fonts/*', './art/*'],
    }),
    ...assets.map((file) => cp(file, staging + '/' + file, { recursive: true })),
    ...Object.entries(fonts).map(async ([name, file]) => {
      const [family, variant] = file.split('/')
      const base = 'node_modules/@fontsource/' + family
      await cp(
        base + '/files/' + family + '-latin-' + variant + '.woff2',
        staging + '/fonts/' + name + '.woff2',
      )
      await cp(base + '/LICENSE', staging + '/fonts/' + name + '-license.txt')
    }),
  ])
  const { renderPages } = await import('./.build/site.mjs?' + Date.now())
  // Render in Node, then omit the server bundle from the published directory.
  const pages = renderPages(siteUrl, api)
  await Promise.all(
    Object.entries(pages).map(([file, html]) => writeFile(staging + '/' + file, html)),
  )
  await rm(staging + '/site.mjs')
  await rm(output, { recursive: true, force: true })
  await rename(staging, output)
  if (pagesBuild) {
    // Keep the existing main:/ Pages source and the original font archive intact.
    const files = [
      ...Object.keys(pages),
      'fonts',
      'main.css',
      'client.js',
      'theme.js',
      'gallery.js',
      ...(api ? ['live.js'] : []),
    ]
    await Promise.all(files.map((file) => cp(output + '/' + file, file, { recursive: true })))
  }
  console.log('Built ' + Object.keys(pages).length + ' pages in dist/')
}

await generate()
const dev = process.argv.includes('--watch')
if (dev || process.argv.includes('--serve')) {
  const server = await context({ write: false })
  const { port } = await server.serve({
    servedir: output,
    host: process.env.HOST || '127.0.0.1',
    port: Number(process.env.PORT || 3000),
  })
  console.log('Serving on port ' + port)
  if (dev) {
    let timer,
      task = Promise.resolve()
    for (const dir of ['src', ...assets])
      watch(dir, { recursive: true }, () => {
        clearTimeout(timer)
        timer = setTimeout(() => {
          task = task.then(generate).catch(console.error)
        }, 120)
      })
  }
}
