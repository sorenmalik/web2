const setupForm = document.querySelector('#owner-setup')
const token = location.hash.slice(1)

// Keep the invitation out of HTTP URLs and remove it from navigation history.
if (/^[A-Za-z0-9_-]{43}$/.test(token)) {
  setupForm.elements.setup_token.value = token
  history.replaceState(null, '', location.pathname + location.search)
}
if (setupForm.elements.setup_token.value) {
  document.querySelector('#setup-help').hidden = true
  const fields = setupForm.querySelector('fieldset')
  fields.hidden = false
  fields.disabled = false
}
