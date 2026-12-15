export async function readApi(api, resource, signal) {
  const url = new URL(resource, new URL(api, location.href))
  const request = new AbortController()
  const cancel = () => request.abort()
  const deadline = setTimeout(cancel, 15000)
  if (signal?.aborted) cancel()
  else signal?.addEventListener('abort', cancel, { once: true })
  try {
    const response = await fetch(url, {
      credentials: 'omit',
      redirect: 'error',
      signal: request.signal,
    })
    if (!response.ok) throw Error('Service unavailable')
    return await response.json()
  } finally {
    clearTimeout(deadline)
    signal?.removeEventListener('abort', cancel)
  }
}
