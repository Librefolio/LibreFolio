/**
 * The face of a dimension of the allocation (86 ICONE, developer 02/12/2026): its icon and its name, the same in the Allocation
 * tab and in the Dashboard's Allocation card. The icon is always there; the name goes beside it while there is room
 * (`ViewModeToggle` with `fitLabels`), and is the button's name for a reader and in its tooltip either way.
 * - Type `Shapes`: different shapes, different kinds of thing.
 * - Sector `Factory`: the economic sector.
 * - Area `Earth`: the globe with its continents — not `Globe`, which on the Dashboard already means «Global» (the Positions
 *   panel's Global / Broker toggle).
 * - Asset `ChartColumn`: the icon of the Assets page in the sidebar.
 */
import type {ComponentType} from 'svelte';
import {ChartColumn, Earth, Factory, Shapes} from 'lucide-svelte';
import type {AllocationDimension} from './allocationQuery';

export interface DimensionFace {
    /** A lucide icon (a legacy class component, as `ViewModeOption` types it). */
    icon: ComponentType;
    /** The catalogue key of its name. */
    labelKey: string;
}

export const DIMENSION_FACE: Record<AllocationDimension, DimensionFace> = {
    type: {icon: Shapes, labelKey: 'allocation.dimension.type'},
    sector: {icon: Factory, labelKey: 'allocation.dimension.sector'},
    geography: {icon: Earth, labelKey: 'allocation.dimension.geography'},
    asset: {icon: ChartColumn, labelKey: 'allocation.dimension.asset'},
};
