/**
 * The generated client widens a nullable field with a description to `T | (T | null)[] | null` (an `anyOf` read as an
 * array too). The route always sends the scalar: `one` reads it back as `T | null`, as `scalar` does in `features/risk/`.
 */
export function one<T>(value: T | readonly (T | null)[] | null | undefined): T | null {
    if (Array.isArray(value)) return (value[0] as T | null | undefined) ?? null;
    return (value as T | null | undefined) ?? null;
}
