const root = document.documentElement
const menu = document.querySelector('.menu')
const navigation = document.querySelector('#navigation')
const life = navigation.querySelector('details')
const compact = matchMedia('(max-width: 1200px)')

function setMenu(open) {
  menu.setAttribute('aria-expanded', String(open))
  navigation.classList.toggle('open', open)
}
menu.addEventListener('click', () => setMenu(!navigation.classList.contains('open')))
compact.addEventListener('change', () => {
  setMenu(false)
  life.open = false
})
function dismiss(event) {
  if (!life.contains(event.target)) life.open = false
  if (!navigation.contains(event.target) && !menu.contains(event.target)) setMenu(false)
}
document.addEventListener('click', dismiss)
document.addEventListener('focusin', dismiss)
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return
  if (life.open) {
    life.open = false
    life.querySelector('summary').focus()
  } else if (navigation.classList.contains('open')) {
    setMenu(false)
    menu.focus()
  }
})

const toggle = document.querySelector('.motion')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const scene = document.querySelector('.scene')
let paused = reduced.matches
try {
  paused ||= localStorage.getItem('motion') === 'off'
} catch {}

function motion(off) {
  paused = off
  root.classList.toggle('paused', paused)
  root.classList.toggle('animated', !paused)
  toggle.setAttribute('aria-pressed', String(paused))
  toggle.title = paused ? 'Resume animations' : 'Pause animations'
  if (paused && scene) scene.style.removeProperty('--depth')
}
motion(paused)
reduced.addEventListener('change', (event) => {
  if (event.matches) motion(true)
})
toggle.addEventListener('click', () => {
  motion(!paused)
  try {
    localStorage.setItem('motion', paused ? 'off' : 'on')
  } catch {}
})

if (scene) {
  let queued = false
  window.addEventListener(
    'scroll',
    () => {
      if (paused || queued || scrollY > innerHeight + 750) return
      queued = true
      requestAnimationFrame(() => {
        if (!paused) scene.style.setProperty('--depth', Math.round(scrollY * 0.12) + 'px')
        queued = false
      })
    },
    { passive: true },
  )
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        entry.target.classList.add('visible')
        observer.unobserve(entry.target)
      }
    },
    { rootMargin: '60px' },
  )
  document.querySelectorAll('[data-reveal]').forEach((section) => observer.observe(section))
}
