import { Images, Film, Send } from 'lucide-react'
import {
  GitHub,
  Link,
  Action,
  CV,
  Portrait,
  Facts,
  Shortcuts,
  Heading,
  Skills,
  Gallery,
} from './components.jsx'
import { Fragment } from 'react'
import { usePortfolio } from './content.js'

function Hero() {
  const { profile } = usePortfolio()
  return (
    <section className="hero" aria-label="Introduction">
      <div className="scene">
        <div className="sky"></div>
        <div className="moon">
          <img src="art/moon.webp" alt="" />
        </div>
        <Portrait />
        <div className="embers" aria-hidden="true">
          {Array.from({ length: 22 }, (_, i) => (
            <i key={i} />
          ))}
        </div>
      </div>
      <div className="intro">
        <p className="hello">
          Hi, I’m <span className="star" />
        </p>
        <h1>{profile.name}</h1>
        <p className="titles">
          {profile.roles.map((line, i) => (
            <Fragment key={i}>
              {i > 0 && <br />}
              {line.split('|').map((role, j) => (
                <Fragment key={j}>
                  {j > 0 && (
                    <>
                      {' '}
                      <b>|</b>{' '}
                    </>
                  )}
                  {role.trim()}
                </Fragment>
              ))}
            </Fragment>
          ))}
        </p>
        <p className="bio">{profile.bio}</p>
        <div className="actions">
          <a className="pill primary" href="#explore">
            Explore My World <span aria-hidden="true">→</span>
          </a>
          <CV />
        </div>
        <div className="social">
          <GitHub />
          <Link to="projects" aria-label="Web projects">
            <Images />
          </Link>
          <Link to="editing" aria-label="Editing portfolio">
            <Film />
          </Link>
          <Link to="contact" aria-label="Contact me">
            <Send />
          </Link>
        </div>
      </div>
      <nav className="roles" aria-label="Roles">
        <Link to="engineering">Engineer</Link>
        <Link to="development">Developer</Link>
        <Link to="editing">Editor</Link>
        <Link to="education">Student</Link>
        <Link to="hobbies">Creator</Link>
      </nav>
    </section>
  )
}

export default function Home() {
  const {
    projects,
    edits,
    sections: { about, degrees },
  } = usePortfolio()
  const [first, ...rest] = degrees
  return (
    <>
      <Hero />
      <Shortcuts />
      <div className="sections">
        <section className="overview" data-reveal="">
          <div>
            {about.map(({ title, detail }, i) => (
              <Fragment key={i}>
                <h2 className="accent">{title}</h2>
                <p>{detail}</p>
              </Fragment>
            ))}
            <Action to="about">More About Me</Action>
          </div>
          <img src="art/dish.webp" alt="" width="887" height="887" loading="lazy" />
          <Facts />
        </section>
        <section data-reveal="">
          <Heading to="skills" action="All Skills">
            My Skills
          </Heading>
          <Skills />
        </section>
        <section data-reveal="">
          <Heading to="projects" action="View All Projects">
            Featured Projects
          </Heading>
          <Gallery type="projects" items={projects.slice(0, 3)} />
        </section>
        <section data-reveal="">
          <Heading to="editing" action="View All Edits">
            Editing Portfolio
          </Heading>
          <Gallery type="edits" items={edits.slice(0, 4)} />
        </section>
        <section className="journey" data-reveal="">
          <Link to="journey" className="glass">
            <h2 className="accent">My Journey</h2>
            <div className="track">
              {first && (
                <>
                  <span>
                    {first.title.split(' in ')[0]}
                    <small>{first.title.split(' in ')[1]}</small>
                  </span>
                  {first.focus && (
                    <span>
                      {first.focus}
                      <small>Undergraduate focus</small>
                    </span>
                  )}
                </>
              )}
              {rest.map(({ title, focus }, i) => (
                <span key={i}>
                  {title}
                  <small>{focus}</small>
                </span>
              ))}
            </div>
          </Link>
          <Link to="engineering" className="glass landscape">
            Explore my
            <br />
            research interests →
          </Link>
        </section>
      </div>
    </>
  )
}
