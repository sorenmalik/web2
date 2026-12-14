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
import { pages, degrees, github, languages } from './profile.js'
import { edits, projects } from './work.js'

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

const research = [
  [
    BrainCircuit,
    'Artificial Intelligence',
    'How can a network learn to predict a surge in traffic before it happens?',
  ],
  [Network, 'Internet of Things', 'How can sensors stay connected while using very little power?'],
  [
    RadioTower,
    '6G & Next-Generation Networks',
    'What would it take to keep communication reliable when thousands of devices share a small space?',
  ],
]
function Engineering() {
  return (
    <section className="research">
      <div>
        <h2 className="accent">Research Interests</h2>
        {research.map(([Icon, title, question]) => (
          <article key={title}>
            <Icon />
            <div>
              <h3>{title}</h3>
              <p>{question}</p>
            </div>
          </article>
        ))}
      </div>
      <img src="art/dish.webp" alt="" width="887" height="887" />
    </section>
  )
}

function Development() {
  return (
    <div className="development">
      <div className="glass editor">
        <strong>
          <CodeXml /> Programming Languages
        </strong>
        <ol>
          {languages.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ol>
        <a href={github + '/web2'}>
          View this site on GitHub <ArrowUpRight />
        </a>
      </div>
      <div>
        <h2 className="accent">Designing for the web</h2>
        <p>
          In the sneaker card, the shoe is the focal point. Size and color controls sit just below
          it. On the Digiwood page, several offers compete for attention, so the largest panel sets
          the starting point.
        </p>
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
  return (
    <div className="timeline">
      <article>
        <small>Foundation</small>
        <h2>Electrical Engineering</h2>
        <p>
          My bachelor’s degree focused on control, where feedback helps a system respond to change.
        </p>
        <Action to="education">Education</Action>
      </article>
      <article>
        <small>Current studies</small>
        <h2>Telecommunications Systems</h2>
        <p>
          As a master’s student, I’m exploring communication networks, including the possibilities
          of AI, IoT and 6G.
        </p>
        <Action to="engineering">Engineering</Action>
      </article>
      <article>
        <small>Alongside my studies</small>
        <h2>Web & Video</h2>
        <p>
          My portfolio brings two kinds of creative work together. One starts with a layout, the
          other with a frame.
        </p>
        <div className="actions">
          <Action to="projects">Web Projects</Action>
          <Action to="editing">Edits</Action>
        </div>
      </article>
    </div>
  )
}

function Hobbies() {
  return (
    <div className="interests">
      <div className="prints">
        {edits.slice(1).map(({ title, image, description }) => (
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
  return (
    <section className="language glass">
      <div className="level">C2</div>
      <div>
        <Languages />
        <h2>English</h2>
        <p>
          At C2, a proficient user can follow complex writing and speech, bring ideas from different
          sources together and express subtle differences in meaning.
        </p>
        <a
          className="pill"
          href="https://www.coe.int/en/web/common-european-framework-reference-languages/level-descriptions"
        >
          <BookOpen /> CEFR levels <ArrowUpRight />
        </a>
      </div>
    </section>
  )
}

function Contact() {
  return (
    <div className="contact-panel">
      <div className="actions">
        <GitHub className="pill primary" label="Visit @sorenmalik on GitHub" />
        <CV />
      </div>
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
  projects: () => <Gallery type="projects" items={projects} detailed />,
  editing: () => <Gallery type="edits" items={edits} detailed />,
}

export default function Detail({ id }) {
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
      <View />
    </div>
  )
}
