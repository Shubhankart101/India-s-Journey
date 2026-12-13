// The first Republic Day, 26 January 1950: opens by itself at 08:00 IST every 26 January, like the 15 August "Tryst with Destiny" show.
// The two speeches recorded on the day and the silent films are local copies so they always play.
const FILE = 'https://commons.wikimedia.org/wiki/File:';
const YT = 'https://www.youtube.com/watch?v=';

const photo = (n, caption, name, licence) => ({
  file: `republic/${String(n).padStart(2, '0')}.jpg`,
  caption,
  page: FILE + encodeURIComponent(name.replace(/ /g, '_')),
  creditLabel: `Wikimedia Commons (${licence})`,
});

export const REPUBLIC = {
  id: 'republic-1950',
  short: 'Republic Day 1950',
  dateLabel: '26 Jan, 8:00',
  month: 1, day: 26, hour: 8,
  label: 'The first Republic Day, 26 January 1950',
  eyebrow: '26 January 1950 · 10:18 am · Durbar Hall, Government House, New Delhi',
  title: 'India Becomes a Republic',
  hindi: 'प्रथम गणतंत्र दिवस',
  speaker: 'Dr Rajendra Prasad is sworn in as the first President of India; V. K. Krishna Menon proclaims the Republic at India House, London',
  quote: [
    '"India, that is Bharat, shall be a Union of States." At 10:18 am the Constitution came into force and India became a sovereign democratic republic.',
    'Dr Rajendra Prasad took the oath as President, drove in the state coach to Irwin Stadium, unfurled the flag and took the salute at the first Republic Day parade, with President Sukarno of Indonesia as chief guest.',
  ],
  note: 'The recordings are from that day: the newsreel of the swearing-in, then Krishna Menon reading the proclamation and addressing India House in London ("by the proclamation of a constitution made by our own people... we have set the formal seal to the inauguration of that freedom"). No recording of Dr Prasad\'s own address of 26 January 1950 has been published online.',
  audio: ['republic/speech-1950-swearing-in.mp3', 'republic/speech-1950-proclamation.mp3'],
  audioCredit: [
    ['INC Archives: "Dr Rajendra Prasad sworn in as President 1950 Jan 26"', YT + '2dLWb3YfX1c'],
    ['British Movietone / AP Archive: "India Becomes a Republic - 1950"', YT + 'Und6p0eB5bA'],
  ],
  links: [
    ['British Pathé: "India Celebrates Republic Day (1950)"', YT + 'I4Sw3o8M0f8'],
    ['Films Division: "India\'s First Republic Day, Jan 26th 1950"', YT + 'mDEl4X9bdkY'],
    ['The Constitution of India (Legislative Department, Government of India)', 'https://legislative.gov.in/constitution-of-india/'],
  ],
  slides: [
    photo(11, 'Nehru signs the Constitution of India, New Delhi, 24 January 1950.', 'Jawaharlal Nehru signing the Constitution of India, New Delhi, 24 January 1950.jpg', 'public domain'),
    photo(12, 'Dr Rajendra Prasad shakes hands with Nehru after signing the Constitution.', 'Dr. Rajendra Prasad shaking hands with Jawaharlal Nehru after signing the Constitution in 1950.jpg', 'public domain'),
    photo(15, 'The Constituent Assembly, whose Constitution came into force on 26 January 1950.', 'A Constituent Assembly of India meeting in 1950.jpg', 'public domain'),
    photo(1, 'Governor-General C. Rajagopalachari reads the proclamation of the Republic in Durbar Hall, 26 January 1950.', 'Rajagopalachari declares India as a Republic.jpg', 'public domain'),
    photo(2, 'Nehru and Dr Rajendra Prasad at the proclamation of the Republic of India.', 'Pandit Nehru en Dr. Prasad bij proclamatie Republiek India, RP-F-F01604.jpg', 'CC0, Rijksmuseum'),
    photo(7, 'President Prasad rides in the state coach to the first Republic Day parade.', 'Rajendra Prasad readies to take part in the first Republic Day parade.jpg', 'public domain'),
    photo(9, "Dr B. R. Ambedkar, chief architect of the Constitution, among the dignitaries at the first parade (7th from right).", "Dr. B. R. Ambedkar among other dignitaries at India's first Republic Day parade (7th from right).jpg", 'public domain'),
    photo(8, 'Nehru enjoys the Koli dance at the Republic Day parade, Delhi, 26 January 1950.', "India's first PM Jawaharlal Nehru enjoying Koli dance during Republic Day Parade in Delhi, 26 January 1950.jpg", 'CC0, Naresh Fernandes'),
    photo(10, 'Koli dancers of Bandra perform at the Republic Day parade.', 'Kolis of bandra during republic day parade doing performing koli dance.jpg', 'public domain'),
    photo(3, 'Inauguration of the Republic, 26 January 1950: the 2-anna stamp.', '1950 Republic India 01.jpg', 'GODL-India, India Post'),
    photo(4, 'The 3½-anna inauguration stamp: the quill that wrote the Constitution.', '1950 Republic India 02.jpg', 'GODL-India, India Post'),
    photo(5, 'The 4-anna inauguration stamp: the ear of corn and the plough.', '1950 Republic India 03.jpg', 'GODL-India, India Post'),
    photo(6, 'The 12-anna inauguration stamp: the charkha that spun the freedom movement.', '1950 Republic India 04.jpg', 'GODL-India, India Post'),
  ],
  reel: [
    {
      src: 'republic/film-prasad-sworn-in-1950.mp4',
      page: YT + '2dLWb3YfX1c',
      start: 0, end: null,
      caption: 'Dr Rajendra Prasad is sworn in as President, 26 January 1950.',
      credit: 'INC Archives',
    },
    {
      src: 'republic/film-republic-day-1950.mp4',
      page: YT + 'I4Sw3o8M0f8',
      start: 0, end: null,
      caption: 'Republic Day 1950: President Sukarno arrives, the Durbar Hall ceremony and the celebrations in Delhi.',
      credit: 'British Pathé',
    },
    {
      src: 'republic/film-india-house-1950.mp4',
      page: YT + 'Und6p0eB5bA',
      start: 0, end: null,
      caption: 'The Republic is proclaimed at India House, London, 26 January 1950.',
      credit: 'British Movietone / AP Archive',
    },
  ],
  photosLabel: 'Photographs from the first Republic Day',
};
