const viewer = document.querySelector('dialog')
const frame = viewer.querySelector('#media')
document.addEventListener('click', (event) => {
  const button = event.target.closest('.thumb')
  if (!button) return
  const { title, description, video, image } = button.dataset
  viewer.querySelector('h2').textContent = title
  viewer.querySelector('p').textContent = description
  const item = document.createElement(video ? 'video' : 'img')
  if (video) {
    item.controls = true
    item.playsInline = true
    item.poster = image
    item.setAttribute('aria-label', title)
  } else {
    item.alt = description
  }
  item.src = video || image
  frame.replaceChildren(item)
  viewer.showModal()
  if (video)
    item.play().catch(() => {
      /* Native controls remain available. */
    })
})
viewer.addEventListener('close', () => {
  frame.querySelector('video')?.pause()
  frame.replaceChildren()
})
viewer.addEventListener('click', (event) => {
  if (event.target === viewer) viewer.close()
})
