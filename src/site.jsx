import { renderToStaticMarkup, renderToString } from 'react-dom/server'
import { ArrowUp, Menu, X, Moon, Sun, Pause, Play, ChevronDown } from 'lucide-react'
import Home from './home.jsx'
import Detail from './pages.jsx'
import { Link, Viewer } from './components.jsx'
import { pages } from './profile.js'

function Logo() {
  return (
    <Link to="index" className="logo">
      Soren <span className="star" />
      <small>Personal Portfolio</small>
    </Link>
  )
}

function Header({ id }) {
  const item = (to, label) => (
    <Link to={to} key={to} aria-current={to === id ? 'page' : undefined}>
      {label}
    </Link>
  )
  return (
    <header>
      <Logo />
      <button className="menu" aria-controls="navigation" aria-expanded="false" aria-label="Menu">
        <Menu />
        <X />
      </button>
      <nav id="navigation" aria-label="Main">
        {item('index')}
        {item('about', 'About')}
        {item('education')}
        {item('skills')}
        {item('projects')}
        {item('editing', 'Editing')}
        <details>
          <summary>
            Life <ChevronDown />
          </summary>
          <div>
            {item('journey')}
            {item('hobbies')}
            {item('languages')}
          </div>
        </details>
        {item('contact')}
        <a className="account-link" href="https://web2-sorenmalik.vercel.app/account/login/">
          Sign in
        </a>
        <a className="account-link" href="https://web2-sorenmalik.vercel.app/account/register/">
          Sign up
        </a>
        <div className="extra">
          {['engineering', 'development', 'journey', 'hobbies', 'languages'].map((to) => item(to))}
        </div>
      </nav>
      <div className="preferences">
        <button
          className="motion"
          aria-label="Pause animations"
          aria-pressed="false"
          title="Pause animations"
        >
          <Pause />
          <Play />
        </button>
        <button
          className="theme"
          aria-label="Day mode"
          aria-pressed="false"
          title="Switch to day mode"
        >
          <span>
            <Moon />
            <Sun />
          </span>
        </button>
      </div>
    </header>
  )
}

function Footer() {
  return (
    <footer>
      <Logo />
      <nav aria-label="Site map">
        {Object.keys(pages).map((to) => (
          <Link to={to} key={to} />
        ))}
        <a href="https://web2-sorenmalik.vercel.app/account/login/">Sign in</a>
        <a href="https://web2-sorenmalik.vercel.app/account/register/">Sign up</a>
      </nav>
      <a href="#top" aria-label="Back to top">
        <ArrowUp />
      </a>
    </footer>
  )
}

function Site({ id, base, api }) {
  const origin = api && !api.startsWith('/') ? new URL(api).origin : null
  const policy = origin
    ? 'connect-src ' + origin + "; img-src 'self' " + origin + "; media-src 'self' " + origin
    : api
      ? "connect-src 'self'"
      : "connect-src 'none'"
  const home = id === 'index'
  const gallery = home || ['projects', 'editing'].includes(id)
  const [name, description] = pages[id]
  const title = home
    ? 'Soren Rezaee | Electrical Engineer, Web Developer & Video Editor'
    : name + ' | Soren Rezaee'
  const url = base && new URL(id + '.html', base).href
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta
          httpEquiv="Content-Security-Policy"
          content={
            "default-src 'self'; base-uri 'none'; object-src 'none'; form-action 'self'; " + policy
          }
        />
        <title>{title}</title>
        <meta name="description" content={description} />
        <meta name="theme-color" content="#100408" />
        <meta property="og:title" content={title} />
        <meta property="og:type" content="website" />
        <meta property="og:description" content={description} />
        <meta
          property="og:image"
          content={base ? new URL('art/share.jpg', base).href : 'art/share.jpg'}
        />
        <meta property="og:image:alt" content="Soren Rezaee — Personal Portfolio" />
        <meta property="og:image:width" content="1200" />
        <meta property="og:image:height" content="630" />
        {url && (
          <>
            <link rel="canonical" href={url} />
            <meta property="og:url" content={url} />
          </>
        )}
        <link rel="icon" href="icon.svg" />
        <link rel="preload" href="fonts/heading.woff2" as="font" crossOrigin="anonymous" />
        <script src="theme.js"></script>
        <link rel="stylesheet" href="main.css" />
        {api && <script src="live.js" defer></script>}
        <script src="client.js" defer></script>
        {gallery && <script src="gallery.js" defer></script>}
      </head>
      <body id="top" className={home ? 'home' : 'inside'}>
        <a className="skip" href="#main">
          Skip to content
        </a>
        <Header id={id} />
        <main id="main" tabIndex="-1" data-page={api ? id : undefined} data-api={api}>
          {home ? <Home /> : <Detail id={id} api={api} />}
        </main>
        <Footer />
        {gallery && <Viewer />}
      </body>
    </html>
  )
}

export function renderPages(base, api) {
  const render = api ? renderToString : renderToStaticMarkup
  if (base && !/^https?:\/\/.+\/$/.test(base))
    throw Error('SITE_URL must be an absolute HTTP(S) URL ending in /')
  return Object.fromEntries(
    Object.keys(pages).map((id) => [
      id + '.html',
      '<!doctype html>' + render(<Site id={id} base={base} api={api} />),
    ]),
  )
}
