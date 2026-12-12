export const COLLECTIONS = [
  {
    id: 'jataka',
    name: 'Jataka Tales',
    native: 'जातक कथा',
    accent: '#d9a21b',
    tradition: 'Buddhist',
    summary: 'Stories of the Buddha\u2019s many earlier births as the Bodhisattva, told as animals, kings and ordinary people who practise generosity, patience and wisdom.',
    facts: [
      'The Pali collection counts 547 poems (Khuddaka Nikaya), each framed by a story of the present and a story of the past.',
      'Scenes are carved at Bharhut and Sanchi (about 2nd to 1st century BCE) and painted at Ajanta.',
      'Reliefs at Borobudur in Java show them far from their homeland.',
    ],
    tales: [
      { name: 'The Monkey King (Mahakapi)', moral: 'A true leader puts his own body between his troop and harm.' },
      { name: 'The Banyan Deer (Nigrodhamiga)', moral: 'Compassion can move even a king who hunts.' },
      { name: 'The Hare in the Moon (Sasa)', moral: 'Selfless giving is the highest offering.' },
      { name: 'King Sibi', moral: 'Generosity and a promise kept without counting the cost.' },
      { name: 'Vessantara', moral: 'Perfect giving, the last and best loved of the great births.' },
    ],
  },
  {
    id: 'panchatantra',
    name: 'Panchatantra',
    native: 'पञ्चतन्त्र',
    accent: '#138808',
    tradition: 'Sanskrit niti',
    summary: 'Five books of animal fables, attributed to Vishnu Sharma, told to teach three dull princes statecraft, friendship and shrewd everyday judgement.',
    facts: [
      'Its five books are Mitra-bheda, Mitra-labha, Kakolukiya, Labdhapranasha and Aparikshitakaraka.',
      'The original is lost; the oldest surviving forms are Sanskrit recensions. Its date is debated, with estimates from about the 3rd century BCE to the 3rd century CE.',
      'Stories sit inside stories, a frame structure later copied across the world.',
    ],
    tales: [
      { name: 'The Monkey and the Crocodile', moral: 'Quick wit turns danger around.' },
      { name: 'The Crows and the Owls', moral: 'Know your enemy, and do not trust blindly.' },
      { name: 'The Blue Jackal', moral: 'Borrowed colours fade; a false identity does not last.' },
      { name: 'The Tortoise and the Geese', moral: 'Listen to good advice and mind your tongue.' },
      { name: 'The Brahmin and the Mongoose', moral: 'Act only after you know the facts.' },
    ],
  },
];

// Well-documented stages of the Panchatantra's travel west, with the Jataka's spread alongside.
export const STORY_JOURNEY = [
  { era: '3rd c. BCE to 3rd c. CE', place: 'India', text: 'Jataka stories are carved at Bharhut and Sanchi, and the Panchatantra takes shape in Sanskrit.', side: 'both' },
  { era: 'About 3rd c. BCE onwards', place: 'Sri Lanka and Southeast Asia', text: 'Buddhist missions carry the Jatakas to Sri Lanka and on to Myanmar, Thailand and Java, where they reach the walls of Borobudur.', side: 'jataka' },
  { era: 'About 570 CE', place: 'Sasanian Persia', text: 'The physician Burzoe brings the Panchatantra to the court of Khosrow I and it is rendered in Middle Persian, then into Syriac as Kalilag and Damnag.', side: 'panchatantra' },
  { era: 'About 750 CE', place: 'Baghdad', text: 'Ibn al-Muqaffa\u2019 translates it into Arabic as Kalila wa Dimna, a classic of Arabic prose.', side: 'panchatantra' },
  { era: '11th to 13th c.', place: 'Byzantium, Spain and Italy', text: 'Greek, Hebrew, Castilian and Latin versions follow, including John of Capua\u2019s Latin Directorium (about 1270).', side: 'panchatantra' },
  { era: '15th to 17th c.', place: 'Germany, England, France', text: 'German print (1480) and Thomas North\u2019s English Fables of Bidpai (1570) carry the tales into Europe\u2019s vernaculars; La Fontaine draws on the tradition.', side: 'panchatantra' },
  { era: 'Today', place: 'Worldwide', text: 'Children everywhere meet these animals in schoolbooks, comics and films. Few traditions have travelled as far.', side: 'both' },
];
