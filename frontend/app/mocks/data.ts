import type {
  CategoryTree,
  DataType,
  PublicProduct,
  PublicSpecialistDetail,
  PublicTeamPortfolio,
  PublicTeamService,
  SpecialistCategoryTree,
} from '~/types/api'

// ---------------------------------------------------------------------------
// Catalog
// ---------------------------------------------------------------------------

export const mockCategories: CategoryTree[] = [
  {
    id: 'cat-nano',
    name: 'نانو و پوشش‌ها',
    slug: 'nano-coatings',
    sort_order: 1,
    children: [
      { id: 'cat-nano-facade', name: 'نانو پوشش نما', slug: 'nano-facade', sort_order: 1, children: [] },
      { id: 'cat-nano-waterproof', name: 'عایق و آب‌گریز نانو', slug: 'nano-waterproof', sort_order: 2, children: [] },
    ],
  },
  {
    id: 'cat-additives',
    name: 'افزودنی‌های بتن',
    slug: 'concrete-additives',
    sort_order: 2,
    children: [{ id: 'cat-plasticizers', name: 'روان‌کننده و فوق‌روان‌کننده', slug: 'plasticizers', sort_order: 1, children: [] }],
  },
  {
    id: 'cat-powder',
    name: 'پودر سنگ',
    slug: 'stone-powder',
    sort_order: 3,
    children: [],
  },
  {
    id: 'cat-colored-stone',
    name: 'سنگ‌های رنگی',
    slug: 'colored-stone',
    sort_order: 4,
    children: [],
  },
  {
    id: 'cat-base',
    name: 'مصالح پایه',
    slug: 'base-materials',
    sort_order: 5,
    children: [
      { id: 'cat-ready-mix', name: 'بتن آماده', slug: 'ready-mix-concrete', sort_order: 1, children: [] },
      { id: 'cat-rebar', name: 'میلگرد و فولاد', slug: 'rebar-steel', sort_order: 2, children: [] },
      { id: 'cat-cement', name: 'سیمان و ملات', slug: 'cement', sort_order: 3, children: [] },
    ],
  },
  {
    id: 'cat-other',
    name: 'سایر محصولات',
    slug: 'other',
    sort_order: 6,
    children: [{ id: 'cat-dry-mortar', name: 'چسب و ملات خشک', slug: 'dry-mortar', sort_order: 1, children: [] }],
  },
]

export interface MockAttribute {
  code: string
  name: string
  data_type: DataType
  unit_label?: string | null
  options?: string[] | null
  filterable?: boolean
}

