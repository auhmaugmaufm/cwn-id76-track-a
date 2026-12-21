export type Answer = { rbc: number; wbc: number; plt: number };
export type Status = 'INVALID' | 'ALERT' | 'WARN' | 'OK';

const MODE = process.env.BUG_MODE?.trim() === '1' ? 1 : 0;

export const WBC_ALERT_MIN = 3 + MODE;
export const RBC_WARN_MAX = 7 + MODE;
export const MAX_URGENT_BATCH = 5 + MODE;
export const WBC_WARN_VALUE = 2;
export const WBC_WARN_MAX = 2 + MODE;
export const PLT_WARN_MIN = 4;
export const RBC_ALERT_MAX = 4;
export const RBC_WARN_MIN = 5;
export const INVALID_TOTAL_MAX = 40;

export function classifyAnswer(answer: Answer): Status {
  const total = answer.rbc + answer.wbc + answer.plt;
  if (total === 0 || total > INVALID_TOTAL_MAX) return 'INVALID';
  if (answer.wbc >= WBC_ALERT_MIN || answer.rbc < RBC_ALERT_MAX + 1) return 'ALERT';
  if (
    (answer.wbc >= WBC_WARN_VALUE && answer.wbc <= WBC_WARN_MAX) ||
    answer.plt >= PLT_WARN_MIN ||
    (answer.rbc >= RBC_WARN_MIN && answer.rbc <= RBC_WARN_MAX)
  ) return 'WARN';
  return 'OK';
}

export function acceptsUrgentBatch(size: number): boolean {
  return size >= 1 && size <= MAX_URGENT_BATCH;
}
