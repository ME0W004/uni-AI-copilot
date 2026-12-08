import {
  Citation,
  DocumentLibraryResponse,
  QueryRequestPayload,
  QueryResponsePayload,
} from '../types/chat';

function parseErrorMessage(status: number, detail?: string): string {
  if (status === 429) {
    return 'تعداد درخواست‌ها بیش از حد مجاز است؛ لطفاً کمی صبر کنید و دوباره بفرستید.';
  }
  if (status === 422) {
    return 'متن پرسش نامعتبر است؛ لطفاً پرسش خود را واضح‌تر بنویسید.';
  }
  if (status === 503) {
    const messages: Record<string, string> = {
      model_disabled: 'مدل هوش مصنوعی در سرور غیرفعال است.',
      model_config: 'تنظیمات مدل هوش مصنوعی کامل نیست.',
      model_auth: 'کلید اتصال به سرویس مدل پذیرفته نشد.',
      model_quota: 'سهمیهٔ درخواست مدل موقتاً تکمیل شده است.',
      model_timeout: 'زمان انتظار برای پاسخ مدل به پایان رسید.',
      model_invalid_response: 'پاسخ دریافتی از مدل قابل استناد نبود.',
    };
    return messages[detail ?? ''] || 'سرویس در حال حاضر در دسترس نیست.';
  }
  return 'دریافت پاسخ از سرور ناموفق بود. دوباره تلاش کنید.';
}

export async function sendQuery(
  payload: QueryRequestPayload,
  signal?: AbortSignal
): Promise<QueryResponsePayload> {
  const timeoutSignal = AbortSignal.timeout(payload.mode === 'evidence' ? 20000 : 45000);
  const combinedSignal = signal ? AbortSignal.any([signal, timeoutSignal]) : timeoutSignal;

  const res = await fetch('/api/v1/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode: 'generate', ...payload }),
    signal: combinedSignal,
  });

  if (!res.ok) {
    const body: { detail?: string } = await res.json().catch(() => ({}));
    throw new Error(parseErrorMessage(res.status, typeof body.detail === 'string' ? body.detail : undefined));
  }

  const data: QueryResponsePayload = await res.json();
  if (
    !data ||
    typeof data.answer !== 'string' ||
    !Array.isArray(data.citations) ||
    typeof data.abstention !== 'boolean'
  ) {
    throw new Error('پاسخ سرور ساختار معتبری ندارد.');
  }
  return data;
}

export interface StreamCallbacks {
  onStage?: (stage: string) => void;
  onCitations?: (citations: Citation[]) => void;
  onDelta?: (text: string) => void;
  onDone?: (payload: QueryResponsePayload) => void;
}

export async function streamQuery(
  payload: QueryRequestPayload,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<QueryResponsePayload> {
  const res = await fetch('/api/v1/query/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode: 'generate', ...payload }),
    signal,
  });

  if (!res.ok) {
    const body: { detail?: string } = await res.json().catch(() => ({}));
    throw new Error(parseErrorMessage(res.status, typeof body.detail === 'string' ? body.detail : undefined));
  }

  if (!res.body) {
    return sendQuery(payload, signal);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  let finalPayload: QueryResponsePayload | null = null;

  const processBlock = (block: string) => {
    const lines = block.split(/\r?\n/);
    let eventName = 'message';
    const dataLines: string[] = [];
    for (const line of lines) {
      if (line.startsWith('event:')) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (!dataLines.length) return;
    const rawData = dataLines.join('\n');
    const parsed = JSON.parse(rawData);
    if (eventName === 'stage' && typeof parsed.stage === 'string') {
      callbacks.onStage?.(parsed.stage);
    } else if (eventName === 'citations' && Array.isArray(parsed.citations)) {
      callbacks.onCitations?.(parsed.citations as Citation[]);
    } else if (eventName === 'delta' && typeof parsed.text === 'string') {
      callbacks.onDelta?.(parsed.text);
    } else if (eventName === 'done') {
      finalPayload = parsed as QueryResponsePayload;
      callbacks.onDone?.(finalPayload);
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let separatorIndex = buffer.indexOf('\n\n');
    while (separatorIndex !== -1) {
      const block = buffer.slice(0, separatorIndex).trim();
      buffer = buffer.slice(separatorIndex + 2);
      if (block) {
        processBlock(block);
      }
      separatorIndex = buffer.indexOf('\n\n');
    }
  }

  if (buffer.trim()) {
    processBlock(buffer.trim());
  }

  if (!finalPayload) {
    throw new Error('جریان پاسخ سرور پیش از تکمیل قطع شد.');
  }
  return finalPayload;
}

export async function fetchDocuments(
  category?: string | null,
  search?: string
): Promise<DocumentLibraryResponse> {
  const params = new URLSearchParams();
  if (category) params.set('category', category);
  if (search?.trim()) params.set('search', search.trim());
  const qs = params.toString();
  const res = await fetch(`/api/v1/documents${qs ? `?${qs}` : ''}`);
  if (!res.ok) {
    throw new Error('بارگذاری فهرست منابع دانشگاه ناموفق بود.');
  }
  return (await res.json()) as DocumentLibraryResponse;
}

export async function submitFeedback(
  requestId: string,
  rating: 'helpful' | 'not_helpful',
  comment?: string
): Promise<void> {
  const res = await fetch('/api/v1/feedback', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ request_id: requestId, rating, comment: comment || null }),
  });
  if (!res.ok) {
    throw new Error('ثبت بازخورد انجام نشد.');
  }
}
