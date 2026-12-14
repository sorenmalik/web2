import { createContext, useContext } from 'react'
import { degrees, github, languages, pages, university } from './profile.js'
import { edits, projects } from './work.js'

// This public snapshot is also rendered by the offline GitHub Pages build.
export const snapshot = {
  profile: {
    name: 'Soren Rezaee',
    roles: ['Electrical Engineer | Web Developer', 'Video Editor | M.Sc. Student'],
    bio: 'I build for the web, edit video and study how devices communicate, from IoT sensors to next-generation networks.',
    portrait: 'art/soren.webp',
    cv: 'Soren-Rezaee-CV.pdf',
    github,
    university,
  },
  pages,
  projects,
  edits,
  socials: [],
  sections: {
    degrees,
    skills: languages.map((title) => ({ title })),
    about: [
      {
        title: 'About Me',
        detail:
          'I’m an electrical engineer and a video editor. In engineering, I’m curious about how signals carry information. In editing, I explore how light and timing tell a story.',
      },
    ],
    development: [
      {
        title: 'Designing for the web',
        detail:
          'In the sneaker card, the shoe is the focal point. Size and color controls sit just below it. On the Digiwood page, several offers compete for attention, so the largest panel sets the starting point.',
      },
    ],
    research: [
      {
        title: 'Artificial Intelligence',
        detail: 'How can a network learn to predict a surge in traffic before it happens?',
      },
      {
        title: 'Internet of Things',
        detail: 'How can sensors stay connected while using very little power?',
      },
      {
        title: '6G & Next-Generation Networks',
        detail:
          'What would it take to keep communication reliable when thousands of devices share a small space?',
      },
    ],
    journey: [
      {
        focus: 'Foundation',
        title: 'Electrical Engineering',
        detail:
          'My bachelor’s degree focused on control, where feedback helps a system respond to change.',
      },
      {
        focus: 'Current studies',
        title: 'Telecommunications Systems',
        detail:
          'As a master’s student, I’m exploring communication networks, including the possibilities of AI, IoT and 6G.',
      },
      {
        focus: 'Alongside my studies',
        title: 'Web & Video',
        detail:
          'My portfolio brings two kinds of creative work together. One starts with a layout, the other with a frame.',
      },
    ],
    hobbies: [
      {
        title: 'Light & imagination',
        detail:
          'Moons keep finding their way into my edits. In one portrait, a violet disk acts as a spotlight. In another, a crescent turns a patch of sky into a place to sit.',
      },
    ],
    languages: [
      {
        title: 'English',
        focus: 'C2',
        detail:
          'At C2, a proficient user can follow complex writing and speech, bring ideas from different sources together and express subtle differences in meaning.',
      },
    ],
  },
}

export const Portfolio = createContext(snapshot)
export const usePortfolio = () => useContext(Portfolio)
