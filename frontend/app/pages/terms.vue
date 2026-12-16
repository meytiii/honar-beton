<script setup lang="ts">
usePageSeo({
  title: 'قوانین و مقررات',
  description: 'قوانین و مقررات استفاده از خدمات و فروشگاه هنربتن — پیش‌نویس اولیه',
  path: '/terms',
})

const sections = [
  {
    title: '۱. مقدمه',
    paragraphs: [
      'متن نمونه — این صفحه پیش‌نویس قوانین و مقررات هنربتن است و پس از نهایی‌سازی توسط کارفرما با متن حقوقی کامل جایگزین می‌شود.',
      'استفاده از خدمات هنربتن به معنای مطالعه و پذیرش این شرایط است. در صورت نهایی‌شدن متن، نسخه معتبر همین صفحه خواهد بود.',
    ],
  },
  {
    title: '۲. ثبت سفارش و قرارداد',
    paragraphs: [
      'متن نمونه — شرایط ثبت سفارش، نحوه تشکیل قرارداد، تأیید آنلاین و پیگیری سفارش‌ها در این بخش قرار می‌گیرد.',
      'متن نمونه — اصلاحات سفارش پس از تأیید قرارداد تابع شرایطی است که در نسخه نهایی ذکر می‌شود.',
    ],
  },
  {
    title: '۳. قیمت‌ها و پرداخت',
    paragraphs: [
      'متن نمونه — قواعد مربوط به قیمت‌های ثابت، استعلام قیمت، پیش‌پرداخت آنلاین ۵٪ و تسویه مانده قرارداد در این بخش نوشته می‌شود.',
      'متن نمونه — مدت اعتبار قیمت‌های استعلامی و نحوه اطلاع‌رسانی تغییر قیمت‌ها در نسخه نهایی مشخص می‌شود.',
    ],
  },
  {
    title: '۴. تحویل و حمل',
    paragraphs: [
      'متن نمونه — شرایط تحویل حضوری و ارسال با باربری، مسئولیت هزینه حمل پس‌کرایه و بازرسی هنگام تحویل در این بخش تعیین می‌شود.',
    ],
  },
  {
    title: '۵. لغو و بازگشت',
    paragraphs: [
      'متن نمونه — شرایط لغو سفارش، رد اقلام استعلامی و پیگیری درخواست‌های پروژه در این بخش قرار می‌گیرد.',
    ],
  },
  {
    title: '۶. مسئولیت‌ها و تغییر شرایط',
    paragraphs: [
      'متن نمونه — حدود مسئولیت هنربتن و کاربران، نحوه اطلاع‌رسانی از تغییر شرایط و راه‌های ارتباط با پشتیبانی در این بخش نوشته می‌شود.',
    ],
  },
]
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'قوانین و مقررات' }]" />

    <header class="mt-4 max-w-2xl">
      <h1 class="text-2xl font-bold text-ink sm:text-3xl">قوانین و مقررات</h1>
      <p class="mt-2 text-sm leading-7 text-ink-2">آخرین ویرایش: پیش‌نویس اولیه</p>
    </header>

    <div class="mt-5 rounded-xl border border-warning-line bg-warning-bg px-4 py-3 text-[13px] leading-6 text-warning">
      این صفحه در حال حاضر نسخه پیش‌نویس است؛ متن نهایی پس از تأیید کارفرما در همین نشانی جایگزین می‌شود.
    </div>

    <article class="card mt-5 max-w-3xl p-5 sm:p-8">
      <section v-for="s in sections" :key="s.title" v-reveal="{ variant: 'item' }" class="border-b border-line pb-5 last:border-0 last:pb-0 [&:not(:first-child)]:pt-5">
        <h2 class="text-lg font-bold text-ink">{{ s.title }}</h2>
        <p v-for="(p, i) in s.paragraphs" :key="i" class="mt-2.5 text-sm leading-8 text-ink-2">{{ p }}</p>
      </section>
    </article>
  </div>
</template>
