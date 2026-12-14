function delay(milliseconds, signal) {
  return new Promise((resolve) => {
    const finish = () => {
      clearTimeout(timer)
      signal.removeEventListener('abort', finish)
      resolve()
    }
    const timer = setTimeout(finish, milliseconds)
    signal.addEventListener('abort', finish, { once: true })
  })
}

export async function readApi(api, resource, signal) {
  const url = new URL(resource, new URL(api, location.href))
  const canSleep = url.hostname.endsWith('.onrender.com')
  const request = new AbortController()
  const cancel = () => request.abort()
  const deadline = setTimeout(cancel, canSleep ? 75000 : 8000)
  if (signal?.aborted) cancel()
  else signal?.addEventListener('abort', cancel, { once: true })

  try {
    while (!request.signal.aborted) {
      try {
        const response = await fetch(url, {
          credentials: 'omit',
          redirect: 'error',
          signal: request.signal,
        })
        if (!response.ok) throw Error('Service unavailable')
        return await response.json()
      } catch (error) {
        if (!canSleep || request.signal.aborted) throw error
        // Retry reads during a cold start. Contact submissions are sent once.
        await delay(6000, request.signal)
      }
    }
    throw Error('Service unavailable')
  } finally {
    clearTimeout(deadline)
    signal?.removeEventListener('abort', cancel)
  }
}
