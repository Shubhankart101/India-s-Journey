// Media for the 15 August midnight presentation of Nehru's "Tryst with Destiny" speech.
const FILE = 'https://commons.wikimedia.org/wiki/File:';

export const TRYST_AUDIO = 'music/tryst-with-destiny-nehru-1947.mp3';
// Silent footage is streamed from the Internet Archive (public domain mark) instead of being copied into the site.
export const TRYST_VIDEO = 'https://archive.org/download/trysy-with-destiny-hindi/Trysy%20With%20Destiny%20Hindi.mp4';
export const TRYST_VIDEO_PAGE = 'https://archive.org/details/trysy-with-destiny-hindi';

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
  { file: 'tryst/night-06.jpg', caption: 'The audience listens as India awakens to life and freedom.', credit: 'File:The audience at Jawaharlal Nehru\'s "tryst with destiny" speech.jpg' },
  { file: 'tryst/night-08.jpg', caption: 'Lord Mountbatten swears in Nehru as the first Prime Minister of free India, 15 August 1947.', credit: 'File:Lord Mountbatten swears in Jawaharlal Nehru as the first Prime Minister of free India on Aug 15, 1947.jpg' },
  { file: 'tryst/night-09.jpg', caption: 'Prime Minister Nehru addresses the nation from the Red Fort (Photo Division archive, dated 15 August 1947).', credit: 'File:PM Nehru addresses the nation from the Red Fort on 15 August 1947 (cropped).jpg' },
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
