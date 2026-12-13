// Media for the 15 August midnight presentation of Nehru's "Tryst with Destiny" speech.
const FILE = 'https://commons.wikimedia.org/wiki/File:';

export const TRYST_AUDIO = 'music/tryst-with-destiny-nehru-1947.mp3';
// Silent footage is streamed from the Internet Archive instead of being copied into the site.
// Each reel plays from `start` to `end` (seconds; null = to the end) and then hands over to the next.
const IA = 'https://archive.org/';
export const TRYST_REEL = [
  {
    src: 'tryst/film-1947-delhi-colour.mp4',
    page: `${IA}details/1947-indian-independence-rare-color-video-clip`,
    start: 0, end: null,
    caption: 'Colour film of New Delhi on 15 August 1947: the Viceroy\'s House, the flag ceremony at Princes Park and the rainbow over the crowds.',
    credit: 'Rare 1947 colour footage (first 3 minutes), Internet Archive',
  },
  {
    src: 'tryst/film-india-wins-freedom-1947.mp4',
    page: `${IA}details/dli.MoI.films.006780`,
    start: 0, end: null,
    caption: 'Archival footage of the midnight session, the first flag and the crowds of Independence Day across the country.',
    credit: 'Films Division, Govt of India: "India Wins Freedom" (1985), 15:35-20:20, Internet Archive',
  },
  {
    src: `${IA}download/trysy-with-destiny-hindi/Trysy%20With%20Destiny%20Hindi.mp4`,
    page: `${IA}details/trysy-with-destiny-hindi`,
    start: 0, end: null,
    caption: 'Footage of the "Tryst with Destiny" speech.',
    credit: 'Internet Archive (public domain mark)',
  },
];

export const TRYST_QUOTE = [
  'Long years ago we made a tryst with destiny, and now the time comes when we shall redeem our pledge, not wholly or in full measure, but very substantially.',
  'At the stroke of the midnight hour, when the world sleeps, India will awake to life and freedom.',
];

