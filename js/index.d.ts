export type LetterGrade = "A+" | "A" | "B" | "C" | "D" | "F";
export interface Finding { rule_id: string; severity: string; title: string; file?: string | null; line?: number | null; fix?: string }
export interface Grade { repo: string; grade: LetterGrade; score: number; critical: number; high: number; medium: number; low: number; scorecardUrl: string; scannedAt: string; findings: Finding[] }
export interface FetchOptions { timeoutMs?: number; api?: string }
export interface Policy extends FetchOptions { minGrade?: LetterGrade; allowCritical?: boolean }
export const GRADES: LetterGrade[];
export const TOOL_NAME: string;
export const TOOL_DESCRIPTION: string;
export class GuardError extends Error {}
export class LitmiqUnavailable extends GuardError {}
export class UnsafeServerError extends GuardError { grade: Grade }
export function normalizeRepo(repo: string): string;
export function getGrade(repo: string, options?: FetchOptions): Promise<Grade>;
export function evaluate(grade: Grade, policy?: Policy): string | null;
export function requireGrade(repo: string, policy?: Policy): Promise<Grade>;
export function safeServers<T>(servers: Record<string, T>, repos: Record<string, string>, policy?: Policy & { onBlock?: (name: string, reason: string) => void }): Promise<Record<string, T>>;
export function gradeSummary(repo: string, options?: FetchOptions): Promise<string>;