/** Attribute schemas per leaf category (inherited by children in real backend). */
export const mockCategoryAttributes: Record<string, MockAttribute[]> = {
  'ready-mix-concrete': [
    { code: 'strength', name: 'مقاومت فشاری', data_type: 'INTEGER', unit_label: 'MPa', filterable: true },
    { code: 'slump', name: 'اسلامپ', data_type: 'INTEGER', unit_label: 'سانتی‌متر', filterable: true },
    { code: 'max_aggregate', name: 'حداکثر اندازه دانه', data_type: 'SELECT', unit_label: 'میلی‌متر', options: ['۱۲', '۱۹', '۲۵'], filterable: true },
    { code: 'pump', name: 'قابل پمپ', data_type: 'BOOLEAN', filterable: true },
  ],
  'rebar-steel': [
    { code: 'size', name: 'سایز', data_type: 'SELECT', unit_label: 'میلی‌متر', options: ['۱۲', '۱۴', '۱۶', '۱۸', '۲۰', '۲۲'], filterable: true },
    { code: 'grade', name: 'گرید', data_type: 'SELECT', options: ['A2', 'A3', 'A4'], filterable: true },
    { code: 'length', name: 'طول شاخه', data_type: 'INTEGER', unit_label: 'متر' },
  ],
  cement: [
    { code: 'type', name: 'نوع سیمان', data_type: 'SELECT', options: ['تیپ ۲', 'تیپ ۵'], filterable: true },
    { code: 'packaging', name: 'بسته‌بندی', data_type: 'SELECT', options: ['کیسه ۵۰ کیلویی'], filterable: true },
  ],
  'nano-facade': [
    { code: 'base', name: 'پایه پوشش', data_type: 'SELECT', options: ['سیلیکونی', 'آکریلیک', 'اپوکسی'], filterable: true },
    { code: 'finish', name: 'نوع سطح', data_type: 'SELECT', options: ['مات', 'نیمه‌براق', 'براق'], filterable: true },
    { code: 'uv_resistant', name: 'مقاوم در برابر UV', data_type: 'BOOLEAN', filterable: true },
  ],
  'nano-waterproof': [
    { code: 'base', name: 'پایه پوشش', data_type: 'SELECT', options: ['سیلیکونی', 'سیمانی'], filterable: true },
    { code: 'usage', name: 'کاربری', data_type: 'SELECT', options: ['نما', 'بام', 'استخر'], filterable: true },
  ],
  plasticizers: [
    { code: 'kind', name: 'نوع', data_type: 'SELECT', options: ['روان‌کننده', 'فوق‌روان‌کننده'], filterable: true },
    { code: 'base', name: 'پایه شیمیایی', data_type: 'SELECT', options: ['لیگنوسولفونات', 'پلی‌کربوکسیلات'], filterable: true },
  ],
  'stone-powder': [
    { code: 'color', name: 'رنگ', data_type: 'SELECT', options: ['سفید', 'کرم', 'طوسی'], filterable: true },
    { code: 'mesh', name: 'مش', data_type: 'SELECT', options: ['۲۰۰', '۳۲۵', '۴۰۰'], filterable: true },
  ],
  'colored-stone': [
    { code: 'color', name: 'رنگ', data_type: 'SELECT', options: ['سفید', 'کرم', 'خاکی', 'مشکی', 'قرمز'], filterable: true },
    { code: 'kind', name: 'نوع', data_type: 'SELECT', options: ['سنگ نما', 'سنگ ریزه تزئینی'], filterable: true },
  ],
  'dry-mortar': [
    { code: 'kind', name: 'نوع', data_type: 'SELECT', options: ['چسب ملات', 'دوغاب', 'اندود'], filterable: true },
  ],
}

/** Attribute display order for the specifications table. */
export const mockSpecLabels: Record<string, string> = Object.values(mockCategoryAttributes)
  .flat()
  .reduce<Record<string, string>>((acc, a) => {
    acc[a.code] = a.unit_label ? `${a.name} (${a.unit_label})` : a.name
    return acc
  }, {})

const T = '2026-11-01T10:00:00Z'

function fixed(
  id: string,
  category: { id: string; name: string; slug: string },
  name: string,
  slug: string,
  description: string,
  specifications: Record<string, string | number | boolean>,
  variants: PublicProduct['variants'],
): PublicProduct {
  return {
    id,
    category,
    name,
    slug,
    description,
    specifications,
    media: [],
    variants,
    created_at: T,
    updated_at: T,
  }
}

const categoryIndex = [
  'nano-facade',
  'nano-waterproof',
  'plasticizers',
  'stone-powder',
  'colored-stone',
  'ready-mix-concrete',
  'rebar-steel',
  'cement',
  'dry-mortar',
].reduce<Record<string, { id: string; name: string; slug: string }>>((acc, slug) => {
  const found = mockCategories.flatMap((c) => [c, ...c.children]).find((c) => c.slug === slug)
  if (found) acc[slug] = { id: found.id, name: found.name, slug: found.slug }
  return acc
}, {})

