// Company facts and shared content. Everything here comes from the current
// website (About, Contact, Home, footer) unless marked otherwise.

export const company = {
  name: 'Nirav Machines India',
  short: 'Nirav',
  tagline: 'Engineering Your Dreams With Us',
  since: 1998,
  brands: ['Nirav', 'NMI', 'Mahek'],
  expos: ['IMTEX', 'BLECH India', 'MMT Expo'],
  founders: 'Mr. Vinaykant Shah (Vinobhai) and Mrs. Purnima Shah',
  phones: [
    { label: '+91 22 2888 0634', href: 'tel:+912228880634' },
    { label: '+91 93238 12999', href: 'tel:+919323812999' },
  ],
  whatsapp: 'https://wa.me/919323812999',
  emails: ['info@niravmachinesindia.com', 'niravmachines@gmail.com'],
  address: {
    lines: ['1, Raj Prabha Landmark Industrial Estate 2', 'Boidapada, Sativali Road', 'Vasai (East), Thane – 401208', 'Maharashtra, India'],
    map: 'https://www.google.com/maps/search/?api=1&query=Raj+Prabha+Landmark+Industrial+Estate+2+Sativali+Road+Vasai+East',
  },
  hours: [
    { days: 'Monday – Saturday', time: '10:00 am – 6:00 pm' },
    { days: 'Sunday', time: 'Closed' },
  ],
};

export const nav = [
  { label: 'Home', href: '/' },
  { label: 'Products', href: '/products/', mega: true },
  { label: 'About', href: '/about/' },
  {
    label: 'Resources',
    href: '/articles/',
    children: [
      { label: 'Articles & Guides', href: '/articles/', note: 'In-depth buying guides' },
      { label: 'Blog', href: '/blog/', note: 'Tips, maintenance and safety' },
      { label: 'FAQs', href: '/faq/', note: 'Answers to common questions' },
    ],
  },
  { label: 'Contact', href: '/contact/' },
];

// Home page: "hot products" for the layered carousel.
export const hotProducts = [
  { slug: 'cnc-servo-electric-press-brake', display: 'SERVO BRAKE', line: 'CNC servo-electric press brake — fast, quiet, energy-saving bending with no hydraulic oil.' },
  { slug: 'nirav-c-type-power-press', display: 'POWER PRESS', line: 'Nirav C-type power press with a strong steel frame for blanking, piercing and forming, 3 to 200 ton.' },
  { slug: 'hydraulic-cnc-guillotine-shearing-machine', display: 'GUILLOTINE', line: 'Hydraulic CNC guillotine shear with adjustable blade gap and cutting angle for clean, straight cuts up to 20 mm thick.' },
  { slug: 'laser-cutting-machine', display: 'FIBER LASER', line: '500 W to 3 kW fiber laser cutting for MS, SS, brass, aluminium, copper and titanium, 0.5–16 mm thick.' },
  { slug: 'universal-lathe-machine', display: 'GH LATHE', line: 'GH-series heavy-duty gap-bed lathes with hardened, ground bed ways and an 80 mm spindle bore.' },
  { slug: 'ncf-servo-roll-feeder', display: 'SERVO FEEDER', line: 'NCF servo roll feeder — closed-loop servo control feeds strip into the press, accurate to ±0.03 mm.' },
  { slug: 'screw-air-compressor', display: 'SCREW AIR', line: 'PC-series screw air compressors, 10 to 350 HP — energy-efficient, quiet (about 60–70 dB) and low maintenance.' },
  { slug: 'hydraulic-ironworker-machine', display: 'IRONWORKER', line: 'Double-cylinder hydraulic ironworker — punch, shear and notch on one machine, 60 to 165 ton.' },
];

// Customer reviews for the home page. Entries marked `sample: true` are not shown on the site.
// Add real quotes (with the customer's permission) without `sample`, and the section appears.
export const testimonials = [
  {
    quote: 'Our C-type power press has run two shifts a day since installation. The team helped us choose the right tonnage and were on site quickly for commissioning.',
    name: 'Workshop owner',
    role: 'Sheet-metal components, Vasai',
    sample: true,
  },
  {
    quote: 'We bought a hydraulic shear and a press brake together. Nirav sized both machines around our 3 mm jobs, so we did not overspend on capacity we would never use.',
    name: 'Production head',
    role: 'Fabrication unit, Bhiwandi',
    sample: true,
  },
  {
    quote: 'Clear advice on geared versus CNC lathes for our tool room, a straightforward quotation, and spares support whenever we have needed it.',
    name: 'Tool-room manager',
    role: 'Precision engineering, Pune',
    sample: true,
  },
  {
    quote: 'The servo feeder and straightener were matched to our existing press line. Setup was smooth and material wastage dropped noticeably.',
    name: 'Plant engineer',
    role: 'Stamping unit, Thane',
    sample: true,
  },
];

