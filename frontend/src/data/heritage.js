const FAITH_GROUP = '/explore/epics-faiths-journeys';

export const TRADITIONS = [
  {
    id: 'hindu',
    name: 'Hindu',
    symbol: 'ॐ',
    native: 'सनातन धर्म',
    accent: '#ff9933',
    tagline: 'Sanātana Dharma: an unbroken river of ideas, rites and stories.',
    texts: 'Vedas · Upanishads · Mahabharata · Ramayana · Bhagavad Gita',
    principles: [
      { name: 'Dharma', text: 'Right conduct and duty, understood differently for each person, time and station in life.' },
      { name: 'Karma', text: 'Actions carry consequences that shape this life and those that follow.' },
      { name: 'Moksha', text: 'Liberation from the cycle of rebirth, reached through knowledge, devotion, action or meditation.' },
    ],
    places: [
      { name: 'Varanasi', note: 'Ancient city of Shiva on the Ganga' },
      { name: 'Char Dham', note: 'Badrinath, Dwarka, Puri and Rameswaram' },
      { name: 'Prayagraj', note: 'Triveni Sangam, home of the Kumbh Mela' },
    ],
    festivals: [
      { name: 'Diwali', note: 'Festival of lights; the triumph of light over darkness' },
      { name: 'Holi', note: 'Spring festival of colour' },
      { name: 'Navratri', note: 'Nine nights honouring the Goddess' },
    ],
    links: [
      { to: `${FAITH_GROUP}/epics-mahabharata-ramayana`, label: 'Epics: Mahabharata & Ramayana' },
      { to: `${FAITH_GROUP}/vedic-upanishadic-journeys`, label: 'Vedic & Upanishadic journeys' },
    ],
  },
  {
    id: 'buddhist',
    name: 'Buddhist',
    symbol: '☸',
    native: 'बौद्ध धर्म',
    accent: '#e3b341',
    tagline: 'A path of insight born at Bodh Gaya and carried across Asia.',
    texts: 'Tripitaka · Dhammapada · Jataka tales',
    principles: [
      { name: 'Four Noble Truths', text: 'Suffering exists, it has a cause, it can end, and there is a path to its end.' },
      { name: 'Eightfold Path', text: 'Right view, intention, speech, action, livelihood, effort, mindfulness and concentration.' },
      { name: 'Middle Way', text: 'Avoid both indulgence and severe self-denial.' },
    ],
    places: [
      { name: 'Bodh Gaya', note: 'Where the Buddha attained enlightenment' },
      { name: 'Sarnath', note: 'Site of the first sermon' },
      { name: 'Sanchi & Nalanda', note: 'Great stupa and ancient university' },
    ],
    festivals: [
      { name: 'Buddha Purnima', note: 'Commemorates the Buddha’s birth, enlightenment and passing' },
      { name: 'Dhamma Chakra Day', note: 'Marks the 1956 mass conversions led by B. R. Ambedkar at Nagpur' },
      { name: 'Losar', note: 'Tibetan New Year, observed in Ladakh, Sikkim and Arunachal Pradesh' },
    ],
    links: [{ to: `${FAITH_GROUP}/buddhist-journeys`, label: 'Buddhist journeys' }],
  },
  {
    id: 'jain',
    name: 'Jain',
    symbol: 'अहिंसा',
    native: 'जैन धर्म',
    accent: '#58d6a0',
    tagline: 'Non-violence taken to its logical end, taught by 24 Tirthankaras.',
    texts: 'Agamas · Tattvartha Sutra',
    principles: [
      { name: 'Ahimsa', text: 'Non-violence in thought, word and deed towards every living being.' },
      { name: 'Anekantavada', text: 'Truth is many-sided; no single view captures all of it.' },
      { name: 'Aparigraha', text: 'Non-possessiveness: limiting attachment to things.' },
    ],
    places: [
      { name: 'Shravanabelagola', note: 'Colossal Gommateshwara statue in Karnataka' },
      { name: 'Palitana', note: 'Temple city of Shatrunjaya hill, Gujarat' },
      { name: 'Dilwara Temples', note: 'Marble carving at Mount Abu, Rajasthan' },
    ],
    festivals: [
      { name: 'Mahavir Jayanti', note: 'Birth of Mahavira, the 24th Tirthankara' },
      { name: 'Paryushana', note: 'Days of fasting, forgiveness and reflection' },
      { name: 'Diwali', note: 'Also marks the nirvana of Mahavira' },
    ],
    links: [{ to: `${FAITH_GROUP}/jain-journeys`, label: 'Jain journeys' }],
  },
  {
    id: 'sikh',
    name: 'Sikh',
    symbol: '☬',
    native: 'ਸਿੱਖ ਧਰਮ',
    accent: '#4aa8ff',
    tagline: 'One Creator, equality of all, and service as worship.',
    texts: 'Guru Granth Sahib',
    principles: [
      { name: 'Ik Onkar', text: 'There is one Creator, the opening of the Guru Granth Sahib.' },
      { name: 'Naam Japna, Kirat Karni, Vand Chakna', text: 'Remember the Divine, earn honestly, and share with others.' },
      { name: 'Seva', text: 'Selfless service, most visible in the langar, the community kitchen open to everyone.' },
    ],
    places: [
      { name: 'Harmandir Sahib', note: 'The Golden Temple, Amritsar' },
      { name: 'Anandpur Sahib', note: 'Where the Khalsa was founded in 1699' },
      { name: 'Takht Patna Sahib', note: 'Birthplace of Guru Gobind Singh, Bihar' },
    ],
    festivals: [
      { name: 'Vaisakhi', note: 'Harvest festival and the founding of the Khalsa' },
      { name: 'Gurpurab', note: 'Anniversaries of the ten Gurus, such as Guru Nanak’s birth' },
      { name: 'Bandi Chhor Divas', note: 'Release of Guru Hargobind from Gwalior fort' },
    ],
    links: [{ to: `${FAITH_GROUP}/sikh-journeys`, label: 'Sikh journeys' }],
  },
];