export const mockProducts: PublicProduct[] = [
  fixed(
    'prd-concrete-c30',
    categoryIndex['ready-mix-concrete']!,
    'بتن آماده C30',
    'concrete-c30',
    'بتن آماده رده C30 با روانی مناسب برای فونداسیون، ستون و سقف‌های بتنی. مقدار سفارش بر اساس ضریب ناوگان میکسر در مضارب نیم مترمکعب گرد می‌شود.',
    { strength: 30, slump: 12, max_aggregate: '۲۵', pump: false },
    [
      {
        id: 'var-concrete-c30',
        sku: 'CON-C30',
        variant_name: 'پیش‌فرض',
        pricing_type: 'FIXED',
        fixed_price: 3_840_000,
        sales_unit: 'مترمکعب',
        allow_decimal_quantity: true,
        package_step: '0.500',
        min_order_quantity: '5.000',
        stock_quantity: '120.000',
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-concrete-c35',
    categoryIndex['ready-mix-concrete']!,
    'بتن آماده پمپی C35',
    'concrete-c35-pump',
    'بتن آماده پمپی رده C35 برای اجرای سریع سقف و سازه‌های با تراکم آرماتور بالا. قیمت بر اساس فاصله کارگاه و شرایط پمپاژ پس از استعلام اعلام می‌شود.',
    { strength: 35, slump: 14, max_aggregate: '۲۵', pump: true },
    [
      {
        id: 'var-concrete-c35',
        sku: 'CON-C35-PUMP',
        variant_name: 'پیش‌فرض',
        pricing_type: 'QUOTE',
        fixed_price: null,
        sales_unit: 'مترمکعب',
        allow_decimal_quantity: true,
        package_step: '0.500',
        min_order_quantity: '10.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-rebar-16',
    categoryIndex['rebar-steel']!,
    'میلگرد آجدار A3 سایز ۱۶',
    'rebar-a3-16',
    'میلگرد آجدار A3 با استاندارد ۳۱۳۲ برای مصرف در تیر، ستون و سقف بتن. فروش بر اساس کیلوگرم و در بسته‌های ۱۲ کیلوگرمی (مضرب هر شاخه) انجام می‌شود.',
    { size: '۱۶', grade: 'A3', length: 12 },
    [
      {
        id: 'var-rebar-16',
        sku: 'RB-A3-16',
        variant_name: 'پیش‌فرض',
        pricing_type: 'FIXED',
        fixed_price: 48_500,
        sales_unit: 'کیلوگرم',
        allow_decimal_quantity: true,
        package_step: '12.000',
        min_order_quantity: '60.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-rebar-18',
    categoryIndex['rebar-steel']!,
    'میلگرد آجدار A3 سایز ۱۸',
    'rebar-a3-18',
    'میلگرد آجدار A3 سایز ۱۸ برای آرماتوربندی فونداسیون و تیرهای اصلی. حداقل سفارش ۶۰ کیلوگرم است.',
    { size: '۱۸', grade: 'A3', length: 12 },
    [
      {
        id: 'var-rebar-18',
        sku: 'RB-A3-18',
        variant_name: 'پیش‌فرض',
        pricing_type: 'FIXED',
        fixed_price: 48_200,
        sales_unit: 'کیلوگرم',
        allow_decimal_quantity: true,
        package_step: '12.000',
        min_order_quantity: '60.000',
        stock_quantity: '850.000',
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-cement-portland',
    categoryIndex['cement']!,
    'سیمان پرتلند پاکتی',
    'cement-portland',
    'سیمان پرتلند پاکتی ۵۰ کیلویی؛ تیپ ۲ برای مصرف عمومی و تیپ ۵ برای محیط‌های سولفاتی. حداقل سفارش ۲۰ کیسه است.',
    { type: 'تیپ ۲', packaging: 'کیسه ۵۰ کیلویی' },
    [
      {
        id: 'var-cement-type2',
        sku: 'CEM-T2-50',
        variant_name: 'تیپ ۲',
        pricing_type: 'FIXED',
        fixed_price: 1_150_000,
        sales_unit: 'کیسه',
        allow_decimal_quantity: false,
        package_step: '1.000',
        min_order_quantity: '20.000',
        stock_quantity: null,
        is_default: true,
      },
      {
        id: 'var-cement-type5',
        sku: 'CEM-T5-50',
        variant_name: 'تیپ ۵',
        pricing_type: 'FIXED',
        fixed_price: 1_290_000,
        sales_unit: 'کیسه',
        allow_decimal_quantity: false,
        package_step: '1.000',
        min_order_quantity: '20.000',
        stock_quantity: '600.000',
        is_default: false,
      },
    ],
  ),
  fixed(
    'prd-nano-facade',
    categoryIndex['nano-facade']!,
    'نانو پوشش محافظ نمای بتن',
    'nano-facade-coating',
    'پوشش نانو سیلیکونی شفاف برای محافظت از نمای بتنی و سیمانی در برابر آب، گردوغبار و اشعه UV. بدون تغییر رنگ سطح، قابل اجرا روی نماهای نو و بازسازی‌شده.',
    { base: 'سیلیکونی', finish: 'مات', uv_resistant: true },
    [
      {
        id: 'var-nano-facade',
        sku: 'NANO-FACADE-01',
        variant_name: 'پیش‌فرض',
        pricing_type: 'FIXED',
        fixed_price: 185_000,
        sales_unit: 'مترمربع',
        allow_decimal_quantity: true,
        package_step: '10.000',
        min_order_quantity: '20.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-nano-waterproof',
    categoryIndex['nano-waterproof']!,
    'عایق آب‌گریز نانوی نما',
    'nano-waterproof-facade',
    'عایق نانو برای آب‌گریزی سطوح نمای بتنی، آجری و سنگی. میزان مصرف و قیمت پس از بررسی سطح و متراژ به‌صورت استعلام اعلام می‌شود.',
    { base: 'سیلیکونی', usage: 'نما' },
    [
      {
        id: 'var-nano-waterproof',
        sku: 'NANO-WP-FACADE',
        variant_name: 'پیش‌فرض',
        pricing_type: 'QUOTE',
        fixed_price: null,
        sales_unit: 'مترمربع',
        allow_decimal_quantity: true,
        package_step: '5.000',
        min_order_quantity: '30.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-plasticizer',
    categoryIndex['plasticizers']!,
    'روان‌کننده بتن P100',
    'plasticizer-p100',
    'روان‌کننده کاهنده آب بر پایه لیگنوسولفونات برای بهبود کارایی بتن و کاهش آب مورد نیاز. فروش در گالن‌های کامل.',
    { kind: 'روان‌کننده', base: 'لیگنوسولفونات' },
    [
      {
        id: 'var-plasticizer',
        sku: 'ADD-P100',
        variant_name: 'گالن ۲۰ لیتری',
        pricing_type: 'FIXED',
        fixed_price: 890_000,
        sales_unit: 'گالن',
        allow_decimal_quantity: false,
        package_step: '1.000',
        min_order_quantity: '4.000',
        stock_quantity: '60.000',
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-superplasticizer',
    categoryIndex['plasticizers']!,
    'فوق‌روان‌کننده بتن SP40',
    'superplasticizer-sp40',
    'فوق‌روان‌کننده پلی‌کربوکسیلات برای بتن‌های پر مقاومت و پمپی. قیمت بر اساس نوع پروژه و مقدار مصرف استعلام می‌شود.',
    { kind: 'فوق‌روان‌کننده', base: 'پلی‌کربوکسیلات' },
    [
      {
        id: 'var-superplasticizer',
        sku: 'ADD-SP40',
        variant_name: 'پیش‌فرض',
        pricing_type: 'QUOTE',
        fixed_price: null,
        sales_unit: 'کیلوگرم',
        allow_decimal_quantity: true,
        package_step: '5.000',
        min_order_quantity: '50.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-stone-powder',
    categoryIndex['stone-powder']!,
    'پودر سنگ سفید',
    'white-stone-powder',
    'پودر سنگ سفید مش ۳۲۵ برای ملات، دوغاب و نازک‌کاری. فروش در کیسه‌های ۲۵ کیلویی با حداقل ۱۰ کیسه.',
    { color: 'سفید', mesh: '۳۲۵' },
    [
      {
        id: 'var-stone-powder',
        sku: 'PWD-WHITE-325',
        variant_name: 'کیسه ۲۵ کیلویی',
        pricing_type: 'FIXED',
        fixed_price: 320_000,
        sales_unit: 'کیسه',
        allow_decimal_quantity: false,
        package_step: '1.000',
        min_order_quantity: '10.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-colored-stone',
    categoryIndex['colored-stone']!,
    'سنگ رنگی نمای ساختمان',
    'colored-facade-stone',
    'سنگ نمای رنگی برای اجرای نماهای خاص؛ رنگ و متراژ مورد نیاز پس از استعلام قیمت و زمان تأمین اعلام می‌شود.',
    { color: 'کرم', kind: 'سنگ نما' },
    [
      {
        id: 'var-colored-stone',
        sku: 'STONE-FACADE-CREAM',
        variant_name: 'پیش‌فرض',
        pricing_type: 'QUOTE',
        fixed_price: null,
        sales_unit: 'مترمربع',
        allow_decimal_quantity: true,
        package_step: '1.000',
        min_order_quantity: '15.000',
        stock_quantity: null,
        is_default: true,
      },
    ],
  ),
  fixed(
    'prd-dry-mortar',
    categoryIndex['dry-mortar']!,
    'چسب ملات پایه سیمانی',
    'cementitious-mortar-adhesive',
    'چسب ملات پایه سیمانی برای نصب سنگ، سرامیک و کاشی در نمای داخلی و خارجی. بسته‌بندی کیسه ۲۵ کیلویی.',
    { kind: 'چسب ملات' },
    [
      {
        id: 'var-dry-mortar',
        sku: 'MOR-ADH-25',
        variant_name: 'کیسه ۲۵ کیلویی',
        pricing_type: 'FIXED',
        fixed_price: 1_480_000,
        sales_unit: 'کیسه',
        allow_decimal_quantity: false,
        package_step: '1.000',
        min_order_quantity: '5.000',
        stock_quantity: '200.000',
        is_default: true,
      },
    ],
  ),
]

// Local packshots standing in for the backend media bucket until real uploads exist.
// Products without a dedicated photo keep the empty media list -> product_placeholder.webp.
const localProductImages: Record<string, string> = {
  'concrete-c30': '/images/product_ready_mix.webp',
  'concrete-c35-pump': '/images/product_ready_mix.webp',
  'rebar-a3-16': '/images/product_rebar_bundle.webp',
  'rebar-a3-18': '/images/product_rebar_bundle.webp',
  'cement-portland': '/images/product_cement_bag.webp',
  'nano-facade-coating': '/images/product_nano_bucket.webp',
  'nano-waterproof-facade': '/images/product_nano_bucket.webp',
  'plasticizer-p100': '/images/product_additive_jerrycan.webp',
  'superplasticizer-sp40': '/images/product_additive_jerrycan.webp',
}
for (const p of mockProducts) {
  const fileKey = localProductImages[p.slug]
  if (fileKey) p.media = [{ id: `media-${p.slug}`, file_key: fileKey, is_primary: true, sort_order: 0 }]
}

// ---------------------------------------------------------------------------
// Specialists brokerage
// ---------------------------------------------------------------------------

export const mockSpecialistCategories: SpecialistCategoryTree[] = [
  {
    id: 'spc-eng',
    parent: null,
    name: 'مهندسان',
    slug: 'engineers',
    path: 'engineers',
    sort_order: 1,
    children: [
      { id: 'spc-eng-structure', parent: 'spc-eng', name: 'سازه', slug: 'structure', path: 'engineers/structure', sort_order: 1, children: [] },
      { id: 'spc-eng-arch', parent: 'spc-eng', name: 'معماری و نما', slug: 'architecture', path: 'engineers/architecture', sort_order: 2, children: [] },
      { id: 'spc-eng-supervision', parent: 'spc-eng', name: 'نظارت', slug: 'supervision', path: 'engineers/supervision', sort_order: 3, children: [] },
    ],
  },
  {
    id: 'spc-con',
    parent: null,
    name: 'پیمانکاران',
    slug: 'contractors',
    path: 'contractors',
    sort_order: 2,
    children: [
      { id: 'spc-con-facade', parent: 'spc-con', name: 'نمای ساختمان', slug: 'facade', path: 'contractors/facade', sort_order: 1, children: [] },
      { id: 'spc-con-concrete', parent: 'spc-con', name: 'بتن‌ریزی و سازه', slug: 'concrete-works', path: 'contractors/concrete-works', sort_order: 2, children: [] },
      { id: 'spc-con-finishing', parent: 'spc-con', name: 'نازک‌کاری', slug: 'finishing', path: 'contractors/finishing', sort_order: 3, children: [] },
      { id: 'spc-con-install', parent: 'spc-con', name: 'تأسیسات', slug: 'installations', path: 'contractors/installations', sort_order: 4, children: [] },
    ],
  },
]

const spCat = (slug: string) => {
  const found = mockSpecialistCategories.flatMap((c) => [c, ...c.children]).find((c) => c.slug === slug)!
  return { id: found.id, name: found.name, slug: found.slug }
}

export const mockSpecialists: PublicSpecialistDetail[] = [
  {
    id: 'spc-1',
    full_name: 'مهندس رضا فرهادی',
    slug: 'reza-farhadi',
    specialist_type: 'ENGINEER',
    categories: [spCat('structure'), spCat('supervision')],
    operating_cities: ['تهران', 'کرج', 'قزوین'],
    bio: 'مهندس عمران با تمرکز بر اجرای اسکلت بتنی و نظارت کارگاهی؛ همراهی پروژه‌های مسکونی و اداری از فونداسیون تا سقف.',
    specialty_tags: ['اجرای اسکلت بتنی', 'نظارت سازه', 'مقاوم‌سازی'],
    experience_years: 14,
    avatar_key: '/images/avatar_civil_structural.webp',
    resume_summary: 'کارشناسی ارشد سازه، ۱۴ سال سابقه اجرا و نظارت در پروژه‌های مسکونی و تجاری تهران و استان‌های هم‌جوار.',
    portfolio_items: [
      { id: 'spi-1-1', title: 'اسکلت بتنی مجتمع ۶ طبقه', description: 'اجرای کامل اسکلت بتنی با نظارت کارگاهی.', city: 'تهران', media_keys: ['/images/specialist_concrete_building.webp'] },
      { id: 'spi-1-2', title: 'مقاوم‌سازی ساختمان اداری', description: 'تقویت ستون‌ها و اجرای ژاکت بتنی.', city: 'کرج', media_keys: [] },
    ],
  },
  {
    id: 'spc-2',
    full_name: 'مهندس سمانه رضایی',
    slug: 'samaneh-rezaei',
    specialist_type: 'ENGINEER',
    categories: [spCat('architecture'), spCat('facade')],
    operating_cities: ['تهران', 'زنجان'],
    bio: 'طراح و مجری نما با تمرکز بر نمای بتنی و ترکیبی؛ ارائه جزئیات اجرایی و همراهی تا تحویل نما.',
    specialty_tags: ['طراحی نما', 'نمای بتنی', 'جزئیات اجرایی'],
    experience_years: 9,
    avatar_key: '/images/avatar_facade_exposed_concrete.webp',
    resume_summary: 'کارشناسی ارشد معماری، ۹ سال سابقه طراحی و اجرای نما در پروژه‌های ویلایی و میان‌مرتبه.',
    portfolio_items: [
      { id: 'spi-2-1', title: 'نمای بتنی ویلای دوبلکس', description: 'طراحی و اجرای نمای بتنی با قالب‌بندی خاص.', city: 'زنجان', media_keys: [] },
      { id: 'spi-2-2', title: 'نمای ترکیبی ساختمان مسکونی', description: 'ترکیب بتن اکسپوز و فلز.', city: 'تهران', media_keys: [] },
    ],
  },
  {
    id: 'spc-3',
    full_name: 'مهندس علی نوری',
    slug: 'ali-nouri',
    specialist_type: 'ENGINEER',
    categories: [spCat('supervision'), spCat('structure')],
    operating_cities: ['زنجان', 'قیدار', 'ابهر'],
    bio: 'ناظر و مشاور ساختمان در منطقه زنجان و قیدار؛ کنترل کیفیت بتن، آرماتوربندی و اجرای مرحله‌ای پروژه.',
    specialty_tags: ['نظارت ساختمان', 'کنترل اجرا', 'دفتر فنی'],
    experience_years: 11,
    avatar_key: null,
    resume_summary: 'کارشناس عمران با ۱۱ سال سابقه نظارت بر پروژه‌های مسکونی در استان زنجان.',
    portfolio_items: [
      { id: 'spi-3-1', title: 'نظارت بر ساخت ۴ واحد ویلایی', description: 'کنترل اجرای فونداسیون تا تحویل.', city: 'قیدار', media_keys: [] },
    ],
  },
  {
    id: 'spc-4',
    full_name: 'استادکار جعفر محمدی',
    slug: 'jafar-mohammadi',
    specialist_type: 'CONTRACTOR',
    categories: [spCat('facade'), spCat('finishing')],
    operating_cities: ['زنجان', 'قیدار'],
    bio: 'مجری نمای بتنی و سنگی با اکیپ ثابت؛ اجرای قالب‌بندی، بتن اکسپوز و نازک‌کاری نما.',
    specialty_tags: ['نمای بتنی', 'نما سنگی', 'قالب‌بندی'],
    experience_years: 18,
    avatar_key: null,
    resume_summary: '۱۸ سال سابقه اجرای نما و نازک‌کاری در پروژه‌های مسکونی و تجاری زنجان و قیدار.',
    portfolio_items: [
      { id: 'spi-4-1', title: 'نمای بتنی ساختمان تجاری', description: 'اجرای نما با بتن اکسپوز.', city: 'زنجان', media_keys: ['/images/specialist_commercial_building.webp'] },
      { id: 'spi-4-2', title: 'نمای سنگی ویلای شخصی', description: 'نصب سنگ نما با زیرسازی کامل.', city: 'قیدار', media_keys: [] },
    ],
  },
  {
    id: 'spc-5',
    full_name: 'گروه اجرایی آراسازه',
    slug: 'ara-saze',
    specialist_type: 'CONTRACTOR',
    categories: [spCat('concrete-works'), spCat('installations')],
    operating_cities: ['تهران', 'کرج', 'قزوین'],
    bio: 'تیم اجرایی سازه و تأسیسات برای پروژه‌های میان‌مرتبه؛ اجرای اسکلت بتنی و لوله‌کشی تأسیسات مکانیکی.',
    specialty_tags: ['اسکلت بتنی', 'بتن‌ریزی', 'تأسیسات مکانیکی'],
    experience_years: 10,
    avatar_key: null,
    resume_summary: 'تیم ۱۰ ساله با سابقه اجرای اسکلت و تأسیسات در پروژه‌های مسکونی و اداری.',
    portfolio_items: [
      { id: 'spi-5-1', title: 'اسکلت و تأسیسات ساختمان اداری', description: 'اجرای هم‌زمان سازه و تأسیسات.', city: 'قزوین', media_keys: [] },
    ],
  },
  {
    id: 'spc-6',
    full_name: 'استادکار حسین کریمی',
    slug: 'hossein-karimi',
    specialist_type: 'CONTRACTOR',
    categories: [spCat('finishing'), spCat('facade')],
    operating_cities: ['قیدار', 'زنجان', 'ابهر'],
    bio: 'مجری نازک‌کاری داخلی و نما؛ سفیدکاری، پتینه و آماده‌سازی سطوح برای اجرای نما.',
    specialty_tags: ['نازک‌کاری', 'سفیدکاری', 'پتینه'],
    experience_years: 12,
    avatar_key: null,
    resume_summary: '۱۲ سال سابقه نازک‌کاری و آماده‌سازی سطوح در پروژه‌های مسکونی.',
    portfolio_items: [
      { id: 'spi-6-1', title: 'نازک‌کاری مجتمع ۸ واحدی', description: 'اجرای کامل نازک‌کاری داخلی.', city: 'زنجان', media_keys: [] },
    ],
  },
]

export const specialistCities = Array.from(new Set(mockSpecialists.flatMap((s) => s.operating_cities)))

// ---------------------------------------------------------------------------
// Honar Beton team (portfolio + services)
// ---------------------------------------------------------------------------

export const mockTeamPortfolio: PublicTeamPortfolio[] = [
  {
    id: 'tp-1',
    title: 'ویلای بتنی کوهستان',
    slug: 'villa-beton-kuhistan',
    category_label: 'نمای بتنی',
    description:
      'اجرای نمای بتنی اکسپوز برای یک ویلای دوبلکس با تمرکز بر خطوط ساده و بافت طبیعی بتن. قالب‌بندی اختصاصی و پرداخت سطح پس از اجرا انجام شد.',
    location: 'قیدار، زنجان',
    completion_year: 1404,
    media_keys: ['/images/portfolio_residential_villa.webp'],
  },
  {
    id: 'tp-2',
    title: 'مجتمع مسکونی آفتاب',
    slug: 'majtame-aftab',
    category_label: 'اجرای نما',
    description:
      'اجرای نمای ترکیبی بتنی و پوشش نانو برای یک مجتمع مسکونی میان‌مرتبه؛ هدف، کاهش هزینه نگهداری و مقاومت در برابر رطوبت و اشعه UV بود.',
    location: 'زنجان',
    completion_year: 1403,
    media_keys: ['/images/portfolio_roof_nano_waterproofing.webp'],
  },
  {
    id: 'tp-3',
    title: 'دفتر مرکزی — نمای ترکیبی',
    slug: 'office-headquarters-facade',
    category_label: 'نمای ترکیبی',
    description:
      'اجرای نمای شیشه‌ای و پنل‌های بتنی برای یک ساختمان اداری؛ هماهنگی کامل با تیم تأسیسات و کنترل جزئیات درزهای اجرایی.',
    location: 'تهران',
    completion_year: 1404,
    media_keys: ['/images/portfolio_hybrid_modern.webp'],
  },
  {
    id: 'tp-4',
    title: 'بازسازی نمای ساختمان اداری',
    slug: 'office-facade-renovation',
    category_label: 'بازسازی نما',
    description:
      'بررسی آسیب‌های نما، ترمیم سطوح و اجرای پوشش نانو برای جلوگیری از نفوذ آب. بدون تغییر اسکلت و با کمترین اختلال در فعالیت ساختمان.',
    location: 'قزوین',
    completion_year: 1402,
    media_keys: ['/images/portfolio_renovation_split.webp'],
  },
  {
    id: 'tp-5',
    title: 'مجتمع ویلایی ارغوان',
    slug: 'arghavan-villas',
    category_label: 'صفر تا صد',
    description:
      'اجرای صفر تا صد پنج واحد ویلایی؛ از فونداسیون و اسکلت تا نما و محوطه‌سازی با نظارت مستقیم مهندس صبوری.',
    location: 'قیدار',
    completion_year: 1403,
    media_keys: [],
  },
  {
    id: 'tp-6',
    title: 'ساختمان تجاری بازار قدیم',
    slug: 'bazaar-trade-building',
    category_label: 'نمای بتنی',
    description:
      'اجرای نمای بتنی برای یک ساختمان تجاری در بافت قدیمی شهر؛ حفظ تناسب با بافت اطراف و مقاوم‌سازی پوشش نما.',
    location: 'زنجان',
    completion_year: 1402,
    media_keys: [],
  },
]

export const mockTeamServices: PublicTeamService[] = [
  {
    id: 'ts-1',
    title: 'اجرای صفر تا صد',
    slug: 'full-execution',
    summary: 'از فونداسیون تا تحویل کلید، با مدیریت اجرایی هنربتن',
    description:
      'اجرای کامل پروژه‌های ساختمانی با هماهنگی تأمین مصالح، نیروی اجرایی و کنترل کیفیت در مراحل مختلف. مناسب کارفرمایانی که می‌خواهند پروژه را به یک تیم بسپارند.',
    features: ['تأمین و هماهنگی مصالح', 'اجرای مرحله‌ای با گزارش پیشرفت', 'کنترل کیفیت در نقاط کلیدی اجرا'],
    media_keys: ['/images/Turnkey_Zero-to-Hundred_Execution.webp'],
  },
  {
    id: 'ts-2',
    title: 'اجرای نما',
    slug: 'facade-execution',
    summary: 'نمای بتنی، سنگی و ترکیبی بر اساس نقشه و نیاز پروژه',
    description:
      'طراحی و اجرای نمای ساختمان با تمرکز بر نمای بتنی، سنگ‌های رنگی و پوشش‌های نانو. از انتخاب متریال تا اجرا و شست‌وشوی نهایی همراه شما هستیم.',
    features: ['اجرای نمای بتنی و اکسپوز', 'نصب سنگ و پوشش‌های نانو', 'ترمیم و بازسازی نمای موجود'],
    media_keys: ['/images/Facade_Execution.webp'],
  },
  {
    id: 'ts-3',
    title: 'مشاوره و نظارت',
    slug: 'consulting-supervision',
    summary: 'بررسی نقشه، برآورد هزینه و کنترل کیفیت اجرا',
    description:
      'برای کارفرمایانی که می‌خواهند پیش از شروع یا در میانه اجرا مطمئن شوند مصالح و اجرا مطابق قرارداد پیش می‌رود. بازدید مرحله‌ای و گزارش کار.',
    features: ['بررسی نقشه و برآورد هزینه', 'بازدید و کنترل کیفیت اجرا', 'گزارش مرحله‌ای برای کارفرما'],
    media_keys: ['/images/Consulting_&_Supervision.webp'],
  },
]