export const whyNirav = [
  { title: 'Quality you can rely on', text: 'Every machine is checked before dispatch so it reaches you ready for daily production — robust, precise and durable.', icon: 'shield' },
  { title: 'Expert guidance & support', text: 'From selecting the right capacity to installation, training and after-sales service, our team stays with you.', icon: 'tool' },
  { title: 'Customised solutions', text: 'Need a different bed size, tonnage or automation? We tailor machines and lines to the way your workshop works.', icon: 'sliders' },
];

export const highlights = [
  'Advanced technology solutions',
  'Quality assurance on every machine',
  'Expert support team',
  'Customised solutions available',
  'Reliable performance',
  'Wide range under one roof',
  'Durability and precision',
  'Trusted industry reputation',
];

export const featureSlides = [
  {
    title: 'Built for Heavy‑Duty Work',
    text: 'Rigid frames, hardened ways and proven drives — machines engineered to hold accuracy shift after shift.',
    image: '/images/site/press-brake-bend-1600.webp',
    thumb: '/images/site/press-brake-bend-480.webp',
    href: '/products/sheet-metal/press-brakes/',
  },
  {
    title: 'Installation, Training & Service',
    text: 'Our engineers commission your machine, train your operators and support you long after delivery.',
    image: '/images/site/welding-1600.webp',
    thumb: '/images/site/welding-480.webp',
    href: '/contact/',
  },
  {
    title: 'Precision Machining Range',
    text: 'Lathes, milling, drilling, tapping and grinding machines for tool rooms and production floors.',
    image: '/images/site/lathe-chuck-1600.webp',
    thumb: '/images/site/lathe-chuck-480.webp',
    href: '/products/machining/',
  },
];

export const faqs = [
  {
    group: 'General',
    items: [
      { q: 'What types of machinery does Nirav Machines India offer?', a: 'We supply sheet-metal machinery (power presses, press brakes, shears, coil handling lines, bending and forming machines), machining equipment (lathes, milling, radial drilling, tapping, grinding and sawing machines), fiber laser cutting, marking and welding machines, spot and butt welders, and pneumatics — air compressors and accessories.' },
      { q: 'Which brands do you offer?', a: 'Our own brands — Nirav, NMI and Mahek — alongside carefully selected Indian-built and imported machines, so you can choose the right balance of capacity, features and budget.' },
      { q: 'Where are you located, and can I visit?', a: 'Our showroom is at 1, Raj Prabha Landmark Industrial Estate 2, Boidapada, Sativali Road, Vasai (East), Thane – 401208. We are open Monday to Saturday, 10 am to 6 pm. Please call ahead so the right person is available to walk you through the machines you are interested in.' },
      { q: 'Do you supply outside Maharashtra?', a: 'Yes. We work with customers across India and also handle export enquiries. Share your location with your enquiry and we will confirm delivery and installation options.' },
    ],
  },
  {
    group: 'Choosing & buying',
    items: [
      { q: 'Why are prices not shown on the website?', a: 'Most machines are configured to order — capacity, bed size, controls, tooling and accessories all change the price. Send an enquiry or call us and we will send a detailed quotation for the exact configuration you need.' },
      { q: 'How do I choose the right model?', a: 'Tell us the material, thickness or size you work with, the typical job and your expected production volume. Our team will recommend a model with enough capacity and the right features — without paying for capacity you will never use.' },
      { q: 'Can you customise a machine for my requirement?', a: 'Yes. We provide tailor-made engineering solutions — from different bed sizes and tonnages to automation such as feeders, straighteners and back-gauges — to meet the unique requirements of your business.' },
      { q: 'What should I include in an enquiry?', a: 'The machine or category you are interested in, the material and its thickness or size, the job you want to do, your city, and the best number to reach you. Drawings or photos of the part help us recommend the right setup.' },
    ],
  },
  {
    group: 'Delivery, installation & support',
    items: [
      { q: 'Do you provide installation and training?', a: 'Yes. We offer comprehensive customer support including installation, operator training, maintenance and after-sales service so your machinery runs efficiently.' },
      { q: 'How long does delivery take?', a: 'It depends on the model and whether it is in stock or built to order. We confirm the delivery schedule in your quotation and keep you updated until the machine is commissioned.' },
      { q: 'What warranty do the machines carry?', a: 'Warranty terms depend on the machine and its manufacturer. The applicable warranty is stated clearly in your quotation.' },
      { q: 'Can you help with spares and consumables?', a: 'Yes. Contact us with your machine model and the part you need — blades, tooling, filters, belts or electrical parts — and we will help you source it.' },
      { q: 'How do you ensure machine quality?', a: 'Our machinery goes through quality checks for reliability, performance and durability before dispatch, and we work only with manufacturers whose build quality we trust.' },
    ],
  },
  {
    group: 'Technical',
    items: [
      { q: 'How do I estimate the press tonnage I need?', a: 'For blanking and punching, tonnage ≈ cut perimeter (mm) × thickness (mm) × shear strength of the material (kgf/mm²) ÷ 1000, plus a safety margin of 20–30%. Our guide “How to Choose the Right Power Press” walks through a worked example.' },
      { q: 'What does “swing over bed” mean on a lathe?', a: 'It is the largest diameter that can be rotated over the lathe bed without touching it — roughly twice the centre height. Together with distance between centres, it defines the biggest job the lathe can take.' },
      { q: 'Should I choose a screw or a reciprocating compressor?', a: 'Screw compressors suit continuous, high-duty air demand and run quieter. Reciprocating compressors are economical for intermittent use and smaller workshops. Our blog post compares both in detail.' },
    ],
  },
];

