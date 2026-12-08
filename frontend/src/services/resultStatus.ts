export function resultStatusLabel(status?: string): string {
  const labels: Record<string, string> = {
    answered: 'پاسخ مستند',
    degraded_evidence_only: 'شواهد بازیابی‌شده (مدل موقتاً در دسترس نیست)',
    evidence_only: 'بخش‌های مرتبط اسناد',
    no_evidence: 'شواهد مرتبطی یافت نشد',
    insufficient_evidence: 'شواهد کافی یافت نشد',
    ambiguous: 'نیازمند جزئیات بیشتر',
    conflict: 'تعارض در منابع',
  };
  return labels[status ?? ''] ?? 'نتیجهٔ بررسی اسناد';
}

export function categoryLabel(category: string): string {
  const labels: Record<string, string> = {
    education: 'امور آموزشی',
    regulations: 'آیین‌نامه‌ها و مقررات',
    student_affairs: 'امور دانشجویی',
    faculties: 'دانشکده‌ها',
    forms: 'فرم‌ها و تعهدات',
    announcements: 'اطلاعیه‌ها',
    university: 'معرفی دانشگاه',
    research: 'پژوهش و فناوری',
  };
  return labels[category] ?? category;
}

export function qualityTierLabel(tier?: string): string {
  const labels: Record<string, string> = {
    verified: 'متن بازبینی‌شده',
    native: 'استخراج مستقیم',
    ocr_auto: 'استخراج خودکار (OCR)',
  };
  return labels[tier ?? ''] ?? 'استخراج متنی';
}
