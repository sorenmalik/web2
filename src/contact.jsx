import { useEffect, useState } from 'react'
import { Send } from 'lucide-react'
import { readApi } from './api.js'

const fields = [
  { name: 'name', label: 'Name', maxLength: 100, autoComplete: 'name' },
  { name: 'email', label: 'Email', type: 'email', maxLength: 254, autoComplete: 'email' },
  { name: 'subject', label: 'Subject', maxLength: 160 },
  { name: 'message', label: 'Message', maxLength: 5000 },
]

export default function ContactForm({ api }) {
  const [state, setState] = useState('loading')
  const [errors, setErrors] = useState({})
  const [notice, setNotice] = useState('')
  useEffect(() => setState('ready'), [])

  async function send(event) {
    event.preventDefault()
    if (state !== 'ready') return
    const form = event.currentTarget
    const payload = Object.fromEntries(new FormData(form))
    setState('sending')
    setErrors({})
    setNotice('Connecting to the contact service…')
    try {
      const health = await readApi(api, 'health/')
      if (health.status !== 'ok') throw Error('Service unavailable')
    } catch {
      setNotice('The contact service is unavailable. Your message is still here. Please try again.')
      setState('ready')
      return
    }

    setNotice('Sending your message…')
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 15000)
    try {
      const response = await fetch(api + 'contact/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        credentials: 'omit',
        redirect: 'error',
        signal: controller.signal,
      })
      if (response.status === 201) {
        form.reset()
        setNotice('Message received. Thank you for getting in touch!')
      } else if (response.status === 400) {
        const data = await response.json()
        const issues = {}
        for (const { name } of fields) {
          if (Array.isArray(data[name])) issues[name] = data[name].join(' ')
        }
        setErrors(issues)
        setNotice('Please check your details and try again.')
      } else if (response.status === 429) {
        setNotice('Too many requests. Please wait before sending another message.')
      } else {
        throw Error('Message unavailable')
      }
    } catch {
      setNotice(
        'Delivery could not be confirmed. Your message is still here. Please try again later.',
      )
    } finally {
      clearTimeout(timeout)
      setState('ready')
    }
  }

  return (
    <form
      id="contact-form"
      className="glass"
      onSubmit={send}
      method="post"
      aria-labelledby="contact-heading"
    >
      <h2 id="contact-heading" className="accent">
        Send a message
      </h2>
      <fieldset disabled={state !== 'ready'}>
        {fields.map(({ name, label, ...props }) => {
          const Field = name === 'message' ? 'textarea' : 'input'
          return (
            <label key={name}>
              {label}
              <Field
                {...props}
                name={name}
                required
                aria-invalid={!!errors[name]}
                aria-describedby={errors[name] ? name + '-error' : undefined}
              />
              {errors[name] && <small id={name + '-error'}>{errors[name]}</small>}
            </label>
          )
        })}
        <label aria-hidden="true" className="contact-trap">
          Website
          <input name="website" tabIndex={-1} autoComplete="off" />
        </label>
        <button className="primary pill" type="submit">
          <Send />
          Send Message
        </button>
      </fieldset>
      <p id="contact-status" role="status" aria-live="polite">
        {notice}
      </p>
    </form>
  )
}