// About page — text adapted from the current About Us page.
export const about = {
  intro: 'Nirav Machines India is a trusted name in engineering workshop machinery, delivering robust, technologically advanced and high-performance machines to industries across India and beyond. We are committed to bringing the latest engineering technology to Indian workshops.',
  story: [
    'The company was founded by the dedicated efforts of Mr. Vinaykant Shah (Vinobhai) and Mrs. Purnima Shah. The journey began more than three decades ago with the establishment of M/s. Purvee Traders and a modest showroom in Bhayander, later growing to Malad and Vasai.',
    'In 1998, Mr. Nirav Shah, a Commerce graduate, joined the business and ushered in a new era of expansion and innovation. By 2008 the company had earned wide client acceptance and opened a new showroom in Vasai.',
    'Starting with specific engineering products, Nirav Machines India has expanded into advanced engineering tools, automation systems and software technologies. We take pride in a loyal client base built largely through referrals from satisfied customers, and in our regular participation at major engineering expos such as IMTEX, BLECH India and MMT Expo.',
  ],
  timeline: [
    { year: 'The beginning', title: 'Purvee Traders', text: 'The business begins as M/s. Purvee Traders with a small showroom in Bhayander.' },
    { year: 'Growth', title: 'Malad & Vasai', text: 'Founders Vinaykant and Purnima Shah expand to new locations in Malad and Vasai.' },
    { year: '1998', title: 'A new era', text: 'Mr. Nirav Shah joins, bringing fresh perspective and driving expansion.' },
    { year: '2008', title: 'Vasai showroom', text: 'Wide client acceptance leads to a new showroom in Vasai.' },
    { year: 'Today', title: 'Complete workshop partner', text: 'Sheet-metal, machining, laser, welding and pneumatic machinery under one roof.' },
  ],
  pillars: [
    { title: 'Vision', text: 'To set the global standard in engineering workshop machinery by integrating cutting-edge technologies — empowering industries with innovative, reliable machinery that improves efficiency and productivity.' },
    { title: 'Mission', text: 'To deliver exceptional engineering solutions that meet the highest standards of quality and performance, with durable, advanced machinery that serves the diverse needs of our clients and builds long-term success.' },
    { title: 'Quality', text: 'Quality is the cornerstone of Nirav Machines India. Stringent quality processes ensure robust, high-performance machinery that customers can depend on.' },
  ],
};
