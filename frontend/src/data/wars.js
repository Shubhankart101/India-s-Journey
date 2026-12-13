// Midnight presentations for the anniversaries of India's wars, modelled on the 15 August "Tryst with Destiny" show.
// Speeches with `audio` play from local copies (so they always start); the rest play from the official uploads through YouTube's embedded player.
const FILE = 'https://commons.wikimedia.org/wiki/File:';
const YT = 'https://www.youtube.com/watch?v=';

const photo = (war, n, caption, name, licence) => ({
  file: `wars/${war}/${String(n).padStart(2, '0')}.jpg`,
  caption,
  page: FILE + encodeURIComponent(name.replace(/ /g, '_')),
  creditLabel: `Wikimedia Commons (${licence})`,
});

export const WARS = [
  {
    id: 'zojila-1948',
    short: '1947-48 war · Zoji La',
    dateLabel: '1 Nov',
    month: 11, day: 1,
    label: 'The 1947-48 war and the Battle of Zoji La',
    eyebrow: '1 November 1948 · Operation Bison · Zoji La, 11,575 ft',
    title: 'The Tanks of Zoji La',
    hindi: 'ज़ोजी ला की लड़ाई',
    speaker: 'Lt Gen (later Field Marshal) K. M. Cariappa, General Officer Commanding-in-Chief, Western Command',
    quote: [
      'Cariappa backed a daring plan: Stuart tanks of 7th Light Cavalry would be dismantled, moved up the pass in secret, and sent into battle at 11,575 feet, higher than tanks had ever fought.',
      'On 1 November 1948 the tanks broke through the snow at Zoji La, the enemy fled, and the road to Ladakh, Dras and Kargil was open again.',
    ],
    note: "No recording of Cariappa's Zoji La orders has been published, so this is Cariappa in his own voice: his interview with Doordarshan, preserved by Prasar Bharati Archives. The film link has footage from the Ladakh campaign.",
    audio: 'wars/zojila-1948/speech-cariappa.mp3',
    audioCredit: ['Prasar Bharati Archives: "Interview with Field Marshal K.M. Cariappa | First Indian Commander-in-Chief"', YT + 'QH_JvZThcq4'],
    links: [
      ['"Liberation of Ladakh", film by Serbjeet Singh (1948 footage, 28 min)', YT + 'M5nf8wWTcPM'],
      ['Prasar Bharati Archives tribute: "Field Marshal K M Cariappa | Architect of Independent India\'s Army"', YT + 'yIoBRwOyXME'],
    ],
    slides: [
      photo('zojila-1948', 1, 'Indian soldiers land at Srinagar airfield, October 1947, to save the Kashmir valley.', 'Indian soldiers landing at Srinagar airfield during the 1947–1948 war.jpg', 'public domain'),
      photo('zojila-1948', 2, 'Dakotas of the Royal Indian Air Force at Poonch, 1947-48.', 'Dakotas in Poonch 1947.jpg', 'public domain'),
      photo('zojila-1948', 3, 'An Indian Army Daimler armoured car in Kashmir, 1948.', 'Daimler Kashmir 1948.jpg', 'public domain'),
      photo('zojila-1948', 4, 'Order of the Day by Brigadier Mohammad Usman, the "Lion of Naushera", who fell at Jhangar in 1948.', 'Order of the day by Brigadier M Usman.jpg', 'GODL-India'),
      photo('zojila-1948', 5, 'General K. M. Cariappa, who commanded Western Command during the war.', 'General K. M. Cariappa.jpg', 'GODL-India'),
      photo('zojila-1948', 6, 'Field Marshal K. M. Cariappa, the first Indian Commander-in-Chief of the Indian Army.', 'Field Marshal KM Cariappa.jpg', 'GODL-India'),
      photo('zojila-1948', 7, 'The Zoji La pass, gateway from Kashmir to Ladakh.', 'Zoji La.jpg', 'public domain'),
      photo('zojila-1948', 8, 'General K. S. Thimayya, who led Operation Bison over the pass (statue at the Zojila War Memorial).', 'General KS THIMAYYA.jpg', 'CC BY-SA 4.0, Vishyvishal14'),
      photo('zojila-1948', 9, 'The Zojila War Memorial.', 'Zojila War Memorial Overall Shot.jpg', 'CC BY-SA 4.0, Vishyvishal14'),
      photo('zojila-1948', 10, 'A 75/24 pack howitzer at the Zojila War Memorial.', '75(slash)24 PACK HOWITZER, ZOJILA WAR MEMORIAL.jpg', 'CC BY-SA 4.0, Vishyvishal14'),
    ],
    reel: [],
    photosLabel: 'Photographs of the 1947-48 war',
  },
  {
    id: 'china-1962',
    short: '1962 war',
    dateLabel: '20 Oct',
    month: 10, day: 20,
    label: 'The 1962 war with China',
    eyebrow: '20 October - 21 November 1962 · NEFA and Ladakh',
    title: 'My Heart Goes Out to the People of Assam',
    hindi: '१९६२ का भारत-चीन युद्ध',
    speaker: "Prime Minister Jawaharlal Nehru's broadcast to the nation, November 1962, as Chinese forces advanced towards Tezpur",
    quote: [
      'Nehru spoke to the nation on All India Radio as Bomdila fell and Tezpur was evacuated: "My heart goes out to the people of Assam."',
      'He promised that India would not submit to aggression, whatever the cost.',
    ],
    note: 'This is the original All India Radio recording of the broadcast of 19 November 1962, in Hindi and English. The silent film is Prasar Bharati Archives footage of the war.',
    audio: 'wars/china-1962/speech-nehru-1962.mp3',
    audioCredit: ['YouTube (Luitporia Traveller): "1962 India-China War: Nehru\'s ORIGINAL speech - My heart goes out ... to the people of Assam!"', YT + 'lXJhEzdx8v4'],
    links: [
      ['ThePrint: what Nehru told the people of Assam on 19 November 1962', YT + 'gvJWGLP3COY'],
      ['Nehru on the Chinese invasion, 22 October 1962 (ThePrint)', YT + 'oAVEdJcZoNw'],
    ],
    slides: [
      photo('china-1962', 1, 'Indian soldiers on patrol during the 1962 border war.', 'Indian soldiers on patrol during the 1962 Sino-Indian border war.jpg', 'public domain'),
      photo('china-1962', 4, 'A helicopter at Namka Chu, where the war in the east began on 20 October 1962.', 'Mi-4 at Namka Chu.png', 'public domain'),
      photo('china-1962', 5, 'An Indian bunker from the 1962 war near Tawang.', 'Indo China War Bunker 1962.JPG', 'CC BY-SA 3.0, Kunal Dalui'),
      photo('china-1962', 3, 'Indian prisoners of war after the battle of Namka Chu.', 'POW after Namka Chu.jpg', 'public domain'),
      photo('china-1962', 2, 'Indian soldiers taken prisoner in 1962.', 'Sino-indian-war-in-1962-surrender.jpg', 'public domain'),
      photo('china-1962', 7, 'Nehru with the US ambassador John Kenneth Galbraith, who helped bring American aid during the war.', 'John Kenneth Galbraith and Jawaharlal Nehru.jpg', 'public domain'),
      photo('china-1962', 6, 'The Tawang War Memorial to the soldiers who fell in 1962.', 'War Memorial Tawang.JPG', 'CC BY-SA 3.0, Kunal Dalui'),
      photo('china-1962', 11, "The Rezang La memorial at Rewari, honouring 13 Kumaon's Charlie Company, who fought to the last man at Rezang La on 18 November 1962.", 'Rezang La Memorial.jpg', 'CC BY-SA 4.0, Hinduculture'),
      photo('china-1962', 8, 'Indian prisoners of war in Lhasa, before the Potala, April 1963.', 'Indian military prisoners in Tibet before the Potala.jpg', 'public domain'),
    ],
    reel: [
      {
        src: 'wars/china-1962/film-1962.mp4',
        page: YT + 'pL8exZ7iFUw',
        start: 0, end: null,
        caption: 'Archival footage of the 1962 war.',
        credit: 'Prasar Bharati Archives',
      },
    ],
    photosLabel: 'Photographs of the 1962 war',
  },
  {
    id: 'pakistan-1965',
    short: '1965 war',
    dateLabel: '23 Sep',
    month: 9, day: 23,
    label: 'The 1965 war with Pakistan',
    eyebrow: 'August - 23 September 1965 · Punjab, Rajasthan and Jammu & Kashmir',
    title: 'Jai Jawan, Jai Kisan',
    hindi: 'जय जवान, जय किसान',
    speaker: 'Prime Minister Lal Bahadur Shastri, Ramlila Maidan, Delhi, 1965',
    quote: [
      'Shastri gave the nation its rallying cry during the war: "Jai Jawan, Jai Kisan" (Hail the soldier, hail the farmer).',
      'The ceasefire came into force on 23 September 1965.',
    ],
    youtube: 'Y_GyvzuiUHY',
    audioCredit: ['Prasar Bharati Archives: "Lal Bahadur Shastri | Jai Jawan Jai Kisan"', YT + 'Y_GyvzuiUHY'],
    links: [
      ['Shastri addresses the nation during the 1965 war (Prasar Bharati Archives; opens on YouTube)', YT + 'oAABY_r7dCE'],
      ["Shastri's Independence Day speech, 15 August 1965 (Prasar Bharati Archives)", YT + 'R2YNbWXbe9c'],
    ],
    slides: [
      photo('pakistan-1965', 1, 'Indian soldiers during the 1965 war.', '1965 war.jpg', 'GODL-India'),
      photo('pakistan-1965', 2, 'Soldiers of the Indian Army, 1965.', 'Gallant Soldiers of Indian Army.jpg', 'CC0'),
      photo('pakistan-1965', 5, 'The 4th Horse (Hodson\'s Horse) in the 1965 war.', '4horseIndo-Pak War.jpg', 'GODL-India'),
      photo('pakistan-1965', 3, 'A destroyed Sherman tank, 1965.', '1965 Indo-Pak War DestroyedShermanTank.jpg', 'public domain'),
      photo('pakistan-1965', 8, 'Journalists examine an Indian Centurion tank near Chawinda.', 'Indian Centurian tank being examined by journalists near Chawinda.jpg', 'public domain'),
      photo('pakistan-1965', 4, 'The Ichhogil canal near Lahore, scene of hard fighting in September 1965.', 'Battle of Ichogil Bund.jpg', 'public domain'),
      photo('pakistan-1965', 6, 'No. 27 Squadron of the Indian Air Force.', '27sqn.jpg', 'GODL-India'),
      photo('pakistan-1965', 7, 'The Folland Gnat, the "Sabre Slayer" of the Indian Air Force in 1965.', 'Folland Gnat F.1.jpg', 'public domain'),
    ],
    reel: [],
    photosLabel: 'Photographs of the 1965 war',
  },
  {
    id: 'vijay-diwas-1971',
    short: '1971 war · Vijay Diwas',
    dateLabel: '16 Dec',
    month: 12, day: 16,
    label: 'The 1971 war and the liberation of Bangladesh',
    eyebrow: '3 - 16 December 1971 · Vijay Diwas',
    title: 'A Moment of Grave Peril',
    hindi: 'विजय दिवस',
    speaker: "Prime Minister Indira Gandhi's broadcast to the nation, night of 3 December 1971",
    quote: [
      '"I speak to you at a moment of grave peril to our country and to our people."',
      'Thirteen days later, on 16 December 1971, about 93,000 Pakistani troops surrendered in Dhaka and Bangladesh was free.',
    ],
    youtube: 'yjKgpuiBEug',
    audioCredit: ['Prasar Bharati Archives: "Indira Gandhi\'s Broadcast to the Nation on 3.12.1971"', YT + 'yjKgpuiBEug'],
    links: [],
    slides: [
      photo('vijay-diwas-1971', 4, 'Indian Army troops in the eastern theatre, 1971.', '1971 indian army troop.jpg', 'GODL-India'),
      photo('vijay-diwas-1971', 6, 'Brigadier B. C. Pande briefs the Army Chief, General Sam Manekshaw, during the war.', 'Brig B C Pande briefs then Army Chief Gen Sam Manekshaw during the 1971 Liberation War of Bangladesh.jpg', 'CC BY-SA 4.0, PROBSFDelhi'),
      photo('vijay-diwas-1971', 5, 'A 10 Para (Special Forces) team after capturing Chachro in Sindh.', '10 Para (SF) team after capturing Chachro village in Pakistan.jpg', 'Indian Army'),
      photo('vijay-diwas-1971', 7, 'A steamer burns at Narayanganj after an Indian Air Force Hunter attack.', 'Burning Steamer at Narayan Ganj-Hunter Attack, 1971 Indo-Pak War.jpg', 'GODL-India'),
      photo('vijay-diwas-1971', 9, 'Lt Col K. N. Thadani, Brig A. S. Vaidya and Maj Gen W. A. G. Pinto with their officers after the Battle of Basantar, December 1971.', 'Battle of Basantar.jpg', 'CC BY 4.0, Akash139'),
      photo('vijay-diwas-1971', 1, 'Lt Gen A. A. K. Niazi signs the Instrument of Surrender before Lt Gen Jagjit Singh Aurora, Dhaka, 16 December 1971.', 'Pakistan Instrument of Surrender signed by A A K Niazi and Jagjit Singh Aurora at Ramna Race Course Maidan 1971-12-16 (PID-h0029).jpg', 'public domain'),
      photo('vijay-diwas-1971', 3, 'A signed photograph of the surrender ceremony.', 'Signed photograph of 1971 Pakistani surrender to India.jpg', 'GODL-India'),
      photo('vijay-diwas-1971', 2, 'The Instrument of Surrender, 16 December 1971.', 'Pakistani Instrument of Surrender 1971.jpg', 'public domain'),
    ],
    reel: [],
    photosLabel: 'Photographs of the 1971 war',
  },
  {
    id: 'kargil-1999',
    short: 'Kargil war · Vijay Diwas',
    dateLabel: '26 Jul',
    month: 7, day: 26,
    label: 'The Kargil war of 1999',
    eyebrow: 'May - 26 July 1999 · Operation Vijay · Kargil Vijay Diwas',
    title: 'Operation Vijay',
    hindi: 'कारगिल विजय दिवस',
    speaker: 'Prime Minister Atal Bihari Vajpayee on the Kargil war, 1999',
    quote: [
      'Vajpayee warned Pakistan that if the intruders did not withdraw from Indian territory, India would throw them out.',
      'By 26 July 1999 every post was back in Indian hands, won by soldiers like Captain Vikram Batra, whose "Yeh Dil Maange More!" became the cry of the war.',
    ],
    youtube: '6DQJdCenisw',
    audioCredit: ['Prasar Bharati Archives: "1999 में कारगिल युद्ध पर तत्कालीन प्रधानमंत्री अटल बिहारी वाजपेयी"', YT + '6DQJdCenisw'],
    links: [],
    slides: [
      photo('kargil-1999', 1, 'Indian soldiers in the Kargil heights, 1999.', 'Kargil war.jpg', 'GODL-India'),
      photo('kargil-1999', 2, 'Indian soldiers in combat during Operation Vijay.', 'Indian soldiers in combat during operation vijay.jpg', 'GODL-India'),
      photo('kargil-1999', 7, '18 Garhwal Rifles at Point 4700.', '18 Garhwal Riles Point 4700.jpg', 'CC BY-SA 4.0'),
      photo('kargil-1999', 4, 'IAF video: the first laser-guided bomb hits enemy bunkers on Tiger Hill.', 'An Indian Air Force video grab of the first Paveway laser-guided bomb hitting Pakistani bunkers on Tiger Hill, Kargil War 1999.jpg', 'GODL-India'),
      photo('kargil-1999', 3, 'Intruders\' positions on the Kargil ridges.', 'Pakistan army in kargil.jpg', 'CC0'),
      photo('kargil-1999', 5, 'Weapons captured from the intruders.', 'Kargil war-Captured weapons of Pakistan.jpg', 'GODL-India'),
      photo('kargil-1999', 6, 'Prime Minister Vajpayee and Defence Minister George Fernandes with the Border Security Force.', 'Indian Border Security Force with Prime Minister Vajpayee and Defence Minister, George Fernandes.png', 'CC BY-SA 4.0, PROBSFDelhi'),
      photo('kargil-1999', 8, 'Tiger Hill, recaptured on 4 July 1999.', 'Tigerhill.jpg', 'CC BY-SA 4.0, Preetiyadavkv2'),
      photo('kargil-1999', 12, 'Batalik, whose villagers carried arms and ammunition up to the Indian positions during the war.', 'Batalik A border village.jpg', 'CC BY-SA 4.0, Baltidiaries'),
      photo('kargil-1999', 9, 'The Kargil War Memorial at Dras.', 'Kargil War Memorial Drass.jpg', 'CC BY-SA 4.0, Lalitgupta isgec'),
      photo('kargil-1999', 11, 'Memorial service for the fallen at Dras on the 15th Kargil Vijay Diwas, 26 July 2014.', 'Memorial service in honor of martyrs, on the occasion of the 15th anniversary celebrations of Kargil Vijay Diwas, at Dras, Jammu and Kashmir on July 26, 2014.jpg', 'GODL-India'),
      photo('kargil-1999', 13, 'The 20th Kargil Vijay Diwas at the National War Memorial, New Delhi, 26 July 2019.', '20th anniversary of Kargil Vijay Divas at National War Memorial, New Delhi.jpg', 'GODL-India'),
    ],
    reel: [
      {
        src: 'https://upload.wikimedia.org/wikipedia/commons/d/d0/Mirage_2000_Attack_on_Pak_position_1999_Kargil.webm',
        page: FILE + 'Mirage_2000_Attack_on_Pak_position_1999_Kargil.webm',
        start: 0, end: null,
        caption: 'Indian Air Force Mirage 2000 strike on an enemy position, Kargil, 1999.',
        credit: 'Wikimedia Commons (GODL-India)',
      },
    ],
    photosLabel: 'Photographs of the Kargil war',
  },
];

export const WAR_EVENT = 'ij-war-open';

// Returns { war, year } during the first ten minutes (IST) of an anniversary's hour (`hour`, default midnight),
// otherwise null. `list` defaults to the wars; the Republic Day show passes itself in with hour 8.
export function anniversaryToday(now = new Date(), list = WARS) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' })
      .formatToParts(now).map(p => [p.type, p.value]),
  );
  if (Number(parts.minute) >= 10) return null;
  const war = list.find(w => w.month === Number(parts.month) && w.day === Number(parts.day) && (w.hour || 0) === Number(parts.hour));
  return war ? { war, year: parts.year } : null;
}
