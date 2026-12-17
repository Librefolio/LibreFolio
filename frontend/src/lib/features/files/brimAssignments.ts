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
