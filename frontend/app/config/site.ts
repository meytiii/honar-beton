export interface NavItem {
  label: string
  to: string
}

export const site = {
  name: 'هنربتن',
  nameLatin: 'Honar Beton',
  tagline: 'از مصالح تا اجرا، همراه پروژه‌های ساختمانی',
  founder: {
    name: 'مهندس مهدی صبوری',
    shortName: 'مهندس صبوری',
    title: 'بنیان‌گذار هنربتن',
  },
  // Placeholder contact details — replace with real ones before launch.
  address: 'زنجان، قیدار',
  phones: ['۰۲۱-۱۲۳۴۵۶۷۸', '۰۹۱۲-۱۲۳۴۵۶۷'],
  email: 'info@honarbeton.ir',
  instagram: '#',
  workingHours: 'شنبه تا پنجشنبه، ۹ تا ۱۸',
  cities: ['زنجان', 'قیدار', 'تهران', 'قزوین', 'کرج', 'ابهر', 'اصفهان'],
  nav: [
    { label: 'خانه', to: '/' },
    { label: 'محصولات', to: '/products' },
    { label: 'متره و برآورد', to: '/estimator' },
    { label: 'پیمانکاران', to: '/specialists' },
    { label: 'نمونه‌کارها', to: '/portfolio' },
    { label: 'درباره ما', to: '/about' },
    { label: 'تماس', to: '/contact' },
  ] satisfies NavItem[],
  /** The three main pathways (mirrors the reference layout, adapted to real backend flows). */
  pathways: [
    {
      key: 'employer',
      title: 'کارفرما: ثبت پروژه',
      description: 'نیاز پروژه یا اجرای نما را ثبت کن تا کارشناسان هنربتن راهکار و پیشنهاد بدهند.',
      cta: 'ثبت پروژه',
      to: '/project-request',
      icon: 'hard-hat',
    },
    {
      key: 'contractor',
      title: 'مجری و استادکار: شبکه پیمانکاران',
      description: 'فهرست مهندسان و پیمانکاران تأییدشده به تفکیک تخصص و شهر؛ درخواست همکاری مستقیم بفرست.',
      cta: 'مشاهده پیمانکاران',
      to: '/specialists',
      icon: 'users',
    },
    {
      key: 'materials',
      title: 'خریدار مصالح: استعلام قیمت',
      description: 'در کاتالوگ محصولات جست‌وجو کن؛ اقلام قیمت‌ثابت را به سبد بگذار و برای بقیه استعلام بگیر.',
      cta: 'مشاهده محصولات',
      to: '/products',
      icon: 'package-search',
    },
  ],
  processSteps: [
    { title: 'ثبت نیاز', description: 'ثبت درخواست پروژه یا محصول', icon: 'clipboard-list', image: '/images/Step_1_—_Request_Form.webp' },
    { title: 'بررسی', description: 'بررسی توسط تیم متخصص', icon: 'search-check', image: '/images/Step_2_—_Review.webp' },
    { title: 'پیشنهاد', description: 'ارائه راهکار و پیشنهاد مناسب', icon: 'file-text', image: '/images/Step_3_—_Proposal.webp' },
    { title: 'توافق', description: 'توافق و عقد همکاری', icon: 'handshake', image: '/images/Step_4_—_Agreement.webp' },
    { title: 'وصول و پیگیری', description: 'تأمین، اجرا و پشتیبانی تا نتیجه', icon: 'truck', image: '/images/Step_5_—_Delivery.webp' },
  ],
  quickLinks: [
    { label: 'محصولات', to: '/products' },
    { label: 'متره و برآورد', to: '/estimator' },
    { label: 'پیمانکاران', to: '/specialists' },
    { label: 'نمونه‌کارها', to: '/portfolio' },
    { label: 'ثبت درخواست پروژه', to: '/project-request' },
    { label: 'درباره ما', to: '/about' },
  ],
  propertyTypes: ['زمین', 'ساختمان مسکونی', 'ویلا', 'ساختمان تجاری', 'ساختمان اداری', 'سایر'],
  operationTypes: ['اجرای نما', 'ساخت از صفر', 'بازسازی و نوسازی', 'نظارت و مشاوره', 'تأمین مصالح', 'سایر'],
}
