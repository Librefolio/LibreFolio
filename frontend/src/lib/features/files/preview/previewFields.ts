/**
 * Readers for the fields of a `FilePreviewResponse`, shared by the preview shell and its bodies. The generated types
 * allow a field to arrive as a list; these take the first value of the wanted type and fall back on an empty one.
 */

export function normalizeString(value: unknown): string {
    if (typeof value === 'string') return value;
    if (Array.isArray(value)) {
        const first = value.find((item) => typeof item === 'string');
        return typeof first === 'string' ? first : '';
    }
    return '';
}

export function normalizeNumber(value: unknown): number {
    if (typeof value === 'number') return value;
    if (Array.isArray(value)) {
        const first = value.find((item) => typeof item === 'number');
        return typeof first === 'number' ? first : 0;
    }
    return 0;
}

export function normalizeStringArray(value: unknown): string[] {
    if (!Array.isArray(value)) return [];
    return value.filter((item): item is string => typeof item === 'string');
}

export function normalizeTableRows(value: unknown): string[][] {
    if (!Array.isArray(value)) return [];

    const directRows = value.filter((row): row is unknown[] => Array.isArray(row));
    if (directRows.every((row) => row.every((cell) => typeof cell === 'string'))) {
        return directRows as string[][];
    }

    const nestedMatrix = directRows.find((row) => row.every((cell) => Array.isArray(cell)));
    if (nestedMatrix) {
        return nestedMatrix.filter((row): row is unknown[] => Array.isArray(row)).map((row) => row.map((cell) => (typeof cell === 'string' ? cell : '')));
    }

    return directRows.map((row) => row.map((cell) => (typeof cell === 'string' ? cell : '')));
}

export function formatDetectedEncoding(encoding: string): string {
    const normalized = encoding.trim().toLowerCase();
    if (!normalized || normalized === 'utf-8' || normalized === 'utf-8-sig') return '';
    if (normalized === 'latin-1') return 'Latin-1';
    if (normalized === 'cp1252') return 'Windows-1252';
    return normalized.toUpperCase();
}
