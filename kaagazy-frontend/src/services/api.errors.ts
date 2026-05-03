export interface ApiErrorDetail {
  field?: string;
  code?: string;
}

export class ApiError extends Error {
  public readonly statusCode: number;
  public readonly details: ApiErrorDetail;

  constructor(message: string, statusCode: number, details: ApiErrorDetail = {}) {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
    this.details = details;
  }

  get isNotFound(): boolean        { return this.statusCode === 404; }
  get isConflict(): boolean        { return this.statusCode === 409; }
  get isUnauthorized(): boolean    { return this.statusCode === 401; }
  get isForbidden(): boolean       { return this.statusCode === 403; }
  get isValidationError(): boolean { return this.statusCode === 422; }
  get isNetworkError(): boolean    { return this.statusCode === 0; }
}