export const MILESTONES = [
  { year: '1947', title: 'Independence', text: 'India becomes a sovereign nation, with a literacy rate of about 18% at the 1951 census.', link: { to: '/indicator/wb_adult_literacy', label: 'Adult literacy over time' } },
  { year: '1950', title: 'A Republic', text: 'The Constitution comes into force on 26 January, guaranteeing universal adult franchise.', link: { to: '/explore/elections-democracy', label: 'Elections & Democracy' } },
  { year: '1960s', title: 'Green Revolution', text: 'High-yield seeds, irrigation and fertiliser turn a food-importing country into a food-secure one.', link: { to: '/indicator/wb_food_production_index', label: 'Food production index' } },
  { year: '1991', title: 'Economic opening', text: 'Liberalisation dismantles the licence raj and opens the economy to trade and investment.', link: { to: '/indicator/gdp_growth', label: 'Real GDP growth' } },
  { year: '2008', title: 'Reaching the Moon', text: 'Chandrayaan-1 finds evidence of water molecules on the lunar surface; Mangalyaan reaches Mars orbit in 2014.', link: { to: '/explore/industry-energy-technology', label: 'Industry, Energy & Technology' } },
  { year: '2016', title: 'Digital public goods', text: 'UPI launches and grows into one of the world’s largest real-time payment systems.', link: { to: '/explore/economy-markets', label: 'UPI & digital payments' } },
  { year: '2023', title: 'South Pole landing', text: 'Chandrayaan-3 lands near the Moon’s south pole; India becomes the world’s most populous country.', link: { to: '/indicator/wb_population_growth', label: 'Population growth' } },
  { year: '2047', title: 'Viksit Bharat', text: 'The national goal: a developed India by the centenary of independence. Track the indicators that will decide it.', link: { to: '/explore', label: 'Explore every indicator' } },
];

export const PILLARS = [
  { icon: '📈', name: 'Prosperity', text: 'Income per person, trade and investment.', to: '/indicator/wb_gdp_per_capita_ppp', cta: 'GDP per capita (PPP)' },
  { icon: '🎓', name: 'Skills & learning', text: 'Literacy, enrolment and research spending.', to: '/indicator/wb_secondary_enrolment', cta: 'Secondary enrolment' },
  { icon: '🩺', name: 'Health', text: 'Longer lives and fewer child deaths.', to: '/indicator/wb_under5_mortality', cta: 'Under-5 mortality' },
  { icon: '⚡', name: 'Clean energy', text: 'Renewables in the electricity mix.', to: '/indicator/wb_renewable_electricity', cta: 'Renewable electricity' },
  { icon: '🌐', name: 'Digital India', text: 'Connectivity and digital payments.', to: '/indicator/wb_internet_users', cta: 'Internet users' },
  { icon: '🌳', name: 'Green cover', text: 'Forests and protected land.', to: '/indicator/wb_forest_area_share', cta: 'Forest cover share' },
];

