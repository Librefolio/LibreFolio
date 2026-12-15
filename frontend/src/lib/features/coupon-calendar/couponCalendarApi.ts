/**
 * The coupon calendar of a list of assets, per 100 of nominal (`POST /assets/coupons/query`, PF-C2).
 *
 * The route counts everything a page shows: the dates, the amounts per 100, their certainty, the days from «a» and the
 * next payment. The page never counts them again (plan PF, PF-C4).
 */
import type {z} from 'zod';
import {schemas, zodiosApi} from '$lib/api';
import type {ProfileDateRange} from '$lib/features/assets/profile/profileStore';

export type CouponQueryResponse = z.infer<typeof schemas.FACouponQueryResponse>;
export type CouponQueryResult = z.infer<typeof schemas.FACouponQueryResult>;
export type CouponCalendarData = z.infer<typeof schemas.FACouponCalendar>;
export type CouponOccurrence = z.infer<typeof schemas.FACouponOccurrence>;

/** The calendars of `assetIds`, seen from the last day of `range` («a»); in the request's order. */
export async function queryCouponCalendars(assetIds: readonly number[], range: ProfileDateRange): Promise<CouponQueryResponse> {
    return zodiosApi.query_coupons_api_v1_assets_coupons_query_post({asset_ids: [...assetIds], date_range: range});
}
