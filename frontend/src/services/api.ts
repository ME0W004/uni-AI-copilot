import { QueryRequestPayload, QueryResponsePayload } from '../types/chat';

export async function sendQuery(payload: QueryRequestPayload): Promise<{
  data: QueryResponsePayload;
  isOfflineFallback: boolean;
}> {
  const res = await fetch('/api/v1/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(payload.mode === 'generate' ? 40000 : 30000),
  });
  if (!res.ok) {
    if (payload.mode === 'generate' && res.status === 422) {
      throw new Error('رضایت ارسال به سرویس خارجی و معتبر بودن متن پرسش را بررسی کنید.');
    }
    if (payload.mode === 'generate' && res.status === 503) {
      const body: { detail?: string } = await res.json().catch(() => ({}));
      const messages: Record<string, string> = {
        model_disabled: 'مدل غیرفعال است یا سهمیهٔ رایگان تأیید نشده است.',
        model_config: 'کلید OpenRouter یا مدل رایگان در تنظیمات کامل نیست.',
        model_auth: 'کلید مدل پذیرفته نشد؛ تنظیمات اتصال را بررسی کنید.',
        model_quota: 'سهمیه یا محدودیت درخواست مدل اجازهٔ پاسخ نمی‌دهد.',
        model_timeout: 'زمان انتظار برای پاسخ مدل به پایان رسید.',
        model_invalid_response: 'پاسخ مدل معتبر یا قابل استناد نبود.',
      };
      throw new Error(messages[body.detail ?? ''] || 'سرویس مدل در دسترس نیست.');
    }
    throw new Error('دریافت پاسخ از سرور ناموفق بود. دوباره تلاش کنید.');
  }
  const data: QueryResponsePayload = await res.json();
  if (!data || typeof data.answer !== 'string' || !Array.isArray(data.citations)
      || typeof data.abstention !== 'boolean') {
    throw new Error('پاسخ سرور ساختار معتبری ندارد.');
  }
  return { data, isOfflineFallback: false };
}
