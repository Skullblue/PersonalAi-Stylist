export interface ValidationRule {
  required?: boolean;
  minLength?: number;
  maxLength?: number;
  min?: number;
  max?: number;
  pattern?: RegExp;
  message: string;
}

export type ValidationRules<T> = {
  [K in keyof T]?: ValidationRule[];
};

export function validate<T extends Record<string, unknown>>(
  values: T,
  rules: ValidationRules<T>
): Partial<Record<keyof T, string>> {
  const errors: Partial<Record<keyof T, string>> = {};

  for (const [field, fieldRules] of Object.entries(rules)) {
    if (!fieldRules) continue;
    const value = values[field];
    for (const rule of fieldRules) {
      if (rule.required && (value === "" || value === null || value === undefined)) {
        errors[field as keyof T] = rule.message;
        break;
      }
      if (typeof value === "string") {
        if (rule.minLength && value.length < rule.minLength) {
          errors[field as keyof T] = rule.message;
          break;
        }
        if (rule.maxLength && value.length > rule.maxLength) {
          errors[field as keyof T] = rule.message;
          break;
        }
        if (rule.pattern && !rule.pattern.test(value)) {
          errors[field as keyof T] = rule.message;
          break;
        }
      }
      if (typeof value === "number") {
        if (rule.min !== undefined && value < rule.min) {
          errors[field as keyof T] = rule.message;
          break;
        }
        if (rule.max !== undefined && value > rule.max) {
          errors[field as keyof T] = rule.message;
          break;
        }
      }
    }
  }

  return errors;
}
