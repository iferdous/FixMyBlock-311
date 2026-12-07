export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly userMessage: string;

  constructor(status: number, code: string, userMessage: string) {
    super(userMessage);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.userMessage = userMessage;
  }
}
