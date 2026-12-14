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
import { edits, projects } from './work.js'

function Hero() {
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
        <h1>Soren Rezaee</h1>
        <p className="titles">
          Electrical Engineer <b>|</b> Web Developer
          <br />
          Video Editor <b>|</b> M.Sc. Student
        </p>
        <p className="bio">
          I build for the web, edit video and study how devices communicate, from IoT sensors to
          next-generation networks.
        </p>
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
  return (
    <>
      <Hero />
      <Shortcuts />
      <div className="sections">
        <section className="overview" data-reveal="">
          <div>
            <h2 className="accent">About Me</h2>
            <p>
              I’m an electrical engineer and a video editor. In engineering, I’m curious about how
              signals carry information. In editing, I explore how light and timing tell a story.
            </p>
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
          <Gallery type="projects" items={projects} />
        </section>
        <section data-reveal="">
          <Heading to="editing" action="View All Edits">
            Editing Portfolio
          </Heading>
          <Gallery type="edits" items={edits} />
        </section>
        <section className="journey" data-reveal="">
          <Link to="journey" className="glass">
            <h2 className="accent">My Journey</h2>
            <div className="track">
              <span>
                B.Sc.<small>Electrical Engineering</small>
              </span>
              <span>
                Control<small>Undergraduate focus</small>
              </span>
              <span>
                M.Sc. Student<small>Telecommunications Systems</small>
              </span>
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
