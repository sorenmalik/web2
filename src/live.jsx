import { useEffect, useState } from 'react'
import { hydrateRoot } from 'react-dom/client'
import { Portfolio, snapshot } from './content.js'
import Home from './home.jsx'
import Detail from './pages.jsx'

const main = document.querySelector('#main')
const { api, page } = main.dataset

function safeURL(value, media = false) {
  if (!value || typeof value !== 'string') return ''
  try {
    const url = media ? new URL(value, location.href) : new URL(value)
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) return ''
    if (media && ![location.origin, new URL(api, location.href).origin].includes(url.origin))
      return ''
    return media ? value : url.href
  } catch {
    return ''
  }
}

function cleanWorks(items) {
  return items
    .map(({ title, description, image, video, technologies, url }) => ({
      title,
      description,
      technologies,
      image: safeURL(image, true),
      video: safeURL(video, true),
      url: safeURL(url),
    }))
    .filter((work) => work.image)
}

function normalize(data) {
  const { profile, pages, projects, edits, sections, socials } = data
  const { portrait, github, cv } = snapshot.profile
  if (!Array.isArray(profile.roles) || !profile.roles.every((line) => typeof line === 'string'))
    throw Error('Invalid roles')
  for (const key of Object.keys(snapshot.sections)) {
    if (!(key in sections)) continue
    if (
      !Array.isArray(sections[key]) ||
      sections[key].some((item) => typeof item?.title !== 'string')
    )
      throw Error('Invalid section')
  }
  const safeProfile = {
    ...snapshot.profile,
    ...profile,
    portrait: safeURL(profile.portrait, true) || portrait,
    cv: safeURL(profile.cv, true) || cv,
    github: safeURL(profile.github) || github,
  }
  // Preserve intentionally empty collections when all items are unpublished.
  return {
    pages: { ...snapshot.pages, ...pages },
    profile: safeProfile,
    projects: cleanWorks(projects),
    edits: cleanWorks(edits),
    sections: { ...snapshot.sections, ...sections },
    socials: socials.filter((item) => safeURL(item.url)),
  }
}

function applyMetadata({ pages, profile }) {
  const [title, description] = pages[page]
  document.title =
    page === 'index'
      ? profile.name + ' | ' + profile.roles.join(' · ')
      : title + ' | ' + profile.name
  document.querySelector('meta[name="description"]').content = description
  document.querySelector('meta[property="og:description"]').content = description
  document.querySelector('meta[property="og:title"]').content = document.title
}

function LiveContent() {
  const [portfolio, setPortfolio] = useState(snapshot)
  useEffect(() => {
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 8000)
    fetch(api + 'content/', { signal: controller.signal, credentials: 'omit', redirect: 'error' })
      .then((response) => {
        if (!response.ok) throw Error('Content unavailable')
        return response.json()
      })
      .then((data) => {
        const current = normalize(data)
        applyMetadata(current)
        setPortfolio(current)
      })
      .catch(() => {
        // Preserve the static website when the CMS is offline.
        main.dataset.content = 'fallback'
      })
      .finally(() => clearTimeout(timeout))
    return () => controller.abort()
  }, [])
  useEffect(() => {
    if (portfolio !== snapshot) main.dataset.content = 'live'
  }, [portfolio])
  return (
    <Portfolio.Provider value={portfolio}>
      {page === 'index' ? <Home /> : <Detail id={page} api={api} />}
    </Portfolio.Provider>
  )
}

hydrateRoot(main, <LiveContent />)