export const TRYST_SLIDES = [
  { file: 'tryst/night-01.jpg', caption: 'The midnight session of the Constituent Assembly, Parliament House, New Delhi, 14-15 August 1947.', credit: 'File:Jawaharlal Nehru during the midnight session of the Constituent Assembly of India held on 14 and 15 August 1947.jpg' },
  { file: 'tryst/night-02.jpg', caption: 'Dr Rajendra Prasad, Jawaharlal Nehru and Lord Mountbatten at the midnight session of Parliament.', credit: 'File:Dr. Rajendra Prasad, Jawaharlal Nehru and Lord Mountbatten at Midnight Session of Parliament.jpg' },
  { file: 'tryst/night-07.jpg', caption: 'Members of the Assembly take the pledge of dedication to the service of India.', credit: 'File:Jawaharal Nehru and other members taking pledge.jpg' },
  { file: 'tryst/night-03.jpg', caption: 'Jawaharlal Nehru delivers the "Tryst with Destiny" speech.', credit: 'File:Jawaharlal Nehru delivering his "tryst with destiny" speech.jpg' },
  { file: 'tryst/night-04.jpg', caption: 'Nehru at the rostrum of the Central Hall of Parliament House.', credit: 'File:Jawaharlal Nehru gives his "tryst with destiny" speech at Parliament House in New Delhi in 1947 01.jpg' },
  { file: 'tryst/night-05.jpg', caption: 'The speech begins at the stroke of the midnight hour.', credit: 'File:Jawaharlal Nehru gives his "tryst with destiny" speech at Parliament House in New Delhi in 1947 (02).jpg' },
  { file: 'tryst/night-10.jpg', caption: 'Nehru speaks at the midnight session of Parliament.', credit: 'File:Jawaharlal Nehru making his “Tryst with Destiny” speech at the Midnight Session of Parliament.jpg' },
  { file: 'tryst/night-06.jpg', caption: 'The audience listens as India awakens to life and freedom.', credit: 'File:The audience at Jawaharlal Nehru\'s "tryst with destiny" speech.jpg' },
  { file: 'tryst/night-08.jpg', caption: 'Lord Mountbatten swears in Nehru as the first Prime Minister of free India, 15 August 1947.', credit: 'File:Lord Mountbatten swears in Jawaharlal Nehru as the first Prime Minister of free India on Aug 15, 1947.jpg' },
  { file: 'tryst/day-15.jpg', caption: 'Morning, 15 August 1947: the Hindustan Times front page announces "India Independent".', credit: 'File:The Hindustan Times front page 15 August 1947 (1187 × 1600).jpg' },
  { file: 'tryst/day-16.jpg', caption: 'The Statesman front page, 15 August 1947.', credit: 'File:The Statesman front page 15 August 1947.png' },
  { file: 'tryst/day-07.jpg', caption: 'Morning session: Lord Mountbatten addresses the Constituent Assembly on 15 August 1947, with Dr Rajendra Prasad at his right.', credit: 'File:Mountbatten addressing the Independence Day session of the Constituent Assembly on Aug 15, 1947.jpg' },
  { file: 'tryst/day-05.jpg', caption: 'Crowds throng North Block and South Block, New Delhi, on 15 August 1947.', credit: 'File:People throng North Block and South Block on 15 August 1947.jpg' },
  { file: 'tryst/day-04.jpg', caption: 'The national flag is hoisted at Chandni Chowk, Delhi, on Independence Day.', credit: 'File:Chandni Chowk on 15 August 1947.jpg' },
  { file: 'tryst/day-13.jpg', caption: 'A Delhi bazaar decorated with the national flag (Godrej & Boyce, Delhi, 15 August 1947).', credit: 'File:Godrej & Boyce, Delhi on 15 Aug 1947.jpg' },
  { file: 'tryst/day-12.jpg', caption: 'Delhi shops lit up for freedom: B. Lilaram & Sons on the night of 15 August 1947.', credit: 'File:B. Lilaram & Sons on 15 Aug 1947.jpg' },
  { file: 'tryst/day-14.jpg', caption: 'Lord and Lady Mountbatten watch a juggler with thousands of children at the Roshanara Club, Delhi, 15 August 1947.', credit: 'File:Lord and Lady Mountbatten at Roshanara Club.jpg' },
  { file: 'tryst/day-06.jpg', caption: 'Independence celebrations at the Red Fort, Delhi, 1947.', credit: 'File:Indian Independence Day at the Red Fort.jpg' },
  { file: 'tryst/night-09.jpg', caption: 'Prime Minister Nehru addresses the nation from the Red Fort (Photo Division archive, dated 15 August 1947).', credit: 'File:PM Nehru addresses the nation from the Red Fort on 15 August 1947 (cropped).jpg' },
  { file: 'tryst/day-11.jpg', caption: 'The Eastern Court, New Delhi, lit up on the night of 15 August 1947.', credit: 'File:The Eastern Court, New Delhi on 15 Aug 1947.jpg' },
  { file: 'tryst/day-08.jpg', caption: 'Illuminations across Delhi on the first Independence Day.', credit: 'File:Illuminations in Delhi on Independence Day in 1947.jpg' },
  { file: 'tryst/day-09.jpg', caption: 'New Delhi illuminated on 15 August 1947.', credit: 'File:Illuminations in New Delhi on 15 Aug 1947.jpg' },
  { file: 'tryst/day-10.jpg', caption: 'A Delhi clock tower outlined in lights on the night of Independence Day, 1947.', credit: 'File:Illuminations in New Delhi on Independence Day in 1947.jpg' },
  { file: 'tryst/day-01.jpg', caption: 'Lord and Lady Mountbatten with Jawaharlal Nehru at the first Independence Day celebrations in New Delhi.', credit: 'File:Lord Mountbatten, Edwina Mountbatten and Jawaharlal Nehru at the first Independence Day celebrations in New Delhi.jpg' },
  { file: 'tryst/day-02.jpg', caption: 'Mountbatten, Nehru and Rajendra Prasad at the Independence Day session of the Constituent Assembly.', credit: 'File:Lord Mountbatten, Jawaharlal Nehru and Rajendra Prasad at the Independence Day session of the Constituent Assembly.jpg' },
  { file: 'tryst/day-03.jpg', caption: 'Pandit Jawaharlal Nehru, the first Prime Minister of free India.', credit: 'File:Pandit Jawaharlal Nehru as the first Prime Minister of free India.jpg' },
].map(s => ({ ...s, page: FILE + encodeURIComponent(s.credit.replace(/^File:/, '').replace(/ /g, '_')) }));

export const TRYST_EVENT = 'ij-tryst-open';

// True from 00:00 to 00:09 IST on 15 August; returns the year key or null.
export function midnightWindowYear(now = new Date()) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' })
      .formatToParts(now).map(p => [p.type, p.value]),
  );
  return Number(parts.month) === 8 && Number(parts.day) === 15 && Number(parts.hour) === 0 && Number(parts.minute) < 10 ? parts.year : null;
}
