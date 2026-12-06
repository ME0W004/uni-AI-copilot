export function resultStatusLabel(status?: string): string {
  const labels: Record<string, string> = {
    prepared_example: 'پاسخ آمادهٔ نمونه',
    evidence_only: 'قطعه‌های مرتبط با واژه‌های پرسش',
    no_evidence: 'قطعه‌ای یافت نشد',
    answered: 'پاسخ تولیدشده با مدل',
    insufficient_evidence: 'شواهد برای پاسخ کافی نیست',
    ambiguous: 'پرسش مبهم است',
    conflict: 'تعارض در شواهد',
  };
  return labels[status ?? ''] ?? 'نتیجهٔ جست‌وجو';
}
