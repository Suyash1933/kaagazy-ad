/**
 * PHI-SAFE LOGGER
 *
 * ⚠️  HIPAA requirement: never pass patient data, user identifiers, email
 * addresses, or any PHI/PII to these functions.
 *
 * Arguments are restricted to primitive types (string | number | boolean) by
 * the TypeScript signatures below. This prevents accidental object
 * serialisation — passing a raw Error, API response body, or user record
 * would be a type error, not a runtime surprise. Objects can carry tokens,
 * email addresses, or patient fields that would be captured by browser
 * telemetry, error-tracking tools (Sentry, DataDog RUM), or browser
 * extensions.
 *
 * Allowed:  logger.warn("getMe 404", 404)
 * Rejected: logger.warn("getMe failed", err)          // Error object
 * Rejected: logger.error("user", user)                // user record
 *
 * If you need structured error reporting with request context, route it
 * through a server-side log aggregator that has been reviewed for HIPAA
 * compliance. Do not add the raw Error or response body client-side.
 */
type SafeLogArg = string | number | boolean;

export const logger = {
  info(message: string, ...args: SafeLogArg[]): void {
    console.info(message, ...args);
  },
  warn(message: string, ...args: SafeLogArg[]): void {
    console.warn(message, ...args);
  },
  error(message: string, ...args: SafeLogArg[]): void {
    console.error(message, ...args);
  },
};
