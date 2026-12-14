import {
  ArrowRight,
  ArrowUpRight,
  GraduationCap,
  CodeXml,
  Languages,
  Clapperboard,
  Cpu,
  Gamepad2,
  UserRound,
  Download,
  Play,
  Expand,
  X,
  BrainCircuit,
  RadioTower,
  Network,
  SatelliteDish,
  Laptop,
  Workflow,
} from 'lucide-react'
import { snapshot, usePortfolio } from './content.js'

export function Link({ to, children, ...props }) {
  const { pages } = usePortfolio()
  return (
    <a href={to + '.html'} {...props}>
      {children ?? pages[to][0]}
    </a>
  )
}

export function Action({ to, children, primary = false }) {
  return (
    <Link to={to} className={'pill' + (primary ? ' primary' : '')}>
      {children}
      <ArrowRight />
    </Link>
  )
}

export function CV() {
  return (
    <a className="pill" href={usePortfolio().profile.cv} download>
      Download CV <Download />
    </a>
  )
}

export function GitHub({ label = 'GitHub profile', className }) {
  const {
    profile: { github },
  } = usePortfolio()
  const handle = new URL(github).pathname.split('/').filter(Boolean)[0] || 'GitHub'
  return (
    <a href={github} aria-label={className ? undefined : label} className={className}>
      <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M12 .7a11.6 11.6 0 0 0-3.67 22.6c.58.11.79-.25.79-.56v-2.16c-3.23.7-3.91-1.37-3.91-1.37-.53-1.35-1.29-1.7-1.29-1.7-1.06-.72.08-.71.08-.71 1.17.08 1.79 1.2 1.79 1.2 1.04 1.77 2.72 1.26 3.38.96.11-.75.41-1.26.74-1.55-2.58-.29-5.3-1.29-5.3-5.74 0-1.27.46-2.31 1.2-3.12-.12-.29-.52-1.48.12-3.08 0 0 .98-.31 3.2 1.19a11.08 11.08 0 0 1 5.83 0c2.22-1.5 3.19-1.19 3.19-1.19.64 1.6.24 2.79.12 3.08.75.81 1.2 1.85 1.2 3.12 0 4.46-2.72 5.44-5.31 5.73.42.36.79 1.07.79 2.16v3.18c0 .31.21.68.8.56A11.6 11.6 0 0 0 12 .7Z" />
      </svg>
      {className && (
        <>
          @{handle} <ArrowUpRight />
        </>
      )}
    </a>
  )
}

export function Portrait() {
  const { profile } = usePortfolio()
  return (
    <img
      className="portrait"
      src={profile.portrait}
      srcSet={
        profile.portrait === snapshot.profile.portrait
          ? 'art/soren-small.webp 660w, art/soren.webp 1254w'
          : undefined
      }
      sizes="(max-width: 760px) 76vw, (min-width: 1600px) 700px, 45vw"
      alt={profile.name}
      width="1254"
      height="1254"
      fetchPriority="high"
    />
  )
}

export function Facts() {
  const {
    profile: { university },
    sections: { skills, languages, degrees },
  } = usePortfolio()
  const degree = degrees.at(-1)
  const [language] = languages
  return (
    <aside className="glass facts">
      <h2>Quick Facts</h2>
      <Link to="education">
        <GraduationCap />
        <span>
          {degree && [degree.title, degree.focus].filter(Boolean).join(' in ')}
          <small>{university}</small>
        </span>
      </Link>
      <Link to="development">
        <CodeXml />
        <span>
          Programming Languages<small>{skills.map((skill) => skill.title).join(', ')}</small>
        </span>
      </Link>
      {language && (
        <Link to="languages">
          <Languages />
          {language.title} Proficiency {language.focus && '— ' + language.focus}
        </Link>
      )}
      <Link to="editing">
        <Clapperboard />
        Video Editing Portfolio
      </Link>
    </aside>
  )
}

const paths = [
  [Cpu, 'engineering', 'Engineering'],
  [CodeXml, 'development', 'Development'],
  [Clapperboard, 'editing', 'Video Editing'],
  [Languages, 'languages', 'English (C2)'],
  [Gamepad2, 'hobbies', 'Hobbies'],
  [UserRound, 'about', 'About Me'],
]
export function Shortcuts() {
  const [language] = usePortfolio().sections.languages
  return (
    <nav aria-label="Explore my world" id="explore" className="shortcuts">
      {paths.map(([Icon, to, label]) => (
        <Link key={to} to={to} className="glass tile">
          <Icon />
          {to === 'languages'
            ? language
              ? language.title + (language.focus ? ' (' + language.focus + ')' : '')
              : 'Languages'
            : label}
        </Link>
      ))}
    </nav>
  )
}

const areas = [
  [Laptop, 'Web Development', 'development'],
  [BrainCircuit, 'AI', 'engineering'],
  [Workflow, 'Control', 'education'],
  [Network, 'IoT', 'engineering'],
  [RadioTower, '6G Networks', 'engineering'],
  [SatelliteDish, 'Telecom', 'engineering'],
]
export function Skills() {
  const { skills } = usePortfolio().sections
  return (
    <div className="skills">
      <ul className="code-list">
        {skills.map(({ title: name, focus, detail }) => (
          <li key={name}>
            <CodeXml />
            <span>
              {name}
              {focus && <small>{focus}</small>}
              {detail && <small>{detail}</small>}
            </span>
          </li>
        ))}
      </ul>
      <div className="areas">
        {areas.map(([Icon, label, to]) => (
          <Link to={to} className="glass tile" key={label}>
            <Icon />
            {label}
          </Link>
        ))}
      </div>
    </div>
  )
}

export function Heading({ children, to, action }) {
  return (
    <div className="heading">
      <h2>{children}</h2>
      {to && <Action to={to}>{action}</Action>}
    </div>
  )
}

export function Gallery({ items, type, detailed = false }) {
  if (!items.length) return <p>No work has been published here yet.</p>
  return (
    <div className={'gallery ' + type + (detailed ? ' detailed' : '')}>
      {items.map(({ image, title, description, video, technologies, url }, index) => (
        <figure key={index + title}>
          <button
            className="thumb"
            data-image={image}
            data-video={video}
            data-title={title}
            data-description={description}
            aria-haspopup="dialog"
            aria-label={(video ? 'Play ' : 'View ') + title}
          >
            <img src={image} loading="lazy" alt="" />
            <span>{title}</span>
            <i>{video ? <Play /> : type === 'edits' ? <Expand /> : <ArrowUpRight />}</i>
          </button>
          {detailed && (
            <figcaption>
              {description}
              {technologies && <small>{technologies}</small>}
              {url && (
                <a href={url}>
                  View project <ArrowUpRight />
                </a>
              )}
            </figcaption>
          )}
        </figure>
      ))}
    </div>
  )
}

export function Viewer() {
  return (
    <dialog aria-labelledby="viewer-title" aria-describedby="viewer-description">
      <form method="dialog">
        <button autoFocus aria-label="Close viewer">
          <X />
        </button>
      </form>
      <div id="media"></div>
      <h2 id="viewer-title"></h2>
      <p id="viewer-description"></p>
    </dialog>
  )
}
