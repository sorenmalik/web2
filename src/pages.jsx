import {
  GraduationCap,
  RadioTower,
  Network,
  BrainCircuit,
  ArrowUpRight,
  BookOpen,
  Languages,
  CodeXml,
  Film,
} from 'lucide-react'
import { Action, Link, Portrait, Facts, Skills, Gallery, GitHub, CV } from './components.jsx'
import { Fragment } from 'react'
import { usePortfolio } from './content.js'
import ContactForm from './contact.jsx'

function About() {
  return (
    <div className="personal">
      <div className="headshot">
        <Portrait />
      </div>
      <div>
        <Facts />
        <div className="actions">
          <Action to="journey" primary>
            My Journey
          </Action>
          <CV />
        </div>
      </div>
    </div>
  )
}

function Education() {
  const { degrees } = usePortfolio().sections
  return (
    <div className="degrees">
      {[...degrees].reverse().map(({ title, focus, detail }) => (
        <article className="glass" key={title}>
          <GraduationCap />
          <h2>{title}</h2>
          <h3>{focus}</h3>
          <p>{detail}</p>
        </article>
      ))}
      <Action to="engineering">Research Interests</Action>
    </div>
  )
}

function Engineering() {
  const icons = [BrainCircuit, Network, RadioTower]
  const { research } = usePortfolio().sections
  return (
    <section className="research">
      <div>
        <h2 className="accent">Research Interests</h2>
        {research.map(({ title, focus, detail }, i) => {
          const Icon = icons[i] || RadioTower
          return (
            <article key={title}>
              <Icon />
              <div>
                <h3>{title}</h3>
                <p>
                  {focus && <small>{focus}</small>}
                  {detail}
                </p>
              </div>
            </article>
          )
        })}
      </div>
      <img src="art/dish.webp" alt="" width="887" height="887" />
    </section>
  )
}

function Development() {
  const {
    sections: { skills, development },
  } = usePortfolio()
  return (
    <div className="development">
      <div className="glass editor">
        <strong>
          <CodeXml /> Programming Languages
        </strong>
        <ol>
          {skills.map(({ title: item }) => (
            <li key={item}>{item}</li>
          ))}
        </ol>
        <a href="https://github.com/sorenmalik/web2">
          View this site on GitHub <ArrowUpRight />
        </a>
      </div>
      <div>
        {development.map(({ title, detail }, i) => (
          <Fragment key={i}>
            <h2 className="accent">{title}</h2>
            <p>{detail}</p>
          </Fragment>
        ))}
        <Action to="projects" primary>
          Explore Projects
        </Action>
      </div>
    </div>
  )
}

function SkillPage() {
  return (
    <>
      <Skills />
      <div className="disciplines">
        {[
          [RadioTower, 'engineering', 'Control & Telecommunications'],
          [CodeXml, 'development', 'Web Development'],
          [Film, 'editing', 'Video Editing'],
        ].map(([Icon, to, label]) => (
          <Link key={to} to={to}>
            <Icon />
            <span>{label}</span>
            <ArrowUpRight />
          </Link>
        ))}
      </div>
    </>
  )
}

function Journey() {
  const { journey } = usePortfolio().sections
  return (
    <div className="timeline">
      {journey.map(({ title, focus, detail }, i) => (
        <article key={i}>
          <small>{focus}</small>
          <h2>{title}</h2>
          <p>{detail}</p>
          {i === 0 && <Action to="education">Education</Action>}
          {i === 1 && <Action to="engineering">Engineering</Action>}
          {i === 2 && (
            <div className="actions">
              <Action to="projects">Web Projects</Action>
              <Action to="editing">Edits</Action>
            </div>
          )}
        </article>
      ))}
    </div>
  )
}

function Hobbies() {
  const {
    edits,
    sections: { hobbies },
  } = usePortfolio()
  return (
    <div className="interests">
      <div className="prints">
        {edits
          .filter((work) => !work.video)
          .slice(0, 3)
          .map(({ title, image, description }) => (
            <figure key={title}>
              <img src={image} alt={description} />
              <figcaption>{title}</figcaption>
            </figure>
          ))}
      </div>
      <div>
        <h2 className="accent">Light & imagination</h2>
        <p>
          Moons keep finding their way into my edits. In one portrait, a violet disk acts as a
          spotlight. In another, a crescent turns a patch of sky into a place to sit.
        </p>
        <Action to="editing">See the Edits</Action>
      </div>
    </div>
  )
}

function LanguagePage() {
  const { languages } = usePortfolio().sections
  return languages.map(({ title, focus, detail }, i) => (
    <section className="language glass" key={i}>
      {focus && <div className="level">{focus}</div>}
      <div>
        <Languages />
        <h2>{title}</h2>
        <p>{detail}</p>
        {focus && /^[ABC][12]$/.test(focus) && (
          <a
            className="pill"
            href="https://www.coe.int/en/web/common-european-framework-reference-languages/level-descriptions"
          >
            <BookOpen /> CEFR levels <ArrowUpRight />
          </a>
        )}
      </div>
    </section>
  ))
}

function Contact({ api }) {
  const { socials } = usePortfolio()
  return (
    <div className="contact-panel">
      <div className="actions">
        <GitHub className="pill primary" />
        <CV />
        {socials.map(({ title, url }, i) => (
          <a key={i} href={url} className="pill">
            {title} <ArrowUpRight />
          </a>
        ))}
      </div>
      {api && <ContactForm api={api} />}
      <img src="art/moon.webp" alt="" />
    </div>
  )
}

const views = {
  about: About,
  education: Education,
  engineering: Engineering,
  development: Development,
  skills: SkillPage,
  journey: Journey,
  hobbies: Hobbies,
  languages: LanguagePage,
  contact: Contact,
  projects: () => <Gallery type="projects" items={usePortfolio().projects} detailed />,
  editing: () => <Gallery type="edits" items={usePortfolio().edits} detailed />,
}

export default function Detail({ id, api }) {
  const { pages } = usePortfolio()
  const [title, description] = pages[id]
  const View = views[id]
  return (
    <div className={'detail page-' + id}>
      <div className="page-heading">
        <Link to="index">Home</Link>
        <span aria-hidden="true"> / </span>
        {title}
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <View api={api} />
    </div>
  )
}
