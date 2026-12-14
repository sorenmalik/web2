// Apply the saved palette before the stylesheet paints, including on a history restore.
const root = document.documentElement
const themeColor = document.querySelector('meta[name="theme-color"]')

function setTheme(light) {
  root.dataset.theme = light ? 'light' : 'dark'
  themeColor.content = light ? '#f0e4df' : '#100408'
  const button = document.querySelector('.theme')
  if (button) {
    button.setAttribute('aria-pressed', String(light))
    button.title = light ? 'Switch to night mode' : 'Switch to day mode'
  }
}

function restore() {
  try {
    setTheme(localStorage.getItem('theme') === 'light')
  } catch {
    setTheme(root.dataset.theme === 'light')
  }
}
restore()
document.addEventListener('DOMContentLoaded', () => {
  setTheme(root.dataset.theme === 'light')
  document.querySelector('.theme').addEventListener('click', () => {
    setTheme(root.dataset.theme !== 'light')
    try {
      localStorage.setItem('theme', root.dataset.theme)
    } catch {
      // The current page can still change theme when browser storage is disabled.
    }
  })
})
window.addEventListener('pageshow', (event) => {
  if (event.persisted) restore()
})
window.addEventListener('storage', (event) => {
  if (event.key === 'theme' || event.key === null) restore()
})
