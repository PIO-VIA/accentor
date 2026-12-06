// SPDX-License-Identifier: GPL-3.0-or-later
// Pure geometry helpers for cursor-anchored popup positioning, edge flipping,
// multi-monitor selection, HiDPI scaling, and fallback placement.

export const DEFAULT_MARGIN_PX = 8;
export const DEFAULT_GAP_PX = 6;

/**
 * Clamp a numeric value within [min, max]. If max < min, returns min.
 *
 * @param {number} value
 * @param {number} min
 * @param {number} max
 * @returns {number}
 */
export function clamp(value, min, max) {
    if (max < min)
        return min;
    return Math.min(Math.max(value, min), max);
}

/**
 * Determine whether a reported cursor rectangle is usable for anchoring.
 * Rejects the explicit (-1, -1, 0, 0) sentinel, zero-origin empty rects (0, 0, 0, 0),
 * non-finite values, and coordinates wildly outside all monitor bounds.
 *
 * @param {{x: number, y: number, width: number, height: number} | null | undefined} cursor
 * @param {Array<{x: number, y: number, width: number, height: number}>} monitors
 * @returns {boolean}
 */
export function isCursorRectValid(cursor, monitors) {
    if (!cursor || !Array.isArray(monitors) || monitors.length === 0)
        return false;

    const {x, y, width, height} = cursor;
    if (![x, y, width, height].every(Number.isFinite))
        return false;

    // Explicit "no cursor rect" sentinel from engine or uninitialized zero rect.
    if (x < 0 && y < 0)
        return false;
    if (x === 0 && y === 0 && width <= 0 && height <= 0)
        return false;
    if (width < 0 || height < 0)
        return false;

    const cx = x + width / 2;
    const cy = y + height / 2;
    const tolerance = 64;

    return monitors.some(m =>
        cx >= m.x - tolerance &&
        cx <= m.x + m.width + tolerance &&
        cy >= m.y - tolerance &&
        cy <= m.y + m.height + tolerance
    );
}

/**
 * Select the index of the monitor containing the rectangle's center, or the nearest monitor.
 *
 * @param {{x: number, y: number, width: number, height: number}} rect
 * @param {Array<{x: number, y: number, width: number, height: number}>} monitors
 * @returns {number}
 */
export function findMonitorIndex(rect, monitors) {
    if (!Array.isArray(monitors) || monitors.length === 0)
        return -1;

    const cx = rect.x + (rect.width || 0) / 2;
    const cy = rect.y + (rect.height || 0) / 2;

    for (let i = 0; i < monitors.length; i++) {
        const m = monitors[i];
        if (cx >= m.x && cx < m.x + m.width && cy >= m.y && cy < m.y + m.height)
            return i;
    }

    // Nearest monitor by squared distance to its clamped point.
    let bestIdx = 0;
    let bestDistSq = Number.POSITIVE_INFINITY;
    for (let i = 0; i < monitors.length; i++) {
        const m = monitors[i];
        const nearX = clamp(cx, m.x, m.x + m.width);
        const nearY = clamp(cy, m.y, m.y + m.height);
        const dx = cx - nearX;
        const dy = cy - nearY;
        const distSq = dx * dx + dy * dy;
        if (distSq < bestDistSq) {
            bestDistSq = distSq;
            bestIdx = i;
        }
    }
    return bestIdx;
}

/**
 * Compute screen coordinates for the accent popup with edge flipping and HiDPI awareness.
 *
 * Placement policy:
 * 1. If cursor is valid, center horizontally above the cursor.
 * 2. If there is not enough room above inside the cursor's monitor, flip below the cursor.
 * 3. Clamp both X and Y strictly inside the monitor's padded bounds.
 * 4. If cursor is absent/invalid, place cleanly inside fallbackRect (focused window or monitor).
 *
 * @param {object} params
 * @param {{x: number, y: number, width: number, height: number} | null} params.cursor
 * @param {{width: number, height: number}} params.popupSize
 * @param {Array<{x: number, y: number, width: number, height: number}>} params.monitors
 * @param {{x: number, y: number, width: number, height: number} | null} [params.fallbackRect]
 * @param {number} [params.scaleFactor]
 * @param {number} [params.margin]
 * @param {number} [params.gap]
 * @returns {{x: number, y: number, placement: 'above' | 'below' | 'fallback', monitorIndex: number}}
 */
export function computePopupPosition({
    cursor,
    popupSize,
    monitors,
    fallbackRect = null,
    scaleFactor = 1,
    margin = DEFAULT_MARGIN_PX,
    gap = DEFAULT_GAP_PX,
}) {
    const safeScale = Number.isFinite(scaleFactor) && scaleFactor > 0 ? scaleFactor : 1;
    const scaledMargin = Math.round(margin * safeScale);
    const scaledGap = Math.round(gap * safeScale);
    const popupW = Math.max(1, popupSize.width || 1);
    const popupH = Math.max(1, popupSize.height || 1);

    if (!Array.isArray(monitors) || monitors.length === 0)
        return {x: 0, y: 0, placement: 'fallback', monitorIndex: -1};

    if (isCursorRectValid(cursor, monitors)) {
        const monitorIndex = findMonitorIndex(cursor, monitors);
        const monitor = monitors[monitorIndex];

        const minX = monitor.x + scaledMargin;
        const maxX = monitor.x + monitor.width - popupW - scaledMargin;
        const minY = monitor.y + scaledMargin;
        const maxY = monitor.y + monitor.height - popupH - scaledMargin;

        const centeredX = cursor.x + cursor.width / 2 - popupW / 2;
        const x = clamp(centeredX, minX, maxX);

        const aboveY = cursor.y - popupH - scaledGap;
        const belowY = cursor.y + cursor.height + scaledGap;

        let y;
        let placement;
        if (aboveY >= minY) {
            y = clamp(aboveY, minY, maxY);
            placement = 'above';
        } else if (belowY <= maxY) {
            y = clamp(belowY, minY, maxY);
            placement = 'below';
        } else {
            // Very constrained viewport: pick whichever side has more space and clamp.
            const spaceAbove = cursor.y - monitor.y;
            const spaceBelow = (monitor.y + monitor.height) - (cursor.y + cursor.height);
            placement = spaceBelow >= spaceAbove ? 'below' : 'above';
            y = clamp(placement === 'below' ? belowY : aboveY, minY, maxY);
        }

        return {
            x: Math.round(x),
            y: Math.round(y),
            placement,
            monitorIndex,
        };
    }

    // Fallback: center horizontally in the focused window (or primary monitor), upper-third Y.
    const anchor = fallbackRect ?? monitors[0];
    const monitorIndex = findMonitorIndex(anchor, monitors);
    const monitor = monitors[monitorIndex];

    const minX = monitor.x + scaledMargin;
    const maxX = monitor.x + monitor.width - popupW - scaledMargin;
    const minY = monitor.y + scaledMargin;
    const maxY = monitor.y + monitor.height - popupH - scaledMargin;

    const x = clamp(anchor.x + (anchor.width - popupW) / 2, minX, maxX);
    const y = clamp(anchor.y + anchor.height * 0.25, minY, maxY);

    return {
        x: Math.round(x),
        y: Math.round(y),
        placement: 'fallback',
        monitorIndex,
    };
}
