<script setup lang="ts">
usePageSeo({
  title: 'حریم خصوصی',
  description: 'سیاست حفظ حریم خصوصی کاربران هنربتن — پیش‌نویس اولیه',
  path: '/privacy',
})

const sections = [
  {
    title: '۱. اطلاعاتی که دریافت می‌کنیم',
    paragraphs: [
      'متن نمونه — اطلاعاتی مانند نام، شماره موبایل، نشانی تحویل و مشخصات پروژه که هنگام ثبت درخواست یا سفارش ارائه می‌کنید، در این بخش تعریف می‌شود.',
    ],
  },
  {
    title: '۲. نحوه استفاده از اطلاعات',
    paragraphs: [
      'متن نمونه — استفاده از اطلاعات برای پاسخ به درخواست‌ها، صدور قرارداد، هماهنگی حمل، پیگیری سفارش و اطلاع‌رسانی وضعیت درخواست‌ها در این بخش شرح داده می‌شود.',
    ],
  },
  {
    title: '۳. ورود با کد پیامکی و حساب کاربری',
    paragraphs: [
      'متن نمونه — نقش کد یک‌بارمصرف پیامکی در تأیید شماره موبایل، نگهداری نشست کاربر و خروج از حساب در این بخش مشخص می‌شود.',
    ],
  },
  {
    title: '۴. اسناد و فایل‌های خصوصی',
    paragraphs: [
      'متن نمونه — فایل‌های پیوست پروژه، تصاویر رسید پرداخت و نسخه‌های قرارداد به‌صورت خصوصی نگهداری می‌شوند و دسترسی به آن‌ها فقط از طریق لینک‌های موقت و کوتاه‌مدت انجام می‌شود.',
    ],
  },
  {
    title: '۵. اشتراک‌گذاری اطلاعات',
    paragraphs: [
      'متن نمونه — اطلاعات شما فقط در حد لازم برای انجام سفارش، هماهنگی حمل و همکاری با مجری یا تأمین‌کننده مرتبط استفاده می‌شود و در اختیار اشخاص نامرتبط قرار نمی‌گیرد.',
    ],
  },
  {
    title: '۶. نگهداری، امنیت و حقوق کاربر',
    paragraphs: [
      'متن نمونه — مدت نگهداری اطلاعات، اقدامات امنیتی، امکان مشاهده و اصلاح اطلاعات حساب و راه‌های تماس با مسئول حریم خصوصی در نسخه نهایی این بخش نوشته می‌شود.',
    ],
  },
]
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'حریم خصوصی' }]" />

    <header class="mt-4 max-w-2xl">
      <h1 class="text-2xl font-bold text-ink sm:text-3xl">حریم خصوصی</h1>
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
