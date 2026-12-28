/**
 * The broker each report of a BRIM upload goes to, by the report's position in the selection: `null` until one is chosen.
 */

export type BrokerAssignments = Map<number, number | null>;

/** The assignments of a new selection. A user with one broker to upload to gets it chosen already. */
export function initialBrokerAssignments(fileCount: number, brokers: ReadonlyArray<{id: number}>, viewerBrokerIds: ReadonlySet<number>): BrokerAssignments {
    // Brokers where user can upload (not VIEWER)
    const editableBrokers = brokers.filter((broker) => !viewerBrokerIds.has(broker.id));
    const onlyBrokerId = editableBrokers.length === 1 ? editableBrokers[0].id : null;
    return new Map(Array.from({length: fileCount}, (_, index) => [index, onlyBrokerId]));
}

/** Whether the upload can start: at least one report, and every report with a broker. */
export function allReportsAssigned(fileCount: number, assignments: BrokerAssignments): boolean {
    return fileCount > 0 && [...assignments.values()].every((brokerId) => brokerId !== null);
}

/** The selection without the reports already sent. The assignments are by position, so each of the others moves with its own. */
export function withoutSentReports<T>(files: ReadonlyArray<T>, assignments: BrokerAssignments, sent: ReadonlySet<T>): {files: T[]; assignments: BrokerAssignments} {
    const left = files.map((file, index) => ({file, brokerId: assignments.get(index) ?? null})).filter(({file}) => !sent.has(file));
    return {files: left.map(({file}) => file), assignments: new Map(left.map(({brokerId}, index) => [index, brokerId]))};
}
